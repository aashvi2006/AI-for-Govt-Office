"""Present AI findings separately from authoritative officer verdicts."""
from app.ai.deterministic_verification import canonical, normalize


def document_summary(document, report=None, form=None):
    report = report or {}
    details = report.get('fieldDetails') or {}
    fields = []
    form = {canonical(k): v for k, v in (form or {}).items()}
    for key, detail in details.items():
        value = detail.get('value')
        if value is None or not detail.get('evidence_valid'):
            continue
        field = canonical(key)
        original = form.get(field)
        left, right = normalize(value, field), normalize(original, field)
        fields.append({
            'field': key,
            'extractedValue': str(value),
            'formValue': None if original is None else str(original),
            'matches': left == right if left is not None and right is not None and report.get('classification', {}).get('status') == 'match' else None,
            'confidence': None,
            'evidence': detail.get('evidence')
        })
    if not report:
        state, notes = 'pending', 'Uploaded. Run the AI check to process this document.'
    elif report.get('ocrStatus') != 'completed' or report.get('extractionStatus') != 'validated':
        state, notes = 'processing_failed', ('OCR could not read the document completely.' if report.get('ocrStatus') != 'completed' else report.get('notes') or 'Automated processing incomplete; officer review required.')
    elif report.get('classification', {}).get('status') != 'match' or not fields or any(f['matches'] is False for f in fields) or any(f.get('status') in ('review', 'missing', 'processing_failed') for f in report.get('feedback', [])):
        state, notes = 'review', 'Scan completed; document type or extracted information requires review.'
    else:
        state, notes = 'scan_completed', 'Evidence-backed fields extracted. Officer verification is still required.'
    return {
        'status': document.status,
        'processingStatus': state,
        'aiConfidence': None,
        'aiNotes': notes,
        'extractedFields': fields
    }
