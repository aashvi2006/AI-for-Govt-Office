"""Conservative OCR-based classification. Unknown/ambiguous documents require review."""
import re
PATTERNS = {
    'aadhaar': r'\baadhaar\b|आधार|unique identification authority',
    'pan': r'permanent account number|\bpan card\b',
    'income': r'income certificate|certificate of income|annual (?:family |household )?income|आय प्रमाण',
    'identity': r'identity card|identity proof|\bid card\b|student identity|identification card|employee identity',
    'residence': r'residence certificate|domicile certificate|निवास प्रमाण',
    'caste': r'caste certificate|जाति प्रमाण',
    'education': r'mark[ -]?sheet|statement of marks|grade[ -]?card|grade sheet|academic transcript|degree certificate|school leaving certificate|statement of grades',
    'bank': r'bank statement|bank passbook|pass book',
    'passport': r'\bpassport\s*(?:no\.?|number|of india)|republic of india.{0,30}passport',
    'driving_licence': r'driving licen[cs]e|driving license',
    'birth': r'birth certificate|certificate of birth|जन्म प्रमाण',
    'ration': r'ration card|राशन कार्ड',
    'voter': r'electors? photo identity card|voter identity card|election commission of india',
    'disability': r'disability certificate|unique disability id',
    'utility': r'electricity bill|water bill|utility bill',
    'employment': r'salary slip|pay slip|payslip|employment certificate',
}
def classify(text, expected):
    matches = [(k, m.group()) for k, p in PATTERNS.items() if (m := re.search(p, text or '', re.I))]
    # A generic identity label is less specific than a named identity document.
    if any(k in ('aadhaar', 'pan', 'passport', 'voter', 'driving_licence') for k, _ in matches):
        matches = [(k, m) for k, m in matches if k != 'identity']
    predicted = matches[0][0] if len(matches) == 1 else None
    expected = (expected or '').casefold()
    expected_group = next((k for k in PATTERNS if k in expected), None)
    if expected_group is None and ('marksheet' in expected or 'academic' in expected):
        expected_group = 'education'
    if expected_group is None and 'address' in expected:
        expected_group = 'residence'
    if 'identity' in expected and predicted in ('aadhaar', 'pan', 'passport', 'voter', 'driving_licence'):
        expected_group = predicted
    return {
        'predicted': predicted,
        'expected': expected,
        'evidence': [m for _, m in matches],
        'status': 'detected' if predicted and expected == 'auto' else 'unknown' if not predicted or not expected_group else 'match' if predicted == expected_group else 'mismatch'
    }
