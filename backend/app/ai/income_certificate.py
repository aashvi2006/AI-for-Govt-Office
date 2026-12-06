"""Conservative OCR-backed extraction of labelled income certificate facts."""
import re
from app.ai.deterministic_verification import normalize

_AMOUNT = r'(?:₹|Rs\.?|INR)?[ \t]*[0-9]+(?:,[0-9]+)*(?:\.[0-9]{1,2})?(?:[ \t]*/-)?'
_DATE = r'(?:\d{4}-\d{1,2}-\d{1,2}|\d{1,2}[/.-]\d{1,2}[/.-]\d{4}|\d{1,2}[ \t]+[A-Za-z]{3,9}[ \t]+\d{4})'
_PATTERNS = {
    'income_amount': re.compile(r'^[ \t]*(?:(?:total[ \t]+)?annual[ \t]+(?:family[ \t]+|household[ \t]+)?income|(?:family[ \t]+)?income[ \t]+(?:per[ \t]+annum|from[ \t]+all[ \t]+sources)|वार्षिक[ \t]+आय)(?:[ \t]*\(?(?:in[ \t]+)?(?:Rs\.?|INR|₹)\)?)?[ \t]*(?:[:=–-][ \t]*|[ \t]+)(' + _AMOUNT + r')[ \t]*(?:only)?[ \t]*$', re.I | re.M),
    'issue_date': re.compile(r'^[ \t]*(?:certificate[ \t]+issue[ \t]+date|date[ \t]+of[ \t]+issue|issued[ \t]+on|issue[ \t]+date|जारी[ \t]+करने[ \t]+की[ \t]+तिथि)[ \t]*(?:[:=–-][ \t]*|[ \t]+)(' + _DATE + r')[ \t]*$', re.I | re.M),
}

def labelled_candidates(text, field):
    """Map distinct normalized values to literal OCR evidence; never guess."""
    found = {}
    pattern = _PATTERNS.get(field)
    if pattern:
        for match in pattern.finditer(text or ''):
            value = normalize(match.group(1), field)
            if value is not None:
                found.setdefault(value, match.group(0).strip())
    return found


def merge_income_fields(result, text):
    """Require an unambiguous labelled value for these two sensitive fields."""
    fields = result.setdefault('fields', {})
    details = result.setdefault('field_details', {})
    for field in _PATTERNS:
        found = labelled_candidates(text, field)
        if len(found) != 1:
            fields[field] = None
            details[field] = {'value': None, 'evidence': None, 'confidence': None, 'evidence_valid': False}
            continue
        value, evidence = next(iter(found.items()))
        prior = fields.get(field)
        if prior is not None and normalize(prior, field) != value:
            fields[field] = None
            details[field] = {'value': None, 'evidence': None, 'confidence': None, 'evidence_valid': False}
            continue
        fields[field] = value
        details[field] = {'value': value, 'evidence': evidence, 'confidence': None,
                          'evidence_valid': True, 'source': 'labelled_ocr'}
    return result
