"""Результат стадии extract: всё, что извлекли из BookIR. Остальные поля добавляются по мере появления extractors."""
from __future__ import annotations

from dataclasses import dataclass, field

from book_meta.models.formula import Formula


@dataclass
class Extracted:
    formulas: list[Formula] = field(default_factory=list)
    formula_crops: dict[str, bytes] = field(default_factory=dict)
    formula_issues: dict[str, list[str]] = field(default_factory=dict)
    # TODO: figures, tables, bibliography, references, toc
