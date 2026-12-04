"""book.json (итог) и ir.json (отладка: блоки и их текст)."""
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
