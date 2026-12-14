"""review.md: сводка tracer bullet. Формулы с needs_review, их кропы и проблемы проверок."""
from __future__ import annotations

from pathlib import Path

from book_meta.models.document import BookDocument


def write_review(doc: BookDocument, out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "review.md"

    lines = ["# Review\n"]
    review_formulas = [f for f in doc.formulas if f.prov.needs_review]

    if not review_formulas:
        lines.append("Все формулы распознаны без замечаний.\n")
    else:
        lines.append(f"Формул с пометкой `needs_review`: {len(review_formulas)}\n")
        for f in review_formulas:
            lines.append(f"## {f.id}\n")
            lines.append(f"- **LaTeX:** `{f.latex}`" if f.latex else "- **LaTeX:** (пусто)")
            if f.number:
                lines.append(f"- **Номер:** {f.number}")
            lines.append(f"- **Страница:** {f.location.page.page_index + 1}")
            if f.context_before:
                lines.append(f"- **Контекст:** {f.context_before[:200]}")
            if f.image_path:
                lines.append(f"\n![Кроп формулы]({f.image_path})\n")
            lines.append("---\n")

    # Если в warnings есть issues — выведем их отдельным блоком
    if doc.warnings:
        lines.append("\n## Предупреждения\n")
        for w in doc.warnings:
            lines.append(f"- {w}")

    p.write_text("\n".join(lines), encoding="utf-8")
    return p
