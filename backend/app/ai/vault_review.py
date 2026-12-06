"""Advisory review of all extracted fields, never issuer authentication."""
from datetime import date
import re
from decimal import Decimal, InvalidOperation
from app.ai.deterministic_verification import normalize
from app.ai.extraction_schemas import expected_fields
from app.ai.field_aliases import valid_value

CORE_FIELDS = {'income': ('full_name', 'income_amount'), 'identity': ('full_name', 'date_of_birth', 'gender'),
               'aadhaar': ('full_name', 'aadhaar_number'), 'pan': ('full_name', 'pan_number'),
               'education': ('full_name', 'institution'), 'residence': ('full_name', 'address'),
               'caste': ('full_name', 'category'), 'bank': ('account_holder',)}

def review_document(result):
    classification = result.get('classification') or {}
    predicted = classification.get('predicted')
    details = result.get('field_details') or {}
    findings = []
    def add(field, status, message):
        findings.append({'field': field, 'status': status, 'message': message})
    if not predicted:
        add('document_type', 'review', 'Document type could not be established; review the original.')
    elif classification.get('status') == 'mismatch':
        add('document_type', 'review', 'Detected document type differs from the requested type.')
    else:
        matched = classification.get('matched_categories', [])
        add('document_type', 'passed', ('Field rules satisfied: '+', '.join(matched)+'.' if matched else 'Document type detected from readable text.'))
    if result.get('ocr_status') != 'completed':
        add('ocr', 'processing_failed', 'Some or all text could not be read. Try a clearer scan.')
    if result.get('extraction_status') != 'validated':
        add('extraction', 'processing_failed', 'AI extraction incomplete. Retry before relying on these details.')
    for flag in result.get('ocr_flags', []):
        # Image-quality heuristics are not a failed classification when the
        # required evidence is legible. Actual OCR failures stay blocking.
        informational = flag in {'LOW_RESOLUTION', 'LOW_CONTRAST', 'TOO_DARK', 'TOO_BRIGHT', 'SPARSE_TEXT'} and bool(classification.get('matched_categories')) and result.get('ocr_status') == 'completed' and result.get('extraction_status') == 'validated'
        add('quality', 'info' if informational else 'review', str(flag).replace('_', ' ').capitalize())
    core = CORE_FIELDS.get(predicted, ())
    if predicted == 'income' and classification.get('matched_rules', {}).get('income') == ['full_name', 'monthly_income']:
        core = ('full_name', 'monthly_income')
        add('income_period', 'info', 'Monthly income is not annual income; no annual amount has been inferred.')
    for field in sorted(set(expected_fields(predicted or 'default')) | set(details)):
        detail = details.get(field) or {}
        value = detail.get('value')
        if not value or not detail.get('evidence_valid'):
            add(field, 'missing' if field in core else 'not_checked', 'No evidence-backed value found.')
            continue
        problem = None
        confidence = detail.get('confidence')
        if isinstance(confidence, (int, float)) and confidence < 0.65:
            problem = 'Low extraction confidence; compare this value against the original.'
        if field == 'gender' and not valid_value(field, value):
            problem = 'Gender value could not be interpreted.'
        if field in ('date_of_birth', 'issue_date', 'expiry_date'):
            normalized = normalize(value, field)
            if not normalized:
                problem = 'Date format could not be validated.'
            elif field != 'expiry_date' and normalized > date.today().isoformat():
                problem = 'Date is in the future; check the original.'
            elif field == 'expiry_date' and normalized < date.today().isoformat():
                problem = 'Document may have expired.'
        elif field in ('income_amount', 'monthly_income'):
            try:
                n = Decimal(normalize(value, field) or 'NaN')
                if not n.is_finite() or n < 0: problem = 'Income must be a non-negative number.'
            except InvalidOperation: problem = 'Income could not be interpreted.'
        elif field == 'pan_number' and not re.fullmatch(r'[A-Z]{5}[0-9]{4}[A-Z]', re.sub(r'\s+', '', str(value)).upper()):
            problem = 'PAN format does not match the expected pattern.'
        elif field == 'aadhaar_number' and not re.fullmatch(r'[0-9]{12}', re.sub(r'\s+', '', str(value))):
            problem = 'Full Aadhaar number not established (masked numbers require review).'
        elif field == 'ifsc' and not re.fullmatch(r'[A-Z]{4}0[A-Z0-9]{6}', str(value).upper()):
            problem = 'IFSC format needs review.'
        add(field, 'review' if problem else 'passed', problem or 'Value supported by document text; not independently authenticated.')
    issue = normalize((details.get('issue_date') or {}).get('value'), 'issue_date')
    expiry = normalize((details.get('expiry_date') or {}).get('value'), 'expiry_date')
    if issue and expiry and expiry < issue:
        add('date_consistency', 'review', 'Expiry date precedes issue date.')
    return findings
