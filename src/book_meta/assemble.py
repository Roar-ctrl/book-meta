"""BookIR + Extracted -> BookDocument. Распознавания здесь нет."""
from __future__ import annotations

from book_meta.ir import BlockKind, BookIR
from book_meta.models.bibliography import BibRecord
from book_meta.models.document import BookDocument
from book_meta.models.extracted import Extracted


def assemble(ir: BookIR, extracted: Extracted, source_info: dict) -> BookDocument:
    book_id = source_info["sha256"][:12]
    n_math = sum(1 for b in ir.blocks if b.kind == BlockKind.MATH)
    review = [f for f in extracted.formulas if f.prov.needs_review]

    warnings: list[str] = []
    for f in review:
        warnings.append(f"{f.id}: needs_review (стр. {f.location.page.page_index + 1})")
        # Добавляем сами проблемы проверок (issues)
        for issue in extracted.formula_issues.get(f.id, []):
            warnings.append(f"{f.id}: {issue}")

    return BookDocument(
        book_id=book_id,
        source=source_info,
        bibliography=BibRecord(cite_key=f"book_{book_id}"),  # TODO: издательские данные
        formulas=extracted.formulas,
        toc=ir.toc,
        stats={
            "n_pages": ir.n_pages,
            "blocks": len(ir.blocks),
            "math_blocks": n_math,
            "formulas": len(extracted.formulas),
            "needs_review": len(review),
        },
        warnings=warnings,
    )
