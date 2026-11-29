"""Local OCR for images and scanned PDFs; preserve native PDF text."""
from pathlib import Path
import subprocess
import tempfile


def _ocr(path):
    return subprocess.run(['tesseract', str(path), 'stdout', '-l', 'eng'],
                          check=True, capture_output=True, text=True, timeout=90).stdout


def extract_text(path, mime_type=''):
    p = Path(path)
    try:
        if mime_type == 'application/pdf' or p.suffix.lower() == '.pdf':
            from pypdf import PdfReader
            pages = []
            used_ocr = False
            with tempfile.TemporaryDirectory() as tmp:
                for number, page in enumerate(PdfReader(str(p)).pages, 1):
                    text = page.extract_text() or ''
                    if not text.strip():
                        prefix = Path(tmp) / 'page'
                        subprocess.run(['pdftoppm', '-f', str(number), '-l', str(number),
                                        '-r', '200', '-png', '-singlefile', str(p), str(prefix)],
                                       check=True, capture_output=True, timeout=90)
                        text = _ocr(prefix.with_suffix('.png'))
                        used_ocr = True
                    pages.append(text)
            return '\n'.join(pages), 'pdf_text+tesseract' if used_ocr else 'pdf_text'
        return _ocr(p), 'tesseract'
    except Exception as exc:
        return '', f'ocr_error: {type(exc).__name__}'
