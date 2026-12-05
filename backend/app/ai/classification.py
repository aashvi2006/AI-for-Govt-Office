"""Conservative OCR-based classification. Unknown/ambiguous documents require review."""
import re
PATTERNS = {
    'aadhaar': r'\baadhaar\b|आधार|unique identification authority',
    'pan': r'permanent account number|\bpan card\b',
    'income': r'income certificate|आय प्रमाण',
    'residence': r'residence certificate|domicile certificate|निवास प्रमाण',
    'caste': r'caste certificate|जाति प्रमाण',
    'education': r'mark sheet|marksheet|degree certificate|school leaving certificate',
    'bank': r'bank statement|bank passbook',
}
def classify(text, expected):
    matches=[(k,m.group()) for k,p in PATTERNS.items() if (m:=re.search(p,text or '',re.I))]
    predicted=matches[0][0] if len(matches)==1 else None
    expected=(expected or '').casefold()
    expected_group=next((k for k in PATTERNS if k in expected),None)
    if expected_group is None and 'marksheet' in expected: expected_group='education'
    if expected_group is None and 'address' in expected: expected_group='residence'
    if expected_group is None and 'identity' in expected and predicted in ('aadhaar','pan'): expected_group=predicted
    return {'predicted':predicted,'expected':expected,'evidence':[m for _,m in matches], 'status':'unknown' if not predicted or not expected_group else 'match' if predicted==expected_group else 'mismatch'}
