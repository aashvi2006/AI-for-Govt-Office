"""Page-aware OCR with preprocessing, quality indicators, and explicit failures. Additive to Phase 1."""
from pathlib import Path
from io import BytesIO
import subprocess, tempfile
from PIL import Image, ImageOps, ImageEnhance, ImageFilter
from app.ai.ocr_quality import image_quality, text_quality, quality_flags
TIMEOUT_SECONDS = 90
PDF_RENDER_DPI = 220

def preprocess_image(image: Image.Image):
    original = ImageOps.exif_transpose(image)
    metrics = image_quality(original)
    image = ImageOps.grayscale(original)
    image = ImageOps.autocontrast(image, cutoff=1)
    image = ImageEnhance.Contrast(image).enhance(1.25)
    image = image.filter(ImageFilter.MedianFilter(3))
    image = image.filter(ImageFilter.SHARPEN)
    return image, metrics

def run_tesseract(image_path, language="eng"):
    return subprocess.run(["tesseract", str(image_path), "stdout", "-l", language, "--psm", "3"],
      capture_output=True, text=True, check=True, timeout=TIMEOUT_SECONDS).stdout

def ocr_image_bytes(content: bytes, language="eng", page_number=1):
    try:
        with Image.open(BytesIO(content)) as source:
            source.load()
            processed, im_metrics = preprocess_image(source)
            with tempfile.TemporaryDirectory() as tmp:
                image_path = Path(tmp)/"processed.png"
                processed.save(image_path, format="PNG")
                text = run_tesseract(image_path, language)
        tm = text_quality(text)
        return {"page": page_number, "text": text, "engine": "tesseract_preprocessed", "status": "completed" if text.strip() else "failed",
                "image_quality": im_metrics, "text_quality": tm, "flags": quality_flags(im_metrics, tm), "error": None}
    except Exception as exc:
        return {"page": page_number, "text": "", "engine": "tesseract_preprocessed", "status": "failed",
                "image_quality": None, "text_quality": text_quality(""), "flags": ["PROCESSING_FAILED"],
                "error": type(exc).__name__}

def _render_pdf_page(path, number, tmpdir):
    prefix = Path(tmpdir)/f"page_{number}"
    subprocess.run([
        "pdftoppm",
        "-f",
        str(number),
        "-l",
        str(number),
        "-r",
        str(PDF_RENDER_DPI),
        "-png",
        "-singlefile",
        str(path),
        str(prefix)
    ],
      check=True, capture_output=True, timeout=TIMEOUT_SECONDS)
    return prefix.with_suffix(".png")

def process_document(path, mime_type="", language="eng"):
    """Returns page-level data and aggregate; page errors are not hidden."""
    p = Path(path)
    is_pdf = mime_type == "application/pdf" or p.suffix.lower() == ".pdf"
    pages = []
    try:
        if is_pdf:
            from pypdf import PdfReader
            reader = PdfReader(str(p), strict=True)
            if reader.is_encrypted:
                raise ValueError("encrypted_pdf")
            if not reader.pages:
                raise ValueError("empty_pdf")
            with tempfile.TemporaryDirectory() as tmp:
                for index, page in enumerate(reader.pages, 1):
                    native = page.extract_text() or ""
                    if native.strip():
                        tm = text_quality(native)
                        pages.append({"page": index, "text": native, "engine": "pdf_native_text", "status": "completed",
                          "image_quality": None, "text_quality": tm, "flags": quality_flags(None, tm), "error": None})
                    else:
                        try:
                            image_path = _render_pdf_page(p, index, tmp)
                            with Image.open(image_path) as im:
                                im.load()
                                data = BytesIO()
                                im.save(data, format="PNG")
                            pages.append(ocr_image_bytes(data.getvalue(), language, index))
                        except Exception as exc:
                            pages.append({"page": index, "text": "", "engine": "pdf_render+tesseract", "status": "failed",
                              "image_quality": None, "text_quality": text_quality(""), "flags": ["RENDER_FAILED"],
                              "error": type(exc).__name__})
        else: pages.append(ocr_image_bytes(p.read_bytes(), language, 1))
    except Exception as exc:
        return {"status": "failed", "pages": pages, "text": "", "engine": "ocr_v2", "flags": ["DOCUMENT_PROCESSING_FAILED"],
                "error": type(exc).__name__}
    failed = sum(1 for pg in pages if pg["status"] != "completed")
    merged = "\n\n".join(pg["text"] for pg in pages)
    flags = sorted(set(flag for pg in pages for flag in pg.get("flags", [])))
    if failed:
        flags.append("ONE_OR_MORE_PAGES_FAILED")
    status = "failed" if not merged.strip() or failed == len(pages) else "partial" if failed else "completed"
    return {
        "status": status,
        "pages": pages,
        "text": merged,
        "engine": "ocr_v2",
        "flags": sorted(set(flags)),
        "error": None
    }
