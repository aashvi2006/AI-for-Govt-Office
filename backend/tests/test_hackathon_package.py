from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.db.database import Base
from app.models.models import User
from app.models.wallet import WalletDocument
from app.ai.classification import classify
from app.ai.extraction_schemas import expected_fields
from app.ai.deterministic_verification import compare_sources

def test_wallet_persistence_and_revocation():
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        u = User(full_name='Fictional', email='demo@example.test', password_hash='not-a-real-hash')
        db.add(u)
        db.flush()
        w = WalletDocument(
            citizen_id=u.id,
            source_document_id='source',
            document_type='identity',
            file_name='demo.png',
            file_path='uploads/demo.png',
            mime_type='image/png',
            file_size_bytes=10,
            sha256='a'*64
        )
        db.add(w)
        db.commit()
        assert db.query(WalletDocument).filter_by(citizen_id=u.id, active=True).count() == 1
        w.active = False
        db.commit()
        assert db.query(WalletDocument).filter_by(citizen_id=u.id, active=True).count() == 0
        assert db.query(WalletDocument).filter_by(citizen_id='other').count() == 0

def test_catalogue_aliases():
    assert classify('Academic Marksheet', 'marksheet')['status'] == 'match'
    assert classify('Residence Certificate', 'address')['status'] == 'match'
    assert 'institution' in expected_fields('marksheet')

def test_mismatched_document_not_used_for_consistency():
    _, score, meta = compare_sources(
        {'applicantName': 'Example'},
        [{
            'documentId': 'd',
            'classification': {'status': 'mismatch'},
            'fields': {'full_name': 'Example'},
            'fieldDetails': {'full_name': {'evidence_valid': True}}
        }]
    )
    assert score is None and meta['comparisons'] == 0
