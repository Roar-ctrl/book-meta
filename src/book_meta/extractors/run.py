"""Стадия extract: BookIR + источник -> Extracted."""
from __future__ import annotations

from book_meta.config import Config
from book_meta.extractors.formulas import cascade
from book_meta.ir import BookIR
from book_meta.models.extracted import Extracted
from book_meta.readers.base import BookSource


def extract_all(ir: BookIR, source: BookSource, config: Config) -> Extracted:
    extracted = Extracted()
    cascade.extract_into(ir, source, config, extracted)
    # TODO: figures, tables, bibliography, references, toc
    return extracted
