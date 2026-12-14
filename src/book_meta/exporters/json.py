"""book.json (итор) и ir.json (отладка: блоки и их текст)."""
from __future__ import annotations

from pathlib import Path

from book_meta.ir import BookIR
from book_meta.models.document import BookDocument


def write_book_json(doc: BookDocument, out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "book.json"
    p.write_text(doc.model_dump_json(indent=2), encoding="utf-8")
    return p


def write_ir_json(ir: BookIR, out_dir: str | Path) -> Path:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    p = out / "ir.json"
    p.write_text(ir.model_dump_json(indent=2), encoding="utf-8")
    return p


def write_formula_crops(crops: dict[str, bytes], out_dir: str | Path) -> list[Path]:
    """Сохраняет PNG-кропы формул в assets/formulas/."""
    out = Path(out_dir) / "assets" / "formulas"
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for formula_id, png_bytes in crops.items():
        p = out / f"{formula_id}.png"
        p.write_bytes(png_bytes)
        written.append(p)
    return written
