from types import SimpleNamespace
from app.ai.document_presentation import document_summary
from app.ai.classification import classify


def test_unscanned_has_no_fake_confidence():
    result = document_summary(SimpleNamespace(status='pending'))
    assert result['processingStatus'] == 'pending'
    assert result['aiConfidence'] is None
    assert result['extractedFields'] == []


def test_failed_scan_preserves_human_status():
    result = document_summary(
        SimpleNamespace(status='verified'),
        {
            'ocrStatus': 'completed',
            'extractionStatus': 'failed',
            'notes': 'Configured AI model is unavailable.'
        }
    )
    assert result['status'] == 'verified'
    assert result['processingStatus'] == 'processing_failed'
    assert result['aiConfidence'] is None


def test_only_grounded_values_and_unknown_comparison():
    report = {
        'ocrStatus': 'completed',
        'extractionStatus': 'validated',
        'classification': {'status': 'match'},
        'fieldDetails': {
            'full_name': {'value': 'Sample Citizen', 'evidence_valid': True},
            'address': {'value': 'Unproven', 'evidence_valid': False},
            'income_amount': {'value': '90000', 'evidence_valid': True}
        }
    }
    result = document_summary(
        SimpleNamespace(status='pending'),
        report,
        {'applicantName': 'Sample Citizen'}
    )
    assert result['processingStatus'] == 'scan_completed'
    assert [f['field'] for f in result['extractedFields']] == ['full_name', 'income_amount']
    assert result['extractedFields'][0]['matches'] is True
    assert result['extractedFields'][1]['matches'] is None
    assert document_summary(
        SimpleNamespace(status='pending'),
        report,
        {'applicantName': 'Other'}
    )['processingStatus'] == 'review'


def test_common_document_types():
    assert classify('Student ID Card', 'identity')['status'] == 'match'
    assert classify('Statement of Marks', 'marksheet')['status'] == 'match'
    assert classify('Certificate of Income', 'income')['status'] == 'match'
    assert classify('Statement of Marks', 'income')['status'] == 'mismatch'
    assert classify('Unidentified text', 'identity')['status'] == 'unknown'
