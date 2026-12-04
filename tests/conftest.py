import sys
import types

import pymupdf
import pytest

# Нормированные регионы, которые "находит" фальшивая layout-модель (x0, y0, x1, y1).
TEXT_TOP = (0.10, 0.08, 0.90, 0.14)
FORMULA = (0.35, 0.44, 0.65, 0.50)
TEXT_BOTTOM = (0.10, 0.80, 0.90, 0.86)


@pytest.fixture
def pdf_path(tmp_path):
    """Одностраничный PDF: абзац, выключная формула (текстовым слоем), абзац."""
    path = tmp_path / "book.pdf"
    doc = pymupdf.open()
    page = doc.new_page(width=595, height=842)
    page.insert_text((60, 100), "Introduction to mechanics", fontsize=12)
    page.insert_text((250, 400), "E = mc2", fontsize=14)
    page.insert_text((60, 700), "Energy is conserved.", fontsize=12)
    doc.save(path)
    doc.close()
    return path


class _FakeLayoutDetection:
    def __init__(self, **kwargs):
        pass

    def predict(self, img, batch_size=1):
        h, w = img.shape[:2]
        boxes = [
            {"label": label, "score": 0.95, "coordinate": [x0 * w, y0 * h, x1 * w, y1 * h]}
            for label, (x0, y0, x1, y1) in (("text", TEXT_TOP), ("formula", FORMULA), ("text", TEXT_BOTTOM))
        ]
        return [{"res": {"boxes": boxes}}]


class _FakeFormulaRecognition:
    def __init__(self, **kwargs):
        pass

    def predict(self, imgs, batch_size=1):
        return [{"res": {"rec_formula": "$$ E = mc^{2} \\tag{1} $$"}} for _ in imgs]


@pytest.fixture
def fake_paddle(monkeypatch):
    """Подменяет paddleocr: реальные PaddleLayout и PaddleFormulaRecognizer работают, моделей нет."""
    fake = types.SimpleNamespace(LayoutDetection=_FakeLayoutDetection, FormulaRecognition=_FakeFormulaRecognition)
    monkeypatch.setitem(sys.modules, "paddleocr", fake)
