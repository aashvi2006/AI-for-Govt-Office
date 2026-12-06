from types import SimpleNamespace as NS
import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from app.core.workflow import ensure_assigned, ensure_mutable, ensure_document_editable, assign_available_officer
from app.db.database import Base
from app.models.models import Application, User, Service

@pytest.mark.parametrize('status', ['approved', 'rejected'])
def test_finalized_application_cannot_change(status):
    with pytest.raises(HTTPException) as exc:
        ensure_mutable(NS(status=status))
    assert exc.value.status_code == 409

def test_officer_cannot_act_on_other_assignment():
    with pytest.raises(HTTPException) as exc:
        ensure_assigned(NS(assigned_officer_id='other'), NS(role='officer', id='officer'))
    assert exc.value.status_code == 403

def test_applicant_cannot_edit_during_review():
    with pytest.raises(HTTPException) as exc:
        ensure_document_editable(
            NS(status='under_officer_review', citizen_id='c'),
            NS(role='citizen', id='c')
        )
    assert exc.value.status_code == 409

def test_only_applicant_can_edit_documents():
    app = NS(status='action_required', citizen_id='c')
    ensure_document_editable(app, NS(role='citizen', id='c'))
    with pytest.raises(HTTPException) as exc:
        ensure_document_editable(app, NS(role='officer', id='c'))
    assert exc.value.status_code == 403

def test_assign_active_officer_and_preserve_assignment():
    engine = create_engine('sqlite:///:memory:')
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all([
            User(
                id='inactive',
                email='inactive@example.com',
                full_name='I',
                password_hash='unused',
                role='officer',
                status='inactive'
            ),
            User(
                id='active',
                email='active@example.com',
                full_name='A',
                password_hash='unused',
                role='officer',
                status='active'
            )
        ])
        db.commit()
        app = NS(assigned_officer_id=None)
        assign_available_officer(db, app)
        assert app.assigned_officer_id == 'active'
        app.assigned_officer_id = 'existing'
        assign_available_officer(db, app)
        assert app.assigned_officer_id == 'existing'
