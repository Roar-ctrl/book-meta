"""Разбор спецификации страниц из CLI."""
from __future__ import annotations


def parse_page_spec(spec: str | None, n_pages: int) -> list[int] | None:
    """'3', '5-9', '1,4,7-8' (с единицы) -> отсортированные индексы с нуля. None -> все страницы."""
    if not spec:
        return None
    pages: set[int] = set()
    for part in spec.split(","):
        a, _, b = part.strip().partition("-")
        pages.update(range(int(a), int(b or a) + 1))
    return sorted(p - 1 for p in pages if 1 <= p <= n_pages)
