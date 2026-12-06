from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.dependencies import current_user
from app.models.models import Service, Requirement, Application, Document, AuditLog
from app.ai.citizen_assistant import grounded_answer

router = APIRouter(prefix="/assistant", tags=["Citizen Assistant"])
class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=1500)
    application_id: str | None = None
    language: str = Field(default="en", pattern="^(en|hi)$")

@router.post("/chat")
def chat(data: ChatRequest, db: Session=Depends(get_db), user=Depends(current_user)):
    if user.role != "citizen":
        from fastapi import HTTPException
        raise HTTPException(403, "Citizen assistant is available to citizen accounts only")
    services = db.query(Service).filter(Service.is_active == True).all()
    records = []
    for s in services:
        records.append({
            "id": s.id,
            "code": s.code,
            "name": s.name,
            "department": s.department,
            "category": s.category,
            "short_description": s.short_description,
            "full_description": s.full_description,
            "processing_days": s.processing_days,
            "fee_inr": s.fee_inr,
            "eligibility_summary": s.eligibility_summary,
            "requirements": [{
                "title": r.title,
                "mandatory": r.mandatory,
                "description": r.description,
                "document_type": r.document_type
            } for r in db.query(Requirement).filter(Requirement.service_id == s.id).all()]
        })
    app_record = None
    if data.application_id:
        a = db.query(Application).filter(
            Application.id == data.application_id,
            Application.citizen_id == user.id
        ).first()
        if a:
            service = db.query(Service).filter(Service.id == a.service_id).first()
            docs = db.query(Document).filter(Document.application_id == a.id).all()
            app_record = {
                "id": a.id,
                "referenceNumber": a.reference_number,
                "status": a.status,
                "serviceName": service.name if service else "Service",
                "updatedAt": a.updated_at.isoformat() if a.updated_at else "",
                "requestedDocuments": a.requested_documents or [],
                "officerRemarks": a.officer_remarks,
                "documents": [{
                    "title": d.title,
                    "documentType": d.document_type,
                    "status": d.status
                } for d in docs]
            }
    result = grounded_answer(data.message, records, app_record, language=data.language)
    db.add(AuditLog(
        actor_id=user.id,
        action="CITIZEN_ASSISTANT_QUERY",
        target_type="assistant",
        target_id=user.id,
        details=f"Query length={len(data.message)}; sources={len(result['sources'])}"
    ))
    db.commit()
    return result
