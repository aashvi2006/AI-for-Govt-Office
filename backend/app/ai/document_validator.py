"""Secure validation helpers for uploaded government application documents."""
from hashlib import sha256
from pathlib import Path
from pypdf import PdfReader
from io import BytesIO

MAX_FILE_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 30
ALLOWED = {
    "application/pdf": (".pdf",),
    "image/jpeg": (".jpg", ".jpeg"),
    "image/png": (".png",),
    "image/webp": (".webp",),
}

class DocumentValidationError(ValueError):
    pass

def validate_document(content: bytes, filename: str, declared_mime: str):
    if not content:
        raise DocumentValidationError("The uploaded file is empty.")
    if len(content) > MAX_FILE_BYTES:
        raise DocumentValidationError("File exceeds 10 MB.")
    suffix = Path(filename or "").suffix.lower()
    if declared_mime not in ALLOWED or suffix not in ALLOWED[declared_mime]:
        raise DocumentValidationError("Unsupported file type or extension/MIME mismatch.")

    detected = None
    if content.startswith(b"%PDF-"):
        detected = "application/pdf"
    elif content.startswith(bytes((0xFF, 0xD8, 0xFF))):
        detected = "image/jpeg"
    elif content.startswith(bytes((0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A))):
        detected = "image/png"
    elif content.startswith(b"RIFF") and content[8:12] == b"WEBP":
        detected = "image/webp"
    if detected != declared_mime:
        raise DocumentValidationError("File signature does not match the declared file type.")

    if detected == "application/pdf":
        try:
            reader = PdfReader(BytesIO(content), strict=True)
            if reader.is_encrypted:
                raise DocumentValidationError("Encrypted PDFs are not supported.")
            page_count = len(reader.pages)
            if page_count == 0:
                raise DocumentValidationError("PDF contains no pages.")
            if page_count > MAX_PDF_PAGES:
                raise DocumentValidationError(f"PDF exceeds {MAX_PDF_PAGES} pages.")
        except DocumentValidationError:
            raise
        except Exception as exc:
            raise DocumentValidationError("PDF is corrupted or invalid.") from exc

    else:
        try:
            from PIL import Image
            with Image.open(BytesIO(content)) as image:
                if image.width * image.height > 40_000_000:
                    raise ValueError('Image too large')
                image.verify()
            with Image.open(BytesIO(content)) as image:
                image.load()
        except Exception as exc:
            raise DocumentValidationError('Image is corrupted or invalid.') from exc
    return detected, sha256(content).hexdigest()
