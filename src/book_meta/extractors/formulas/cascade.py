"""Каскад формул: дешёвые источники -> проверка -> модель по картинке (design §3.3, formulas.md §2)."""
from __future__ import annotations

import logging
from dataclasses import dataclass

from book_meta.config import Config
from book_meta.extractors.formulas.image_model import FormulaCandidate, recognize_formulas
from book_meta.extractors.formulas.ir_layout import IRLayout
from book_meta.extractors.formulas.numbering import extract_tag_from_latex
from book_meta.extractors.formulas.recognizers import get_recognizer
from book_meta.ir import Block, BlockKind, BookIR
from book_meta.models.extracted import Extracted
from book_meta.models.formula import Formula, FormulaSource
from book_meta.models.location import Rect
from book_meta.models.provenance import Provenance
from book_meta.readers.base import BookSource
from book_meta.utils.render import get_renderer

log = logging.getLogger(__name__)


@dataclass
class RawFormula:
    latex: str
    source: FormulaSource


# --- Проход 1: дешёвые источники ---

def from_tex_annotation(block: Block) -> RawFormula | None:
    return None


def from_mathml(block: Block) -> RawFormula | None:
    return None


def from_pdf_text_layer(block: Block) -> RawFormula | None:
    return None


CHEAP_SOURCES = (from_tex_annotation, from_mathml, from_pdf_text_layer)


def _bbox_key(page: int, r: Rect) -> tuple[int, float, float, float, float]:
    return page, round(r.x0, 6), round(r.y0, 6), round(r.x1, 6), round(r.y1, 6)


def _find_number_from_region(block: Block, ir: BookIR) -> str | None:
    """Ищет блок с номером формулы на той же странице, правее и на той же высоте."""
    if block.loc.page is None or block.loc.page.bbox is None:
        return None
    fb = block.loc.page.bbox
    page_idx = block.loc.page.page_index
    for b in ir.blocks:
        if b.loc.page is None or b.loc.page.page_index != page_idx:
            continue
        if b.raw.get("region", {}).get("kind") != "formula_number":
            continue
        if not b.text:
            continue
        rb = b.loc.page.bbox
        # Проверяем, что блок правее и примерно на той же высоте (пересечение по y)
        if rb.x0 >= fb.x1 - 5 and rb.y0 < fb.y1 and rb.y1 > fb.y0:
            return b.text.strip()
    return None


def _context_before(block: Block, ir: BookIR, max_chars: int = 200) -> str | None:
    """Берёт до max_chars текста из ближайших предшествующих текстовых блоков."""
    parts: list[str] = []
    total = 0
    for b in reversed(ir.blocks):
        if b.idx >= block.idx:
            continue
        if b.kind in (BlockKind.PARAGRAPH, BlockKind.HEADING, BlockKind.CAPTION) and b.text:
            parts.append(b.text)
            total += len(b.text)
            if total >= max_chars:
                break
    if not parts:
        return None
    context = " ".join(reversed(parts))
    return context[-max_chars:].strip()


def _to_formula(
    c: FormulaCandidate,
    block: Block,
    ir: BookIR,
    n: int,
    model_name: str,
) -> Formula:
    # 1. Номер из \tag{...}
    _, tag = extract_tag_from_latex(c.raw_latex)
    # 2. Если тега нет — ищем в layout-регионе formula_number
    if not tag:
        tag = _find_number_from_region(block, ir)
    # 3. Контекст перед формулой
    context = _context_before(block, ir)
    
    return Formula(
        id=f"eq_{n:04d}",
        kind="display",
        latex=c.latex or None,
        image_path=f"assets/formulas/eq_{n:04d}.png",
        number=tag,
        number_raw=f"({tag})" if tag else None,
        context_before=context,
        source=FormulaSource.IMAGE_MODEL,
        location=block.loc.model_copy(update={"order": n}),
        prov=Provenance(
            extractor="formula.image_model",
            method="model",
            confidence=c.confidence,
            version=model_name,
            needs_review=bool(c.issues),
        ),
    )


def extract_into(ir: BookIR, source: BookSource, config: Config, extracted: Extracted) -> None:
    """Заполняет extracted.formulas и extracted.formula_crops."""
    math_blocks = [b for b in ir.blocks if b.kind == BlockKind.MATH]
    if not math_blocks:
        return

    queue: list[Block] = []
    for b in math_blocks:
        for branch in CHEAP_SOURCES:
            if branch(b) is not None:
                raise NotImplementedError("TODO: RawFormula -> Formula для дешёвых источников")
        queue.append(b)

    s = config.paddle
    run = recognize_formulas(
        ir.source_path,
        layout=IRLayout(ir),
        recognizer=get_recognizer(config.formula_recognizer, s),
        renderer=get_renderer(config.renderer),
        settings=s,
        include_inline=config.include_inline,
    )

    by_key = {_bbox_key(b.loc.page.page_index, b.loc.page.bbox): b for b in queue}
    matched: list[tuple[Block, FormulaCandidate]] = []
    for c in run.formulas:
        block = by_key.get(_bbox_key(c.page_index, c.bbox))
        if block is None:
            log.warning("кандидат на стр. %d не соответствует ни одному блоку MATH", c.page_index + 1)
            continue
        matched.append((block, c))
    matched.sort(key=lambda bc: bc[0].idx)

    for n, (block, c) in enumerate(matched, 1):
        if c.issues:
            log.warning("стр. %d, eq_%04d: %s", c.page_index + 1, n, "; ".join(c.issues))
        formula = _to_formula(c, block, ir, n, s.formula_model)
        extracted.formulas.append(formula)
        if getattr(c, "png", None):
            extracted.formula_crops[formula.id] = c.png
        if c.issues:
            extracted.formula_issues[formula.id] = list(c.issues)


def extract(ir: BookIR, source: BookSource, config: Config) -> list[Formula]:
    """Совместимая обёртка: возвращает только список формул."""
    extracted = Extracted()
    extract_into(ir, source, config, extracted)
    return extracted.formulas
