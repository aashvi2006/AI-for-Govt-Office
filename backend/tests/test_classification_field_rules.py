"""Rule classification and alias regression tests using fictional OCR only."""
import json
import sys
from types import SimpleNamespace, ModuleType
import pytest
from app.ai.classification import classify_extracted, eligible_for_requirement
from app.ai.extraction_v2 import extract_structured_v2
from app.ai.deterministic_verification import canonical
from app.ai.vault_review import review_document


def scan(text, expected='auto'):
    extraction = extract_structured_v2(text, expected, None)
    return extraction, classify_extracted(text, expected, extraction['field_details'])


@pytest.mark.parametrize('text,expected,kind,field,value', [
    ('Name: Test Citizen\nDOB: 12/01/2000\nGender: Male','identity','identity','date_of_birth','2000-01-12'),
    ('Name: Test Citizen\nD.O.B.: 12-01-2000\nSex: F','identity','identity','gender','female'),
    ('Name: Test Citizen DOB: 12/01/2000 Sex: F','identity','identity','date_of_birth','2000-01-12'),
    ('Name: Test Citizen\nDOB:\n12/01/2000\nFemale','identity','identity','date_of_birth','2000-01-12'),
    ('Applicant Name: Test Citizen\nAnnual Income: ₹2,50,000','income','income','income_amount','250000'),
    ('Citizen Name: Test Citizen\nIncome: Rs. 90000/-','income','income','income_amount','90000'),
    ('Name: Test Citizen\nMonthly Income: 9000','income','income','monthly_income','9000'),
    ('Student Name: Test Citizen\nSchool Name: Example Public School','marksheet','education','institution','Example Public School'),
    ('Candidate Name: Test Citizen\nCollege Name: Example College','marksheet','education','institution','Example College'),
    ('Student Name: Test Citizen\nExample Public School','marksheet','education','institution','Example Public School'),
    ('Student Name: Test Citizen\nUniversity of Delhi','academic_marksheet','education','institution','University of Delhi'),
    ('Holder Name: Test Citizen\nPermanent Address: New Delhi 110001','address','residence','address','New Delhi 110001'),
])
def test_all_four_rules_and_label_formats(text, expected, kind, field, value):
    extracted, result = scan(text, expected)
    assert extracted['fields'][field] == value
    assert extracted['field_details'][field]['evidence'] in text
    assert result['status'] == 'match' and kind in result['matched_categories']
    assert result['predicted'] == kind
    assert eligible_for_requirement(result, expected)
    assert extracted['status'] == 'not_extracted'  # no fake AI success


def test_multiple_categories_are_reusable():
    text = 'Name: Test Citizen\nDOB: 12/01/2000\nGender: Male\nAddress: New Delhi'
    _, result = scan(text)
    assert result['status'] == 'detected'
    assert result['matched_categories'] == ['identity', 'residence']
    assert eligible_for_requirement(result, 'identity')
    assert eligible_for_requirement(result, 'address')
    assert not eligible_for_requirement(result, 'income')
    _, address = scan(text, 'address')
    assert address['status'] == 'match' and address['predicted'] == 'residence'


@pytest.mark.parametrize('text,kind', [
    ('Identity Card\nName: Test Citizen\nDOB: 12/01/2000','identity'),
    ('Name: Test Citizen\nDOB: 31/02/2000\nGender: Male','identity'),
    ('Name: Test Citizen\nDOB: 12/01/2000\nDOB: 13/01/2000\nGender: Male','identity'),
    ('Name of Father: Test Parent\nDOB: 12/01/2000\nGender: Male','identity'),
    ('Name: Test Citizen\nAnnual Income: 90000\nIncome: 100000','income'),
    ('Student Name: Test Citizen\nSchool Leaving Certificate','education'),
    ('Academic Marksheet\nSchool Name: Example School','education'),
    ('Name: Test Citizen\nAddress: N/A','residence'),
])
def test_missing_invalid_or_conflicting_fields_do_not_pass(text, kind):
    _, result = scan(text, kind)
    assert result['status'] != 'match'
    assert not eligible_for_requirement(result, kind)


def test_specialist_title_not_enough_for_generic_identity():
    _, result = scan('PAN Card\nName: Test Citizen\nDOB: 12/01/2000', 'identity')
    assert result['predicted'] == 'pan'
    assert result['status'] == 'mismatch'
    assert eligible_for_requirement(result, 'pan')
    assert not eligible_for_requirement(result, 'identity')
    _, other = scan('Aadhaar\nName: Test Citizen\nDOB: 12/01/2000\nGender: Male', 'pan')
    assert other['status'] == 'mismatch'


def test_aliases_for_application_comparison():
    assert canonical('DOB') == canonical('D.O.B.') == canonical('birthDate') == 'date_of_birth'
    assert canonical('collegeName') == canonical('school_name') == canonical('universityName') == 'institution'
    assert canonical('studentName') == canonical('applicantName') == 'full_name'


def test_provider_aliases_and_normalized_evidence(monkeypatch):
    text = 'Candidate Name: Test Citizen\nDOB: 12/01/2000\nGender: Female\nCollege Name: Example College'
    payload = {'fields': {k: {'value': v, 'evidence': e, 'confidence': .9} for k,v,e in [
        ('studentName', 'Test Citizen', 'Candidate Name: Test Citizen'),
        ('DOB', '2000-01-12', 'DOB: 12/01/2000'),
        ('sex', 'F', 'Gender: Female'),
        ('collegeName', 'Example College', 'College Name: Example College'),
    ]}}
    def generate(**kwargs):
        assert 'date_of_birth' in kwargs['contents'] and 'institution' in kwargs['contents']
        return SimpleNamespace(text=json.dumps(payload), usage_metadata=None)
    fake_google = ModuleType('google')
    fake_google.genai = SimpleNamespace(Client=lambda **kwargs: SimpleNamespace(models=SimpleNamespace(generate_content=generate)))
    monkeypatch.setitem(sys.modules, 'google', fake_google)
    result = extract_structured_v2(text, 'auto', 'fake-key')
    assert result['status'] == 'validated'
    assert result['fields']['date_of_birth'] == '2000-01-12'
    assert result['fields']['gender'] == 'female'
    assert result['fields']['institution'] == 'Example College'
    assert classify_extracted(text, 'auto', result['field_details'])['matched_categories'] == ['identity', 'education']


def test_informational_quality_flags_not_a_failed_classification():
    text = 'Name: Test Citizen\nDOB: 12/01/2000\nGender: Male'
    result, classification = scan(text)
    feedback = review_document(dict(result, classification=classification, ocr_status='completed', extraction_status='validated', ocr_flags=['TOO_BRIGHT', 'LOW_RESOLUTION']))
    assert any(f['field']=='document_type' and f['status']=='passed' for f in feedback)
    assert not any(f['status'] in ('review','missing','processing_failed') for f in feedback)


def test_pipeline_uses_rules_after_extraction(monkeypatch, tmp_path):
    import app.ai.pipeline as pipeline
    text = 'Name: Test Citizen\nDOB: 12/01/2000\nGender: Male'
    f = tmp_path/'fixture.pdf'; f.write_bytes(b'classification field rules integration')
    monkeypatch.setattr(pipeline, 'process_document', lambda *args: {'status':'completed','text':text,'pages':[{'page':1,'text':text}],'flags':[]})
    def extraction(text, *args):
        result = extract_structured_v2(text, 'auto')
        result['status'] = 'validated'
        return result
    monkeypatch.setattr(pipeline, 'extract_structured_v2', extraction)
    result = pipeline.run_document_pipeline(SimpleNamespace(file_path=str(f), mime_type='application/pdf', document_type='identity'), 'fake-key')
    assert result['classification']['status'] == 'match'
    assert result['field_details']['date_of_birth']['pages'] == [1]


def test_monthly_income_never_used_as_annual_income():
    from app.ai.deterministic_verification import compare_sources
    result, classification = scan('Name: Test Citizen\nMonthly Income: 9000', 'income')
    assert result['fields'].get('income_amount') is None
    assert classification['matched_rules']['income'] == ['full_name', 'monthly_income']
    docs = [{'documentId': 'test', 'classification': classification, 'fields': result['fields'], 'fieldDetails': result['field_details']}]
    assert compare_sources({'annualIncome': '9000'}, docs)[2]['comparisons'] == 0
