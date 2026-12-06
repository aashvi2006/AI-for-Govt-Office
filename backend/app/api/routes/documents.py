from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Request
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.models import Application, Document, AuditLog, Requirement
from app.core.config import settings
from app.core.workflow import ensure_document_editable, ensure_mutable
from app.core.document_slots import attach_document
from app.core.dependencies import current_user, role_required
from app.schemas.schemas import InspectIn
from app.ai.document_validator import validate_document, DocumentValidationError, MAX_FILE_BYTES

router = APIRouter(prefix="/documents", tags=["Documents"])


def out(d):
    return {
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
        "status": d.status,
        "aiConfidence": None,
        "processingStatus": "pending",
        "aiNotes": "Verification pending",
        "extractedFields": [],
        "officerComment": d.officer_comment,
    }


def authorize_application_access(application, user, *, allow_upload=False):
    if user.role == "citizen":
        if application.citizen_id != user.id:
            raise HTTPException(403, "Not your application")
        return
    if user.role == "admin":
        return
    if user.role == "officer":
        # Officers may access only applications assigned to them, unless assignment
        # has not yet been made and the officer is reviewing the queue.
        if application.assigned_officer_id != user.id:
            raise HTTPException(403, "Application is not assigned to you")
        return
    raise HTTPException(403, "Insufficient permissions")


@router.post("/upload")
async def upload(
    request: Request,
    db: Session = Depends(get_db),
    user=Depends(current_user),
):
    # Parse multipart manually to make this endpoint tolerant of camelCase and
    # snake_case clients, and return actionable errors instead of FastAPI's
    # generic 422 for missing form fields.
    try:
        form = await request.form()
    except Exception as exc:
        raise HTTPException(400, "Upload must be a valid multipart/form-data request") from exc

    def form_value(*names):
        for name in names:
            value = form.get(name)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    applicationId = form_value("applicationId", "application_id")
    requirementId = form_value("requirementId", "requirement_id")
    documentType = form_value("documentType", "document_type")
    title = form_value("title")
    file = form.get("file")
    missing = [
        name for name,
        value in (
            ("applicationId", applicationId),
            ("requirementId", requirementId),
            ("documentType", documentType),
            ("title", title),
            ("file", file)
        ) if value is None
    ]
    if missing:
        raise HTTPException(400, "Missing upload fields: " + ", ".join(missing))
    if not isinstance(file, UploadFile):
        # Starlette's UploadFile instance is accepted; defensive check for malformed clients.
        if not hasattr(file, "read") or not hasattr(file, "filename"):
            raise HTTPException(400, "The 'file' field must contain an uploaded file")

    a = db.query(Application).filter(Application.id == applicationId).first()
    if not a:
        raise HTTPException(404, "Application not found")
    authorize_application_access(a, user, allow_upload=True)
    ensure_document_editable(a, user)

    requirement = db.query(Requirement).filter(
        Requirement.id == requirementId,
        Requirement.service_id == a.service_id,
    ).first()
    if not requirement:
        raise HTTPException(
            400,
            "Document requirement does not belong to this application's service"
        )
    if documentType.strip().lower() != requirement.document_type.strip().lower():
        raise HTTPException(400, "Document type does not match the selected requirement")

    # Read only one byte beyond the configured limit to avoid unbounded memory use.
    limit = min(MAX_FILE_BYTES, requirement.max_size_mb * 1024 * 1024)
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(413, "File exceeds the requirement size limit")
    suffix = Path(file.filename or "").suffix.lower().lstrip(".")
    formats = {str(x).lower().lstrip(".") for x in requirement.accepted_formats}
    if suffix == "jpeg" and "jpg" in formats:
        suffix = "jpg"
    if suffix not in formats:
        raise HTTPException(400, "File format is not accepted for this requirement")
    try:
        detected_mime, file_hash = validate_document(
            content,
            file.filename or "",
            file.content_type or ""
        )
    except DocumentValidationError as exc:
        raise HTTPException(400, str(exc)) from exc

    # Identical bytes can fulfil distinct requirements. Each slot is checked
    # independently by the classification pipeline; replacing a slot keeps one row.
    d = attach_document(db, a, requirement, user, content, file.filename or 'document',
                        detected_mime, settings.upload_dir, 'DOCUMENT_UPLOADED',
                        f'sha256={file_hash}')
    return out(d)


@router.get("/{did}/file")
def get_document_file(did: str, db: Session = Depends(get_db), user=Depends(current_user)):
    d = db.query(Document).filter(Document.id == did).first()
    if not d:
        raise HTTPException(404, "Document not found")
    a = db.query(Application).filter(Application.id == d.application_id).first()
    if not a:
        raise HTTPException(404, "Application not found")
    authorize_application_access(a, user)
    # Resolve both paths to prevent traversal and ensure files stay inside upload storage.
    root = Path(settings.upload_dir).resolve()
    stored = Path(d.file_path).resolve()
    try:
        stored.relative_to(root)
    except ValueError:
        raise HTTPException(404, "Document file not found")
    if not stored.is_file():
        raise HTTPException(404, "Document file not found")
    return FileResponse(
        str(stored), media_type=d.mime_type or "application/octet-stream",
        filename=d.file_name, headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store"
        }
    )


@router.delete("/{did}")
def delete(did: str, db: Session = Depends(get_db), user=Depends(current_user)):
    d = db.query(Document).filter(Document.id == did).first()
    if not d:
        raise HTTPException(404, "Document not found")
    a = db.query(Application).filter(Application.id == d.application_id).first()
    if not a:
        raise HTTPException(404, "Application not found")
    authorize_application_access(a, user)
    ensure_document_editable(a, user)
    stored = Path(d.file_path).resolve()
    db.delete(d)
    db.add(AuditLog(actor_id=user.id, action="DOCUMENT_DELETED",
                     target_type="document", target_id=d.id, details=d.file_name))
    db.commit()
    try:
        stored.relative_to(Path(settings.upload_dir).resolve())
        stored.unlink(missing_ok=True)
    except (OSError, ValueError):
        pass
    return {"ok": True}


@router.patch("/{did}/inspect")
def inspect(
    did: str,
    data: InspectIn,
    db: Session = Depends(get_db),
    off=Depends(role_required("officer", "admin")),
):
    d = db.query(Document).filter(Document.id == did).first()
    if not d:
        raise HTTPException(404, "Document not found")
    a = db.query(Application).filter(Application.id == d.application_id).first()
    if not a:
        raise HTTPException(404, "Application not found")
    authorize_application_access(a, off)
    ensure_mutable(a)
    if a.status != "under_officer_review":
        raise HTTPException(409, "Document inspection requires officer review")
    allowed_statuses = {"pending", "verified", "rejected", "review"}
    if data.status not in allowed_statuses:
        raise HTTPException(400, "Invalid document inspection status")
    d.status = data.status
    d.officer_comment = data.officerComment
    db.add(AuditLog(actor_id=off.id, action="DOCUMENT_INSPECTED",
                     target_type="document", target_id=d.id, details=data.status))
    db.commit()
    db.refresh(d)
    return out(d)

@router.get("/{did}/indicators")
def document_indicators(
    did: str,
    db: Session = Depends(get_db),
    user=Depends(role_required("officer", "admin"))
):
    """Phase 9: advisory document indicators for an authorized officer/admin."""
    d = db.query(Document).filter(Document.id == did).first()
    if not d:
        raise HTTPException(404, "Document not found")
    a = db.query(Application).filter(Application.id == d.application_id).first()
    if not a:
        raise HTTPException(404, "Application not found")
    authorize_application_access(a, user)
    root = Path(settings.upload_dir).resolve()
    stored = Path(d.file_path).resolve()
    try:
        stored.relative_to(root)
    except ValueError:
        raise HTTPException(404, "Document file not found")
    if not stored.is_file():
        raise HTTPException(404, "Document file not found")

    from app.ai.document_indicators import analyze_document_indicators
    from app.models.verification import VerificationRun
    latest = db.query(VerificationRun).filter(VerificationRun.application_id == a.id).order_by(VerificationRun.created_at.desc()).first()
    ocr_text = ""
    if latest and isinstance(latest.report, dict):
        for item in latest.report.get("documents", []):
            if item.get("documentId") == d.id:
                ocr_text = item.get("ocrText", "") or ""
                break
    result = analyze_document_indicators(str(stored), d.document_type, ocr_text)
    db.add(AuditLog(
        actor_id=user.id,
        action="DOCUMENT_INDICATORS_VIEWED",
        target_type="document",
        target_id=d.id,
        details="Phase 9 advisory indicator analysis"
    ))
    db.commit()
    return result
