from app.ai.ocr_quality import text_quality, quality_flags
from app.ai.ocr_v2 import preprocess_image
from PIL import Image

def test_empty_text_quality():
    q = text_quality("")
    assert q["empty"] and q["sparse"]

def test_sparse_text_flag():
    assert "SPARSE_TEXT" in quality_flags(None, text_quality("one two"))

def test_preprocess_preserves_dimensions():
    image = Image.new("RGB", (1000, 700), color="white")
    processed, metrics = preprocess_image(image)
    assert processed.size == (1000, 700) and metrics["resolution_ok"] is True
