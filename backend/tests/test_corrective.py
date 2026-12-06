from app.ai.extraction_v2 import validate_evidence
from app.ai.deterministic_verification import compare_sources, normalize, canonical
from app.ai.classification import classify
from app.ai.rules_engine import evaluate_rules
from types import SimpleNamespace

def test_irrelevant_evidence_rejected():
    assert validate_evidence(
        '150000',
        'Name: Example Person',
        'Name: Example Person\nIncome: 250000'
    ) is None

def test_ungrounded_fields_not_compared():
    docs = [{
        'documentId': '1',
        'fields': {'full_name': 'Wrong'},
        'fieldDetails': {'full_name': {'evidence_valid': False, 'confidence': 1}}
    }]
    findings, score, meta = compare_sources({'applicantName': 'Example'}, docs)
    assert not findings and score is None and meta['comparisons'] == 0

def test_normalize_dates_currency_unicode():
    assert canonical('annualIncome') == 'income_amount'
    assert normalize('₹2,50,000.00', 'income_amount') == '250000'
    assert normalize('31/12/2001', 'date_of_birth') == '2001-12-31'
    assert normalize('रवि कुमार', 'full_name') == 'रवि कुमार'

def test_missing_not_equal_cannot_pass():
    r = SimpleNamespace(
        is_active=True,
        field='income',
        value='0',
        operator='!=',
        severity='blocking',
        rule_name='Income',
        failure_message='Missing'
    )
    assert evaluate_rules({}, [r])[0]['checkStatus'] == 'missing'

def test_classification_independent():
    assert classify('INCOME CERTIFICATE', 'PAN')['status'] == 'mismatch'
    assert classify('Unknown document', 'PAN')['status'] == 'unknown'
    assert classify('INCOME CERTIFICATE', 'Income certificate')['status'] == 'match'
