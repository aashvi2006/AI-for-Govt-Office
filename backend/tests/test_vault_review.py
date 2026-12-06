from app.ai.classification import classify
from app.ai.vault_review import review_document
from app.ai.extraction_v2 import extract_structured_v2
from app.models.vault_scan import VaultScan
from app.models.wallet import WalletDocument
from app.models.models import User
from app.db.database import Base
from sqlalchemy import create_engine
from sqlalchemy.orm import Session


def test_independent_classification_and_ambiguity():
    assert classify('Income Certificate\nAnnual income: Rs. 90,000', 'auto')['predicted'] == 'income'
    assert classify('Birth Certificate', 'auto')['predicted'] == 'birth'
    assert classify('Income Certificate\nBank Statement', 'auto')['predicted'] is None
    assert classify('PAN Card', 'income')['status'] == 'mismatch'


def test_income_fallback_and_failure_are_separate():
    result = extract_structured_v2('Annual Income: Rs. 90,000/-\nIssue Date: 08/04/2025', 'income')
    assert result['fields']['income_amount'] == '90000'
    assert result['fields']['issue_date'] == '2025-04-08'
    findings = review_document(dict(result, classification={'predicted': 'income', 'status': 'detected'}, ocr_status='completed', extraction_status=result['status']))
    assert any(f['field'] == 'extraction' and f['status'] == 'processing_failed' for f in findings)
    assert any(f['field'] == 'income_amount' and f['status'] == 'passed' for f in findings)


def test_unbacked_and_invalid_fields_not_passed():
    findings = review_document({'classification': {'predicted': 'pan', 'status': 'detected'}, 'ocr_status': 'completed', 'extraction_status': 'validated', 'field_details': {'full_name': {'value': 'Unbacked', 'evidence_valid': False}, 'pan_number': {'value': '123', 'evidence_valid': True}}})
    assert any(f['field'] == 'full_name' and f['status'] == 'missing' for f in findings)
    assert any(f['field'] == 'pan_number' and f['status'] == 'review' for f in findings)


def test_vault_scan_table_persistence():
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine, tables=[User.__table__, WalletDocument.__table__, VaultScan.__table__])
    with Session(engine) as db:
        item = WalletDocument(citizen_id='test', source_document_id='', document_type='auto', file_name='test.pdf', file_path='test.pdf', mime_type='application/pdf', file_size_bytes=1, sha256='a'*64)
        db.add(item); db.flush()
        db.add(VaultScan(wallet_id=item.id, attempt='test', status='queued', report={}))
        db.commit()
        scan = db.get(VaultScan, item.id)
        scan.status = 'review_required'; scan.report = {'feedback': [{'status': 'review'}]}; db.commit()
        db.expire_all()
        assert db.get(VaultScan, item.id).report['feedback'][0]['status'] == 'review'
        assert db.get(VaultScan, item.id).status == 'review_required'
