from fastapi import HTTPException

FINAL_STATUSES = {"approved", "rejected"}

def ensure_mutable(application):
    if application.status in FINAL_STATUSES:
        raise HTTPException(409, "Application is finalized")

def ensure_assigned(application, user):
    if user.role == "officer" and application.assigned_officer_id != user.id:
        raise HTTPException(403, "Application is not assigned to you")

def ensure_document_editable(application, user):
    ensure_mutable(application)
    if user.role != "citizen" or application.citizen_id != user.id:
        raise HTTPException(403, "Only the applicant may change documents")
    if application.status not in {"draft", "documents_pending", "action_required"}:
        raise HTTPException(409, "Documents cannot be changed during review")

def assign_available_officer(db, application):
    from app.models.models import User, Application
    from sqlalchemy import func
    if application.assigned_officer_id:
        return
    loads = db.query(
        Application.assigned_officer_id,
        func.count(Application.id).label("load")
    ).filter(~Application.status.in_(FINAL_STATUSES)).group_by(Application.assigned_officer_id).subquery()
    officer = db.query(User).outerjoin(
        loads,
        loads.c.assigned_officer_id == User.id
    ).filter(
        User.role == "officer",
        User.status == "active"
    ).order_by(func.coalesce(loads.c.load, 0), User.id).first()
    if officer:
        application.assigned_officer_id = officer.id
