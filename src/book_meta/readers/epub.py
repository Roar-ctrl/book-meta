"""EPUB: заглушка tracer bullet. TODO: DOM -> блоки, MathML/TeX-аннотации, assets из zip."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image

from book_meta.ir import BookIR
from book_meta.models.location import Rect

_MSG = "EPUB пока не реализован" # TODO: Вообще всё вот это


class EpubSource:
    format = "epub"

    def __init__(self, path: str | Path, **_: Any) -> None:
        self.path = Path(path)

    def read_ir(self) -> BookIR:
        raise NotImplementedError(_MSG)

    def render(self, page: int, bbox: Rect, dpi: int) -> Image.Image:
        raise NotImplementedError(_MSG)

    def asset(self, ref: str) -> bytes:
        raise NotImplementedError(_MSG)
