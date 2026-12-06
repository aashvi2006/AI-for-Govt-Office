"""Deterministic, explainable comparisons across application and extracted document data."""
import re, unicodedata
from datetime import datetime
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher

ALIASES = {
    'full_name': {'full_name', 'name', 'applicant_name', 'citizen_name', 'account_holder', 'student_name', 'candidate_name', 'holder_name', 'beneficiary_name', 'name_of_student', 'name_of_applicant', 'name_of_candidate', 'name_of_holder', 'name_of_the_student', 'name_of_the_applicant', 'name_of_the_candidate', 'name_of_citizen', 'name_of_beneficiary', 'name_of_the_holder'},
    'date_of_birth': {'date_of_birth', 'dob', 'd_o_b', 'birth_date', 'birthdate', 'dateofbirth'},
    'address': {'address', 'residential_address', 'current_address', 'permanent_address', 'postal_address', 'home_address', 'present_address', 'correspondence_address', 'mailing_address', 'residence_address', 'address_of_applicant'},
    'gender': {'gender', 'sex'},
    'institution': {'institution', 'institution_name', 'school', 'school_name', 'college', 'college_name', 'university', 'university_name', 'institute', 'institute_name', 'educational_institution', 'name_of_school', 'name_of_college', 'name_of_university', 'name_of_institution', 'name_of_the_school', 'name_of_the_college', 'name_of_the_university', 'name_of_the_institution'},
    'document_number': {'document_number', 'id_number'},
    'aadhaar_number': {'aadhaar_number', 'aadhaar', 'aadhar_number', 'aadhar'},
    'pan_number': {'pan_number', 'pan'},
    'income_amount': {'income_amount', 'annual_income', 'income', 'annual_family_income', 'family_income', 'total_income', 'annual_household_income', 'income_per_annum'},
    'monthly_income': {'monthly_income', 'monthly_salary', 'income_per_month', 'monthly_family_income', 'monthly_household_income'},
    'issue_date': {'issue_date', 'date_of_issue', 'certificate_issue_date', 'income_certificate_issue_date'},
    'account_number': {'account_number', 'bank_account_number'},
    'ifsc': {'ifsc', 'ifsc_code'},
}


def canonical(key):
    k = re.sub(
        r'[^a-z0-9]+',
        '_',
        re.sub(r'([a-z0-9])([A-Z])', r'\1_\2', str(key)).lower()
    ).strip('_')
    for target, aliases in ALIASES.items():
        if k in aliases:
            return target
    return k


def normalize(value, field):
    if value is None:
        return None
    s = unicodedata.normalize('NFKC', str(value)).strip().casefold()
    if not s:
        return None
    if field == 'gender':
        return {'m': 'male', 'f': 'female', 'पुरुष': 'male', 'महिला': 'female'}.get(s, s)
    if field in {'full_name', 'address', 'institution'}:
        return ' '.join(''.join(c if c.isalnum() or unicodedata.category(c).startswith('M') else ' ' for c in s).split())
    if field in {'date_of_birth', 'issue_date', 'expiry_date'}:
        for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y', '%d.%m.%Y', '%d %B %Y', '%d %b %Y'):
            try:
                return datetime.strptime(s, fmt).date().isoformat()
            except ValueError:
                pass
        return None
    if field in ('income_amount', 'monthly_income'):
        s = re.sub(r'^(?:₹|inr|rs\.?)\s*', '', s).replace(',', '').strip()
        s = re.sub(r'\s*/-$', '', s).strip()
        try:
            n = Decimal(s)
            return format(n.normalize(), 'f') if n.is_finite() else None
        except InvalidOperation:
            return None
    return ''.join(c for c in s if c.isalnum())


def compare_sources(form_data, document_reports, confidence_threshold=0.65):
    """Return discrepancy findings and comparison metadata. Never makes eligibility decisions."""
    sources = []
    for key, value in (form_data or {}).items():
        c = canonical(key)
        n = normalize(value, c)
        if n:
            sources.append({
                'source': 'application_form',
                'label': key,
                'field': c,
                'value': str(value),
                'normalized': n
            })
    seen_facts = set()
    for doc in document_reports or []:
        if doc.get('classification') and doc['classification'].get('status') != 'match':
            continue
        details = doc.get('fieldDetails') or {}
        for key, value in (doc.get('fields') or {}).items():
            if value is None or str(value).strip() == '' :
                continue
            c = canonical(key)
            detail = details.get(key, {})
            if detail.get('evidence_valid') is not True:
                continue
            confidence = detail.get('confidence')
            if confidence is not None and float(confidence) < confidence_threshold:
                continue
            source = ('content:' + doc['_contentHash']) if doc.get('_contentHash') else doc.get('documentId') or f'document_{len(sources)}'
            normalized = normalize(value, c)
            fact = (source, c, normalized)
            if fact in seen_facts:
                continue
            seen_facts.add(fact)
            sources.append({
                'source': source,
                'sourceLabel': doc.get('documentType', 'document'),
                'label': key,
                'field': c,
                'value': str(value),
                'normalized': normalized,
                'documentId': doc.get('documentId')
            })
    groups = {}
    for s in sources:
        groups.setdefault(s['field'], []).append(s)
    findings = []
    compared = 0
    consistent = 0
    for field, items in groups.items():
        # Only compare values from distinct sources; do not compare multiple fields within one source.
        for i, left in enumerate(items):
            for right in items[i+1:]:
                if left['source'] == right['source']:
                    continue
                if not left['normalized'] or not right['normalized']:
                    continue
                compared += 1
                if left['normalized'] == right['normalized']:
                    consistent += 1
                    continue
                # Names can be OCR imperfect; similarity is context for review, not an automatic pass.
                similarity = SequenceMatcher(
                    None,
                    left['normalized'],
                    right['normalized']
                ).ratio() if field == 'full_name' else None
                findings.append({
                    'type': 'consistency_check',
                    'severity': 'medium',
                    'title': f'{field.replace("_", " ").title()} mismatch',
                    'description': f'Values differ between {left.get("sourceLabel", left["source"])} and {right.get("sourceLabel", right["source"])}. Officer review is recommended.',
                    'status': 'WARNING',
                    'fieldAffected': field,
                    'evidence': {
                        'field': field,
                        'sourceA': left.get('sourceLabel', left['source']),
                        'valueA': left['value'],
                        'sourceB': right.get('sourceLabel', right['source']),
                        'valueB': right['value'],
                        'nameSimilarity': round(similarity, 3) if similarity is not None else None,
                        'comparison': 'normalized exact comparison'
                    }
                })
    score = None if compared == 0 else round(100*consistent/compared)
    return findings, score, {
        'comparisons': compared,
        'consistent': consistent,
        'discrepancies': len(findings),
        'confidenceThreshold': confidence_threshold
    }
