from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.database import Base
from app.models.models import User, Service, Application, Requirement, Document, AuditLog
from app.core.document_slots import attach_document
from app.ai.deterministic_verification import compare_sources


def test_same_bytes_can_fill_multiple_slots_and_replace_one(tmp_path):
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        u = User(full_name='Synthetic Citizen', email='cit@example.test', password_hash='test')
        s = Service(code='TEST', name='Test service')
        db.add_all([u, s]); db.flush()
        a = Application(reference_number='TEST-001', citizen_id=u.id, service_id=s.id)
        r1 = Requirement(service_id=s.id, document_type='identity', title='Identity')
        r2 = Requirement(service_id=s.id, document_type='address', title='Address')
        db.add_all([a, r1, r2]); db.commit()
        original = tmp_path / 'vault.png'
        original.write_bytes(b'same content')
        def attach(req, data, action='WALLET_REUSED'):
            return attach_document(db, a, req, u, data, 'example.png', 'image/png',
                                   tmp_path, action, 'test consent')
        first = attach(r1, original.read_bytes())
        second = attach(r2, original.read_bytes())
        first_path, second_path = Path(first.file_path), Path(second.file_path)
        assert first_path != second_path and first.id != second.id
        assert first_path.read_bytes() == second_path.read_bytes() == original.read_bytes()
        assert first.status == second.status == 'pending'
        replacement = attach(r1, b'new content', 'DOCUMENT_UPLOADED')
        assert db.query(Document).filter_by(application_id=a.id).count() == 2
        assert db.query(Document).filter_by(requirement_id=r1.id).one().id == replacement.id
        assert not first_path.exists() and second_path.exists() and original.exists()
        assert db.query(AuditLog).filter_by(action='WALLET_REUSED', target_id=a.id).count() == 2


def report(docid, digest, name='Synthetic Citizen', status='match'):
    return {'documentId': docid, '_contentHash': digest, 'classification': {'status': status},
            'fields': {'full_name': name}, 'fieldDetails': {'full_name': {'evidence_valid': True}}}


def test_identical_copies_are_not_independent_evidence():
    docs = [report('id1', 'same'), report('id2', 'same')]
    findings, score, meta = compare_sources({}, docs)
    assert not findings and score is None and meta['comparisons'] == 0
    findings, score, meta = compare_sources({'name': 'Synthetic Citizen'}, docs)
    assert not findings and score == 100 and meta['comparisons'] == 1


def test_distinct_content_still_compared_and_mismatch_excluded():
    docs = [report('id1', 'same'), report('id2', 'same'), report('id3', 'other', 'Other Citizen'),
            report('id4', 'wrong', 'Wrong Citizen', 'mismatch')]
    findings, score, meta = compare_sources({}, docs)
    assert len(findings) == 1 and score == 0 and meta['comparisons'] == 1
