"""Контракт чтения книги: любой формат сводится к `BookIR`. Reader не знает, что такое LaTeX."""
from __future__ import annotations

from typing import Protocol

from PIL import Image

from book_meta.ir import BookIR
from book_meta.models.location import Rect


class BookSource(Protocol):
    format: str

    def read_ir(self) -> BookIR: ...
    def render(self, page: int, bbox: Rect, dpi: int) -> Image.Image: ...  # PDF / DjVu
    def asset(self, ref: str) -> bytes: ...                                # assets EPUB / DjVu
