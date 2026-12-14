"""PDF -> BookIR.

Layout-модель находит регионы (detection), PyMuPDF достаёт текстовый слой внутри каждого региона.
Каждый регион становится блоком; сам регион лежит в `block.raw["region"]`, поэтому по IR можно
повторить любой шаг распознавания, не перечитывая файл (architecture §3.1).
"""
from __future__ import annotations

import logging
from collections import Counter
from pathlib import Path

from PIL import Image

from book_meta.ir import Block, BlockKind, BookIR, TocNode
from book_meta.models.location import Location, PageAnchor, Rect, zone_of
from book_meta.readers.layout_base import LayoutAdapter, RegionKind
from book_meta.utils.pages import parse_page_spec
from book_meta.utils.render import PageRenderer

log = logging.getLogger(__name__)

_KIND = {
    RegionKind.TITLE: BlockKind.HEADING,
    RegionKind.SECTION_HEADER: BlockKind.HEADING,
    RegionKind.FORMULA: BlockKind.MATH,
    RegionKind.PICTURE: BlockKind.IMAGE,
    RegionKind.TABLE: BlockKind.TABLE,
    RegionKind.CAPTION: BlockKind.CAPTION,
    RegionKind.FOOTNOTE: BlockKind.FOOTNOTE,
}


def _pymupdf():
    try:
        import pymupdf
    except ImportError:
        import fitz as pymupdf
    return pymupdf


def _build_toc(doc, blocks: list[Block], n_pages: int, page_indices: list[int] | None) -> list[TocNode]:
    """Собирает дерево TocNode из закладок PDF (doc.get_toc())."""
    toc_list = doc.get_toc()  # [[level, title, page_1based], ...]
    if not toc_list:
        return []

    # Индекс: страница (0-based) -> первый блок на этой странице
    first_block_on_page: dict[int, int] = {}
    for b in blocks:
        if b.loc.page is not None and b.loc.page.page_index is not None:
            idx = b.loc.page.page_index
            if idx not in first_block_on_page:
                first_block_on_page[idx] = b.idx

    read_pages = set(page_indices) if page_indices is not None else None

    root_nodes: list[TocNode] = []
    stack: list[tuple[int, list[TocNode]]] = [(-1, root_nodes)]

    for level, title, page_1based in toc_list:
        page_idx = page_1based - 1
        block_idx: int | None = None
        if read_pages is None or page_idx in read_pages:
            block_idx = first_block_on_page.get(page_idx)

        node = TocNode(title=title, level=level, block_idx=block_idx, children=[])

        while stack and stack[-1][0] >= level:
            stack.pop()

        parent_children = stack[-1][1]
        parent_children.append(node)
        stack.append((level, node.children))

    return root_nodes


class PdfSource:
    format = "pdf"

    def __init__(self, path: str | Path, *, layout: LayoutAdapter, renderer: PageRenderer, pages: str | None = None):
        self.path = Path(path)
        self.layout = layout
        self.renderer = renderer
        self.pages = pages

    def read_ir(self) -> BookIR:
        pymupdf = _pymupdf()
        with pymupdf.open(str(self.path)) as doc:
            n_pages = len(doc)
            selected = parse_page_spec(self.pages, n_pages)
            page_indices = list(range(n_pages)) if selected is None else selected

            by_page: dict[int, list] = {}
            for r in self.layout.regions(self.path, selected):
                by_page.setdefault(r.page_index, []).append(r)

            blocks: list[Block] = []
            per_kind: Counter[BlockKind] = Counter()

            def add(kind: BlockKind, page_index: int, bbox: Rect | None, text: str | None, raw: dict) -> None:
                idx = len(blocks)
                loc = Location(
                    order=per_kind[kind], block_idx=idx,
                    page=PageAnchor(page_index=page_index, bbox=bbox, zone=zone_of(bbox) if bbox else None),
                    progress=page_index / n_pages if n_pages else None,
                )
                per_kind[kind] += 1
                blocks.append(Block(idx=idx, kind=kind, text=text, loc=loc, raw=raw))

            for n, page_index in enumerate(page_indices):
                if n > 0:
                    add(BlockKind.PAGE_BREAK, page_index, None, None, {})
                page = doc[page_index]
                w, h = page.rect.width, page.rect.height
                for r in by_page.get(page_index, []):
                    clip = pymupdf.Rect(r.bbox.x0 * w, r.bbox.y0 * h, r.bbox.x1 * w, r.bbox.y1 * h)
                    text = " ".join(page.get_text("text", clip=clip).split()) or None
                    kind = _KIND.get(r.kind, BlockKind.PARAGRAPH)
                    raw = {"region": r.model_dump(mode="json")}
                    if kind == BlockKind.MATH:
                        raw["text_layer"] = text
                        text = None
                    add(kind, page_index, r.bbox, text, raw)
                log.info("read: page %d/%d -> %d blocks", page_index + 1, n_pages, len(by_page.get(page_index, [])))

            container_meta = {k: [v] for k, v in (doc.metadata or {}).items() if v}
            toc = _build_toc(doc, blocks, n_pages, selected)

        return BookIR(
            source_path=str(self.path), format="pdf", container_meta=container_meta,
            toc=toc, blocks=blocks, n_pages=n_pages, page_labels={},
        )

    def render(self, page: int, bbox: Rect, dpi: int) -> Image.Image:
        img = self.renderer.render_page(self.path, page, dpi)
        w, h = img.size
        return img.crop((int(bbox.x0 * w), int(bbox.y0 * h), int(bbox.x1 * w), int(bbox.y1 * h)))

    def asset(self, ref: str) -> bytes:
        raise NotImplementedError("PDF: assets (растровые рисунки, векторные группы) - TODO")
