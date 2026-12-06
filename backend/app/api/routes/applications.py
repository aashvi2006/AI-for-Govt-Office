from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.models import Application, Service, User, AuditLog, Document, Requirement
from app.models.verification import VerificationRun
from app.schemas.schemas import ApplicationIn
from app.ai.document_presentation import document_summary
from app.core.dependencies import current_user
router = APIRouter(prefix="/applications", tags=["Applications"])
def app_out(a, db):
    u = db.query(User).filter(User.id == a.citizen_id).first()
    s = db.query(Service).filter(Service.id == a.service_id).first()
    latest = db.query(VerificationRun).filter_by(application_id=a.id).order_by(VerificationRun.created_at.desc()).first()
    docs = db.query(Document).filter(Document.application_id == a.id).all()
    report = latest.report if latest else None
    reports = {d["documentId"]: d for d in (report or {}).get("documents", [])}
    # A changed upload invalidates the previous report rather than presenting stale findings.
    if report and set(reports) != {d.id for d in docs}:
        report = None
        reports = {}
    return {
        "aiReport": report,
        "id": a.id,
        "referenceNumber": a.reference_number,
        "citizenId": a.citizen_id,
        "citizenName": u.full_name if u else "",
        "citizenEmail": u.email if u else "",
        "serviceId": a.service_id,
        "serviceName": s.name if s else "",
        "department": s.department if s else "",
        "status": a.status,
        "submittedAt": a.submitted_at.isoformat(),
        "updatedAt": a.updated_at.isoformat(),
        "assignedOfficerId": a.assigned_officer_id,
        "formData": a.form_data,
        "documents": [{
            "id": d.id,
            "applicationId": d.application_id,
            "requirementId": d.requirement_id,
            "documentType": d.document_type,
            "title": d.title,
            "fileName": d.file_name,
            "fileSizeBytes": d.file_size_bytes,
            "mimeType": d.mime_type,
            "previewUrl": "",
            "uploadedAt": d.uploaded_at.isoformat(),
            **document_summary(d, reports.get(d.id), a.form_data),
            "officerComment": d.officer_comment
        } for d in docs],
        "officerRemarks": a.officer_remarks,
        "requestedDocuments": a.requested_documents,
        "timeline": _timeline_for_application(db, a)
    }
@router.get("/my")
def mine(db: Session=Depends(get_db), user=Depends(current_user)):
    return [app_out(a, db) for a in db.query(Application).filter(Application.citizen_id == user.id).order_by(Application.updated_at.desc()).all()]
@router.get("/{aid}")
def detail(aid: str, db: Session=Depends(get_db), user=Depends(current_user)):
    a = db.query(Application).filter(Application.id == aid).first()
    if not a:
        raise HTTPException(404, "Application not found")
    if user.role == "citizen" and a.citizen_id != user.id:
        raise HTTPException(403, "Not your application")
    if user.role == "officer" and a.assigned_officer_id != user.id:
        raise HTTPException(403, "Application is not assigned to you")
    if user.role not in ("citizen", "officer", "admin"):
        raise HTTPException(403, "Insufficient permissions")
    return app_out(a, db)
@router.post("")
def create(data: ApplicationIn, db: Session=Depends(get_db), user=Depends(current_user)):
    if user.role != "citizen":
        raise HTTPException(403, "Only citizens may create applications")
    s = db.query(Service).filter(Service.id == data.serviceId, Service.is_active == True).first()
    if not s:
        raise HTTPException(404, "Service not found")
    import uuid
    ref = f"JS-{__import__('datetime').datetime.now().year}-{uuid.uuid4().hex[:16].upper()}"
    a = Application(
        reference_number=ref,
        citizen_id=user.id,
        service_id=s.id,
        status="documents_pending",
        form_data=data.formData
    )
    db.add(a)
    db.flush()
    db.add(AuditLog(
        actor_id=user.id,
        action="APPLICATION_CREATED",
        target_type="application",
        target_id=a.id,
        details=ref
    ))
    db.commit()
    db.refresh(a)
    return app_out(a, db)


def _timeline_for_application(db, application):
    """Build a chronological, privacy-safe lifecycle timeline from persisted records."""
    events = []
    events.append({"id": f"created-{application.id}", "timestamp": application.submitted_at.isoformat(),
                   "stage": "Application Created", "actor": "Citizen",
                   "description": "Application was created.", "state": "completed"})
    docs = db.query(Document).filter(Document.application_id == application.id).all()
    for doc in docs:
        events.append({"id": f"document-{doc.id}", "timestamp": doc.uploaded_at.isoformat(),
                       "stage": "Document Uploaded", "actor": "Citizen",
                       "description": f"Uploaded {doc.title or doc.document_type}.", "state": "completed"})
    runs = db.query(VerificationRun).filter(VerificationRun.application_id == application.id).order_by(VerificationRun.created_at.asc()).all()
    for run in runs:
        outcome = (run.report or {}).get(
            "recommendedAction",
            run.overall_outcome or "review_required"
        )
        events.append({"id": f"verification-{run.id}", "timestamp": run.created_at.isoformat(),
                       "stage": "AI Verification Completed", "actor": "JanSahayak AI",
                       "description": f"Verification run completed. Outcome: {outcome}.",
                       "state": "warning" if outcome in (
                           "manual_review",
                           "request_documents",
                           "review_required",
                           "recommend_reject"
                       ) else "completed"})
        review = (run.report or {}).get("humanReview")
        if review and review.get("reviewedAt"):
            events.append({"id": f"review-{run.id}", "timestamp": review["reviewedAt"],
                           "stage": "Officer Findings Reviewed", "actor": review.get("reviewerName") or "Officer",
                           "description": review.get("reviewNote") or f"Reviewed {review.get('reviewedCount', 0)} finding(s).",
                           "state": "completed"})
    audit_rows = db.query(AuditLog).filter(
        AuditLog.target_type == "application",
        AuditLog.target_id == application.id
    ).all()
    for log in audit_rows:
        if log.action in {"APPLICATION_CREATED", "VERIFICATION_RUN"}:
            continue
        actor = db.query(User).filter(User.id == log.actor_id).first() if log.actor_id else None
        events.append({"id": f"audit-{log.id}", "timestamp": log.created_at.isoformat(),
                       "stage": log.action.replace("_", " ").title(),
                       "actor": actor.full_name if actor else ("System" if not log.actor_id else "User"),
                       "description": log.details or log.action,
                       "state": "danger" if log.severity == "error" else "warning" if log.severity == "warning" else "completed"})
    # Avoid duplicate created/uploaded/verification events from audit rows when their
    # richer model-backed event is already included; retain decision and other events.
    events.sort(key=lambda e: e["timestamp"])
    return events


@router.get("/{aid}/timeline")
def application_timeline(aid: str, db: Session = Depends(get_db), user=Depends(current_user)):
    a = db.query(Application).filter(Application.id == aid).first()
    if not a:
        raise HTTPException(404, "Application not found")
    if user.role == "citizen" and a.citizen_id != user.id:
        raise HTTPException(403, "Not your application")
    if user.role == "officer" and a.assigned_officer_id != user.id:
        raise HTTPException(403, "Application is not assigned to you")
    if user.role not in ("citizen", "officer", "admin"):
        raise HTTPException(403, "Insufficient permissions")
    return _timeline_for_application(db, a)
