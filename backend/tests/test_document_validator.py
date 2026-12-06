from app.ai.document_validator import validate_document, DocumentValidationError
import pytest

def test_empty_file_rejected():
    with pytest.raises(DocumentValidationError):
        validate_document(b"", "x.pdf", "application/pdf")

def test_signature_mismatch_rejected():
    with pytest.raises(DocumentValidationError):
        validate_document(b"not a pdf", "x.pdf", "application/pdf")

def test_extension_mismatch_rejected():
    with pytest.raises(DocumentValidationError):
        validate_document(
            bytes((0x89, 0x50, 0x4E, 0x47, 0x0D, 0x0A, 0x1A, 0x0A)),
            "x.jpg",
            "image/png"
        )

@pytest.mark.parametrize(
    'fmt,ext,mime',
    [('PNG', 'png', 'image/png'), ('JPEG', 'jpg', 'image/jpeg'), ('WEBP', 'webp', 'image/webp')]
)
def test_valid_image_accepted(fmt, ext, mime):
    from PIL import Image
    from io import BytesIO
    output = BytesIO()
    Image.new('RGB', (32, 32), 'white').save(output, format=fmt)
    actual, digest = validate_document(output.getvalue(), 'x.'+ext, mime)
    assert actual == mime and len(digest) == 64

def test_truncated_image_rejected():
    with pytest.raises(DocumentValidationError):
        validate_document(b'\x89PNG\r\n\x1a\n', 'x.png', 'image/png')

def test_mime_extension_mismatch_rejected():
    with pytest.raises(DocumentValidationError):
        validate_document(b"%PDF-1.4", "x.png", "image/png")
