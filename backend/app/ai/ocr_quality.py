"""Quality heuristics for OCR input and output. Indicators only, not eligibility signals."""
import re
from PIL import Image

def image_quality(image: Image.Image):
    gray = image.convert("L")
    width, height = gray.size
    pixels = list(gray.resize((min(width, 500), min(height, 500))).getdata())
    mean = sum(pixels)/len(pixels) if pixels else 0
    variance = sum((p-mean)**2 for p in pixels)/len(pixels) if pixels else 0
    std = variance**0.5
    return {"width": width, "height": height, "resolution_ok": width >= 900 and height >= 600,
            "brightness_mean": round(mean, 2), "contrast_std": round(std, 2), "low_contrast": std < 25,
            "too_dark": mean < 60, "too_bright": mean > 220}

def text_quality(text: str):
    clean = text or ""
    chars = len(clean)
    words = len(re.findall(r"\w+", clean))
    nonprintable = sum(1 for c in clean if not c.isprintable() and c not in "\n\t")
    ratio = nonprintable/max(chars, 1)
    return {"characters": chars, "words": words, "empty": not clean.strip(), "sparse": words < 8,
            "nonprintable_ratio": round(ratio, 4), "suspect_text": ratio > 0.05}

def quality_flags(image_metrics=None, text_metrics=None):
    flags = []
    if image_metrics:
        if not image_metrics.get("resolution_ok"):
            flags.append("LOW_RESOLUTION")
        if image_metrics.get("low_contrast"):
            flags.append("LOW_CONTRAST")
        if image_metrics.get("too_dark"):
            flags.append("TOO_DARK")
        if image_metrics.get("too_bright"):
            flags.append("TOO_BRIGHT")
    if text_metrics:
        if text_metrics.get("empty"):
            flags.append("NO_TEXT")
        elif text_metrics.get("sparse"):
            flags.append("SPARSE_TEXT")
        if text_metrics.get("suspect_text"):
            flags.append("SUSPECT_TEXT")
    return flags
