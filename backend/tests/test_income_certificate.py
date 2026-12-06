import pytest
from app.ai.extraction_v2 import extract_structured_v2
from app.ai.income_certificate import merge_income_fields
from app.ai.deterministic_verification import compare_sources, normalize

@pytest.mark.parametrize('amount,date', [('₹90,000','08/04/2025'), ('Rs. 90,000/-','8 April 2025'), ('INR 90000.00','2025-04-08')])
def test_labelled_certificate(amount,date):
    text = f'INCOME CERTIFICATE\nAnnual Income: {amount}\nDate of Issue: {date}\nCertificate Number: 12345'
    result = extract_structured_v2(text,'income certificate',None)
    assert result['status'] == 'not_extracted'  # provider failure is not hidden
    assert result['fields']['income_amount'] == '90000'
    assert result['fields']['issue_date'] == '2025-04-08'
    for field in ('income_amount','issue_date'):
        assert result['field_details'][field]['evidence'] in text
        assert result['field_details'][field]['confidence'] is None
    docs = [{'documentId':'1','classification':{'status':'match'},'fields':result['fields'],'fieldDetails':result['field_details']}]
    findings,score,meta = compare_sources({'annualIncome':'90000','certificateIssueDate':'08-04-2025'},docs)
    assert not findings and score == 100 and meta['comparisons'] == 2

def test_unrelated_values_not_extracted():
    result = merge_income_fields({}, 'Monthly Income: 9000\nExpiry Date: 08/04/2025\nCertificate Number: 90000')
    assert all(v is None for v in result['fields'].values())

def test_conflicting_labels_not_extracted():
    result = merge_income_fields({}, 'Annual Income: 90000\nAnnual Income: 100000\nIssue Date: 31/02/2025')
    assert all(v is None for v in result['fields'].values())

def test_missing_ai_fields_filled():
    result = merge_income_fields({'fields':{},'field_details':{},'status':'validated'}, 'Annual Income: 2,50,000.00\nIssued on: 08-04-2025')
    assert result['fields'] == {'income_amount':'250000','issue_date':'2025-04-08'}
