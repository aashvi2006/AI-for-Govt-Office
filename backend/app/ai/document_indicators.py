"""Phase 9 advisory document indicators; never an authenticity/eligibility verdict."""
from __future__ import annotations
import os, re
from datetime import date, datetime, timezone
from pathlib import Path

DATE_RE = re.compile(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2})\b')
LABEL_RE = re.compile(
    r'(issue|issued|valid\s*from|expiry|expires|valid\s*until|validity|certificate|certification|registration|serial|document\s*(?:no|number))',
    re.I
)


def _parse_date(value: str):
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%m/%d/%Y', '%d/%m/%y', '%d-%m-%y'):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            pass
    return None


def analyze_document_indicators(
    file_path: str,
    document_type: str,
    ocr_text: str = '',
    today: date | None = None
):
    today = today or date.today()
    text = ocr_text or ''
    findings = []
    def add(code, status, title, message, evidence=None):
        findings.append({
            'code': code,
            'status': status,
            'title': title,
            'message': message,
            'evidence': evidence
        })

    # Optional certificate/serial pattern supplied by deployment configuration.
    configured_pattern = os.getenv('DOCUMENT_CERTIFICATE_REGEX', '').strip()
    cert_matches = re.findall(
        r'(?i)(?:certificate|certification|registration|serial|document\s*(?:no|number)|id\s*(?:no|number))\s*[:#-]?\s*([A-Z0-9/-]{3,40})',
        text
    )
    if cert_matches:
        candidates = [x.strip() for x in cert_matches]
        if configured_pattern:
            try:
                valid = [x for x in candidates if re.fullmatch(configured_pattern, x)]
                add('certificate_format', 'PASS' if valid else 'WARNING', 'Certificate number format',
                    'A candidate identifier matches the configured format.' if valid else 'Candidate identifier(s) do not match the configured format.', candidates[:5])
            except re.error:
                add(
                    'certificate_format',
                    'UNAVAILABLE',
                    'Certificate number format',
                    'Configured validation pattern is invalid; format check skipped.'
                )
        else:
            add(
                'certificate_format',
                'INFO',
                'Certificate number format',
                'Candidate identifier(s) detected; no service-specific format is configured, so format validity is not asserted.',
                candidates[:5]
            )
    else:
        add(
            'certificate_format',
            'UNAVAILABLE',
            'Certificate number format',
            'No clearly labelled certificate/serial number was detected in OCR text.'
        )

    # Extract labelled date mentions and perform conservative issue/expiry checks.
    labelled = []
    lines = text.splitlines()
    for line in lines:
        if LABEL_RE.search(line):
            for raw in DATE_RE.findall(line):
                parsed = _parse_date(raw)
                if parsed:
                    labelled.append((line.strip()[:200], parsed, raw))
    issue = [x for x in labelled if re.search(r'issue|issued|valid\s*from', x[0], re.I)]
    expiry = [x for x in labelled if re.search(
        r'expiry|expires|valid\s*until|validity',
        x[0],
        re.I
    )]
    if not labelled:
        add(
            'date_consistency',
            'UNAVAILABLE',
            'Date consistency',
            'No labelled dates could be confidently detected.'
        )
    else:
        if issue and expiry:
            i = max(x[1] for x in issue)
            e = min(x[1] for x in expiry)
            add(
                'date_order',
                'PASS' if i <= e else 'WARNING',
                'Issue/expiry date order',
                'Issue date precedes expiry date.' if i <= e else 'Detected issue date is after expiry date.',
                {'issueDate': i.isoformat(), 'expiryDate': e.isoformat()}
            )
        else:
            add(
                'date_order',
                'UNAVAILABLE',
                'Issue/expiry date order',
                'Could not confidently identify both an issue date and an expiry date.'
            )
        for line, dt, raw in expiry:
            add(
                'expiry_status',
                'WARNING' if dt < today else 'PASS',
                'Expiry check',
                f'Detected expiry date {dt.isoformat()} is past.' if dt < today else f'Detected expiry date {dt.isoformat()} is not past.',
                raw
            )
        for line, dt, raw in issue:
            if dt > today:
                add(
                    'future_issue_date',
                    'WARNING',
                    'Future issue date',
                    f'Detected issue date {dt.isoformat()} is in the future.',
                    raw
                )

    # QR decode is optional; absence of decoder is clearly surfaced.
    qr_payloads = []
    qr_status = 'UNAVAILABLE'
    suffix = Path(file_path).suffix.lower()
    if suffix in ('.png', '.jpg', '.jpeg', '.webp'):
        try:
            import cv2
            image = cv2.imread(file_path)
            if image is not None:
                detector = cv2.QRCodeDetector()
                decoded, points, _ = detector.detectAndDecode(image)
                qr_status = 'PASS' if decoded else 'NOT_FOUND'
                if decoded:
                    qr_payloads = [decoded[:1000]]
        except Exception:
            qr_status = 'UNAVAILABLE'
    add(
        'qr_extraction',
        qr_status,
        'QR code extraction',
        'QR payload detected; payload is not automatically trusted or opened.' if qr_payloads else ('No QR payload was detected.' if qr_status == 'NOT_FOUND' else 'QR extraction is unavailable for this file or decoder.'),
        qr_payloads or None
    )

    # Inspect PDF form fields for signature widgets; does not cryptographically validate them.
    signature_status = 'UNAVAILABLE'
    signature_note = 'Signature validation is unsupported or unavailable for this file.'
    if suffix == '.pdf':
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            fields = reader.get_fields() or {}
            sig_fields = [
                name for name,
                field in fields.items() if getattr(field, 'get', '') and str(field.get('/FT', '')) == '/Sig'
            ]
            signature_status = 'INFO' if sig_fields else 'NOT_FOUND'
            signature_note = ('Signature field(s) present; cryptographic integrity and signer trust were not validated.' if sig_fields else 'No PDF signature form field detected. This does not rule out other signature types.')
        except Exception:
            signature_status = 'UNAVAILABLE'
    add('digital_signature', signature_status, 'Digital signature indicator', signature_note)

    # Preliminary metadata indicators; metadata alone is not proof of tampering.
    meta = []
    if suffix in ('.png', '.jpg', '.jpeg', '.webp'):
        try:
            from PIL import Image
            with Image.open(file_path) as im:
                if im.info:
                    meta.append('Image metadata/ancillary information present.')
                else: meta.append('No common image metadata detected.')
        except Exception:
            meta.append('Image metadata could not be inspected.')
    elif suffix == '.pdf':
        try:
            from pypdf import PdfReader
            md = PdfReader(file_path).metadata
            meta.append('PDF metadata present.' if md else 'No PDF metadata detected.')
        except Exception:
            meta.append('PDF metadata could not be inspected.')
    add(
        'manipulation_indicator',
        'INFO',
        'Preliminary file indicators',
        ' '.join(meta) if meta else 'No supported metadata inspection was performed. Metadata presence/absence is not proof of manipulation.'
    )

    return {'documentType': document_type, 'generatedAt': datetime.now(timezone.utc).isoformat(), 'indicators': findings,
            'summary': 'Preliminary, rule-based indicators only. These checks do not establish document authenticity, fraud, eligibility, or a final decision.',
            'trustedIssuerVerification': 'NOT_PERFORMED', 'trustedIssuerReason': 'No authoritative issuer integration or authorized source configured.'}
