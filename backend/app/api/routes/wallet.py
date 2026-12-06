"""Citizen-controlled reuse of officer-reviewed document copies, not official identity credentials."""
from pathlib import Path
from hashlib import sha256
from uuid import uuid4
from fastapi import APIRouter, Depends, HTTPException, File, Form, UploadFile
from fastapi.responses import FileResponse
from datetime import datetime, timezone, timedelta
from sqlalchemy.exc import IntegrityError
from app.models.vault_scan import VaultScan
from app.models.models import now
from app.ai.classification import classify
from app.ai.document_validator import MAX_FILE_BYTES
from pydantic import BaseModel
from typing import Literal
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.core.dependencies import role_required
from app.core.workflow import ensure_document_editable
from app.core.config import settings
from app.models.models import Application, Document, Requirement, AuditLog
from app.models.wallet import WalletDocument
from app.ai.document_validator import validate_document, DocumentValidationError
from app.api.routes.documents import out
router = APIRouter(prefix='/wallet', tags=['Citizen document wallet'])
citizen = role_required('citizen')

class SaveRequest(BaseModel):
    consent: Literal[True]

class ReuseRequest(BaseModel):
    applicationId: str
    requirementId: str
    consent: Literal[True]

def compatible_type(item_type, requirement_type):
    if item_type in ('auto', 'unknown', ''):
        return False
    if item_type == requirement_type:
        return True
    aliases = {'marksheet': 'education', 'address': 'residence', 'identity_proof': 'identity', 'income_proof': 'income'}
    source = aliases.get(item_type, item_type)
    target = aliases.get(requirement_type, requirement_type)
    return source == target and source != 'auto' or target == 'identity' and source in ('aadhaar', 'pan', 'passport', 'voter', 'driving_licence')


def public(item, db):
    scan = db.get(VaultScan, item.id)
    reviewed = bool(item.source_document_id)
    report = scan.report if scan else {}
    predicted = (report.get('classification') or {}).get('predicted')
    status = scan.status if scan else ('officer_reviewed' if reviewed else 'not_scanned')
    if scan and status in ('queued', 'running'):
        stamp = scan.updated_at.replace(tzinfo=timezone.utc) if scan.updated_at.tzinfo is None else scan.updated_at
        if now() - stamp > timedelta(minutes=25):
            status = 'failed'
    effective_type = item.document_type if reviewed else predicted or 'unknown'
    requirements = db.query(Requirement.document_type).distinct().all()
    return {
        'id': item.id, 'documentType': effective_type, 'fileName': item.file_name,
        'reviewedAt': item.reviewed_at.isoformat() if reviewed else None,
        'sourceDocumentId': item.source_document_id or None, 'active': item.active,
        'officerReviewed': reviewed, 'scanStatus': status, 'report': report,
        'compatibleTypes': [r[0] for r in requirements if compatible_type(effective_type, r[0])]
            if reviewed or status in ('completed', 'review_required') else []
    }


def queue_scan(db, item):
    scan = db.get(VaultScan, item.id)
    if scan is None:
        scan = VaultScan(wallet_id=item.id)
    attempt = uuid4().hex
    scan.attempt = attempt
    scan.status = 'queued'
    scan.updated_at = now()
    scan.report = {}
    db.add(scan)
    db.commit()
    try:
        from app.workers.tasks import run_vault_scan
        run_vault_scan.apply_async(args=[item.id, attempt], task_id=attempt, retry=False)
    except Exception:
        db.query(VaultScan).filter_by(wallet_id=item.id, attempt=attempt, status='queued').update({'status': 'failed', 'updated_at': now()})
        db.commit()
    db.refresh(item)
    return public(item, db)

def read_safe(path):
    root = Path(settings.upload_dir).resolve()
    p = Path(path).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        raise HTTPException(409, 'Stored document unavailable')
    return p.read_bytes()

def store(content, filename):
    root = Path(settings.upload_dir)
    root.mkdir(parents=True, exist_ok=True)
    path = root/(uuid4().hex+Path(filename).suffix.lower())
    with path.open('xb') as f:
        f.write(content)
    return path

def own(db, user, wid):
    item = db.query(WalletDocument).filter_by(id=wid, citizen_id=user.id, active=True).first()
    if not item:
        raise HTTPException(404, 'Wallet item not found')
    return item

@router.get('')
def list_wallet(db: Session=Depends(get_db), user=Depends(citizen)):
    return [public(x, db) for x in db.query(WalletDocument).filter_by(citizen_id=user.id, active=True).all()]

@router.post('/upload')
async def upload_to_vault(file: UploadFile = File(...), consent: bool = Form(False), db: Session=Depends(get_db), user=Depends(citizen)):
    if not consent:
        raise HTTPException(400, 'Consent to AI processing is required')
    content = await file.read(MAX_FILE_BYTES + 1)
    filename = Path((file.filename or '').replace('\\', '/')).name
    try:
        mime, digest = validate_document(content, filename, file.content_type or '')
    except DocumentValidationError as exc:
        raise HTTPException(400, str(exc)) from exc
    existing = db.query(WalletDocument).filter_by(citizen_id=user.id, sha256=digest, active=True).first()
    if existing:
        raise HTTPException(409, 'Identical document already in your vault')
    item = db.query(WalletDocument).filter_by(citizen_id=user.id, sha256=digest, document_type='auto').first()
    path = store(content, filename)
    try:
        item = item or WalletDocument(citizen_id=user.id, sha256=digest, document_type='auto')
        item.source_document_id = ''
        item.file_name = filename
        item.file_path = str(path)
        item.mime_type = mime
        item.file_size_bytes = len(content)
        item.active = True
        db.add(item)
        db.flush()
        db.add(AuditLog(actor_id=user.id, action='VAULT_UPLOADED', target_type='wallet', target_id=item.id, details='Citizen consent to AI processing'))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        path.unlink(missing_ok=True)
        raise HTTPException(409, 'Identical document already in your vault') from exc
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    return queue_scan(db, item)

@router.post('/{wid}/scan')
def retry_scan(wid: str, data: SaveRequest, db: Session=Depends(get_db), user=Depends(citizen)):
    item = own(db, user, wid)
    if public(item, db)['scanStatus'] in ('queued', 'running'):
        raise HTTPException(409, 'Document scan already in progress')
    db.add(AuditLog(actor_id=user.id, action='VAULT_SCAN_REQUESTED', target_type='wallet', target_id=item.id, details='Citizen consent to AI processing'))
    return queue_scan(db, item)

@router.get('/{wid}/file')
def preview_vault(wid: str, db: Session=Depends(get_db), user=Depends(citizen)):
    item = own(db, user, wid)
    path = Path(item.file_path).resolve()
    if not path.is_relative_to(Path(settings.upload_dir).resolve()) or not path.is_file():
        raise HTTPException(404, 'Stored document unavailable')
    return FileResponse(str(path), media_type=item.mime_type, filename=item.file_name, headers={'Cache-Control': 'private, no-store', 'X-Content-Type-Options': 'nosniff'})

@router.post('/save/{did}')
def save(did: str, data: SaveRequest, db: Session=Depends(get_db), user=Depends(citizen)):
    d = db.get(Document, did)
    a = db.get(Application, d.application_id) if d else None
    if not a or a.citizen_id != user.id:
        raise HTTPException(404, 'Document not found')
    if a.status != 'approved' or d.status != 'verified':
        raise HTTPException(
            409,
            'Only individually officer-verified documents from approved applications may be saved'
        )
    content = read_safe(d.file_path)
    digest = sha256(content).hexdigest()
    old = db.query(WalletDocument).filter_by(
        citizen_id=user.id,
        sha256=digest,
        document_type=d.document_type
    ).first()
    if old and old.active:
        return public(old, db)
    direct = db.query(WalletDocument).filter_by(citizen_id=user.id, sha256=digest, document_type='auto', active=True).first()
    if direct and old is None:
        direct.source_document_id = d.id
        direct.document_type = d.document_type
        direct.reviewed_at = now()
        db.add(AuditLog(actor_id=user.id, action='WALLET_SAVED', target_type='wallet', target_id=direct.id, details='Citizen consent; officer-reviewed provenance added'))
        db.commit()
        return public(direct, db)
    path = store(content, d.file_name)
    try:
        item = old or WalletDocument(
            citizen_id=user.id,
            sha256=digest,
            document_type=d.document_type
        )
        item.source_document_id = d.id
        item.reviewed_at = now()
        item.file_path = str(path)
        item.file_name = d.file_name
        item.mime_type = d.mime_type
        item.file_size_bytes = len(content)
        item.active = True
        db.add(item)
        db.flush()
        db.add(AuditLog(
            actor_id=user.id,
            action='WALLET_SAVED',
            target_type='wallet',
            target_id=item.id,
            details='Explicit citizen consent'
        ))
        db.commit()
        db.refresh(item)
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    return public(item, db)

@router.post('/{wid}/reuse')
def reuse(wid: str, data: ReuseRequest, db: Session=Depends(get_db), user=Depends(citizen)):
    item = own(db, user, wid)
    a = db.get(Application, data.applicationId)
    if not a or a.citizen_id != user.id:
        raise HTTPException(404, 'Application not found')
    ensure_document_editable(a, user)
    req = db.get(Requirement, data.requirementId)
    if not req or req.service_id != a.service_id or req.document_type not in public(item, db)['compatibleTypes']:
        raise HTTPException(400, 'Wallet document does not match this requirement')
    if db.query(Document).filter_by(application_id=a.id, requirement_id=req.id).first():
        raise HTTPException(409, 'Remove existing document before reuse')
    content = read_safe(item.file_path)
    if sha256(content).hexdigest() != item.sha256:
        raise HTTPException(409, 'Document integrity check failed')
    if len(content) > req.max_size_mb*1024*1024:
        raise HTTPException(400, 'Document exceeds requirement size limit')
    suffix = Path(item.file_name).suffix.lower().lstrip('.')
    if suffix == 'jpeg' and 'jpg' in {str(x).lower().lstrip('.') for x in req.accepted_formats}:
        suffix = 'jpg'
    if suffix not in {str(x).lower().lstrip('.') for x in req.accepted_formats}:
        raise HTTPException(400, 'Unsupported requirement format')
    try:
        validate_document(content, item.file_name, item.mime_type)
    except DocumentValidationError as exc:
        raise HTTPException(400, str(exc)) from exc
    for existing in db.query(Document).filter_by(application_id=a.id).all():
        if sha256(read_safe(existing.file_path)).hexdigest() == item.sha256:
            raise HTTPException(409, 'Identical document already uploaded')
    path = store(content, item.file_name)
    try:
        d = Document(
            application_id=a.id,
            requirement_id=req.id,
            document_type=req.document_type,
            title=req.title,
            file_name=item.file_name,
            file_path=str(path),
            file_size_bytes=len(content),
            mime_type=item.mime_type,
            status='pending'
        )
        db.add(d)
        db.flush()
        db.add(AuditLog(
            actor_id=user.id,
            action='WALLET_REUSED',
            target_type='application',
            target_id=a.id,
            details=f'Consent to reuse wallet item {item.id}; new officer review required'
        ))
        db.commit()
        db.refresh(d)
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    return out(d)

@router.delete('/{wid}')
def revoke(wid: str, db: Session=Depends(get_db), user=Depends(citizen)):
    item = own(db, user, wid)
    item.active = False
    scan = db.get(VaultScan, item.id)
    if scan:
        db.delete(scan)
    db.add(AuditLog(
        actor_id=user.id,
        action='WALLET_REVOKED',
        target_type='wallet',
        target_id=item.id,
        details='Future reuse revoked; prior application records retained'
    ))
    db.commit()
    path = Path(item.file_path).resolve()
    if path.is_relative_to(Path(settings.upload_dir).resolve()):
        path.unlink(missing_ok=True)
    return {'ok': True}
