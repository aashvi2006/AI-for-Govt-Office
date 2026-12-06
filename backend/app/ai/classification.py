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

# Field-based categories are the decisive rules after extraction. Title detection
# remains a preliminary schema hint, not a substitute for the required fields.
FIELD_RULES = {
    'identity': ('full_name', 'date_of_birth', 'gender'),
    'income': ('full_name', 'income_amount'),
    'education': ('institution', 'full_name'),
    'residence': ('full_name', 'address'),
}
IDENTITY_TYPES = {'aadhaar', 'pan', 'passport', 'voter', 'driving_licence'}

def specific_type(value):
    value = re.sub(r'[^a-z0-9]+', '_', (value or '').lower()).strip('_')
    aliases = {'pan_card': 'pan', 'aadhaar_card': 'aadhaar', 'aadhar': 'aadhaar', 'aadhar_card': 'aadhaar', 'voter_id': 'voter', 'driving_license': 'driving_licence', 'passport_document': 'passport'}
    return aliases.get(value, value)


def category(value):
    value = specific_type(value)
    if value in IDENTITY_TYPES:
        return 'identity'
    if 'marksheet' in value or 'academic' in value or 'education' in value:
        return 'education'
    if 'address' in value or 'residence' in value or 'domicile' in value:
        return 'residence'
    if 'income' in value:
        return 'income'
    if 'identity' in value:
        return 'identity'
    return value


def eligible_for_requirement(classification, requirement):
    """Do not treat a specialist title as proof of a broad field rule."""
    target = specific_type(requirement)
    if target in IDENTITY_TYPES:
        return target in classification.get('supported_types', [])
    broad = category(target)
    if broad in FIELD_RULES:
        return broad in classification.get('matched_categories', [])
    return target in classification.get('supported_types', [])


def classify_extracted(text, expected, details):
    from app.ai.field_aliases import valid_value
    from app.ai.deterministic_verification import canonical
    hint = classify(text, expected)
    facts = {}
    for field, detail in (details or {}).items():
        field = canonical(field)
        evidence = detail.get('evidence')
        if detail.get('evidence_valid') is True and evidence and evidence in (text or '') and valid_value(field, detail.get('value')):
            facts[field] = detail
    # Monthly income also establishes the income-proof category, but remains
    # a separate fact; it cannot autofill an annual-income field.
    rules = dict(FIELD_RULES)
    if 'income_amount' not in facts and 'monthly_income' in facts:
        rules['income'] = ('full_name', 'monthly_income')
    matches = [kind for kind, required in rules.items() if all(f in facts for f in required)]
    requested = specific_type(expected)
    requested_category = category(requested)
    title = hint['predicted']
    title_category = category(title)
    # Multiple matching categories are not an error. Prefer a compatible
    # requested category, then a recognized title, then stable rule order.
    if requested not in IDENTITY_TYPES and requested_category in matches:
        selected = requested_category
    elif title_category in matches:
        selected = title_category
    elif matches:
        selected = matches[0]
    else:
        selected = None
    specialist = title if title and title not in FIELD_RULES else None
    supported = list(matches)
    if specialist:
        supported.append(specialist)
    if specialist and (requested == 'auto' or requested == specialist or selected == 'identity' and specialist in IDENTITY_TYPES):
        predicted = specialist
    else:
        predicted = selected or specialist
    result = {'predicted': predicted, 'expected': (expected or '').casefold(),
              'matched_categories': matches, 'supported_types': supported,
              'matched_rules': {kind: list(rules[kind]) for kind in matches},
              'missing_rule_fields': {kind: [f for f in required if f not in facts] for kind, required in rules.items()},
              'evidence': list(dict.fromkeys(facts[f]['evidence'] for kind in matches for f in rules[kind])) or hint['evidence']}
    result['status'] = ('unknown' if not predicted else 'detected' if requested == 'auto' else 'match' if eligible_for_requirement(result, expected) else 'mismatch')
    return result
