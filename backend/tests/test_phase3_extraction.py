from app.ai.extraction_schemas import expected_fields
from app.ai.extraction_v2 import normalize_value, validate_evidence, extract_structured_v2

def test_expected_fields_for_pan():
    assert 'pan_number' in expected_fields('PAN Card')

def test_normalization():
    assert normalize_value('  A   B  ') == 'A B'
    assert normalize_value(None) is None

def test_evidence_requires_literal_source():
    source = 'Name: Ravi Kumar'
    assert validate_evidence('Ravi Kumar', 'Name: Ravi Kumar', source) == 'Name: Ravi Kumar'
    assert validate_evidence('Ravi Kumar', 'Ravi is named here', source) is None

def test_missing_api_key_is_safe():
    result = extract_structured_v2('some source text', 'identity', None)
    assert result['status'] == 'not_extracted'
    assert result['fields'] == {}
