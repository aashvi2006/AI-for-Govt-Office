from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.models.models import Application, Document, Requirement, Rule, User, Service
from app.models.verification import VerificationRun, VerificationCheck, ExtractedField, VerificationJob
from app.models.models import AuditLog
from app.core.dependencies import current_user
from app.core.config import settings
from app.ai.pipeline import run_document_pipeline, run_rules
from app.ai.deterministic_verification import compare_sources, canonical, normalize
from app.ai.extraction_schemas import expected_fields
import uuid
from pydantic import BaseModel, Field
from app.core.workflow import ensure_mutable, assign_available_officer
router = APIRouter(tags=['Verification'])

class Confirmation(BaseModel):
    runId: str
    corrections: dict[str, str | int | float] = Field(default_factory=dict)



def verify(aid: str, db: Session, user, job=None):
    a = db.query(Application).filter(Application.id == aid).first()
    if not a:
        raise HTTPException(404, 'Application not found')
    if user.role == 'citizen' and a.citizen_id != user.id:
        raise HTTPException(403, 'Forbidden')
    if user.role == 'officer' and a.assigned_officer_id != user.id:
        raise HTTPException(403, 'Application is not assigned to you')
    if user.role not in ('citizen', 'officer', 'admin'):
        raise HTTPException(403, 'Forbidden')
    ensure_mutable(a)
    if user.role == "citizen" and a.status == "under_officer_review":
        raise HTTPException(409, "Application is already under officer review")
    docs = db.query(Document).filter(Document.application_id == aid).all()
    reqs = db.query(Requirement).filter(Requirement.service_id == a.service_id).all()
    rules = db.query(Rule).filter(Rule.service_id == a.service_id, Rule.is_active == True).all()
    findings = []
    missing = []
    completeness = 0
    for r in reqs:
        uploaded = any(d.requirement_id == r.id for d in docs)
        if r.mandatory and not uploaded:
            missing.append(r.title)
        if not r.mandatory and not uploaded:
            continue
        findings.append({
            'type': 'document_received' if uploaded else 'missing_document',
            'severity': 'info' if uploaded else 'high',
            'title': r.title,
            'description': 'Document uploaded' if uploaded else 'Required document missing',
            'status': 'PASS' if uploaded else 'WARNING',
            'fieldAffected': r.document_type
        })
    total_req = sum(1 for r in reqs if r.mandatory)
    completeness = 100 if total_req == 0 else round(100*(total_req-len(missing))/total_req)
    # A rerun refreshes extracted-field rows for this application's documents
    # while preserving prior verification runs/reports as history.
    document_ids = [d.id for d in docs]
    # Delay writes until after OCR and provider requests.
    extracted_records = []
    doc_reports = []
    for d in docs:
        try:
            result = run_document_pipeline(d, settings.gemini_api_key, settings.gemini_model)
        except Exception as e:
            result = {
                'ocr_text': '',
                'ocr_engine': 'error',
                'fields': {},
                'notes': 'Document processing could not complete. Retry or request officer review.'
            }
        fields = result.get('fields', {})
        if result.get('ocr_status') != 'completed' or result.get('extraction_status') != 'validated':
            findings.append({
                'type': 'processing_quality',
                'title': 'Document processing incomplete',
                'description': ('OCR could not read the document completely. Check scan quality or request officer review.' if result.get('ocr_status') != 'completed' else result.get('notes') or 'AI extraction could not complete. Retry or request officer review.'),
                'status': 'WARNING',
                'checkStatus': 'processing_failed',
                'severity': 'high',
                'evidence': {'documentId': d.id}
            })
        classification = result.get('classification', {})
        if classification.get('status') != 'match':
            findings.append({
                'type': 'classification',
                'title': 'Document type requires review',
                'description': 'Document type not independently confirmed',
                'status': 'WARNING',
                'checkStatus': 'review',
                'severity': 'medium',
                'evidence': classification
            })
        # Extraction schema fields are candidates, not mandatory requirements.
        requirement = next((r for r in reqs if r.id == d.requirement_id), None)
        required_keys = [k for k in (requirement.ai_check_points or []) if isinstance(k, str) and k in expected_fields(d.document_type)] if requirement else []
        for key in required_keys if result.get('extraction_status') == 'validated' else []:
            if not fields.get(key):
                findings.append({
                    'type': 'missing_field',
                    'title': f'{key} not extracted',
                    'description': 'Field unavailable or unsupported by evidence; review if required',
                    'status': 'WARNING',
                    'checkStatus': 'missing',
                    'severity': 'low',
                    'evidence': {'documentId': d.id, 'field': key}
                })
        for key, val in fields.items():
            detail = (result.get('field_details') or {}).get(str(key), {})
            if val is None or not detail.get('evidence_valid'):
                continue
            evidence = detail.get('evidence') or ''
            confidence = detail.get('confidence')
            record = ExtractedField(
                document_id=d.id,
                field_name=str(key),
                field_value='' if val is None else str(val),
                confidence=float(confidence or 0.0),
                source_text=evidence[:1000]
            )
            extracted_records.append(record);  # staged until document processing completes
            # response details are included in document reports
        # Document status is not changed by extraction.
        doc_reports.append({
            'documentId': d.id,
            'documentType': d.document_type,
            'classification': classification,
            'schemaVersion': result.get('schema_version'),
            'tokenUsage': result.get('token_usage'),
            'ocrEngine': result.get('ocr_engine'),
            'ocrStatus': result.get('ocr_status'),
            'ocrFlags': result.get('ocr_flags', []),
            'ocrPages': result.get('ocr_pages', []),
            'ocrText': result.get('ocr_text', '')[:5000],
            'fields': fields,
            'fieldDetails': result.get('field_details', {}),
            'extractionStatus': result.get('extraction_status'),
            'promptVersion': result.get('prompt_version'),
            'modelVersion': result.get('model_version'),
            'documentHashPrefix': result.get('document_hash_prefix'),
            '_contentHash': result.get('document_hash'),
            'ocrLatencyMs': result.get('ocr_latency_ms'),
            'extractionLatencyMs': result.get('extraction_latency_ms'),
            'feedback': result.get('feedback', []),
            'notes': result.get('notes', '')
        })
    if document_ids:
        db.query(ExtractedField).filter(ExtractedField.document_id.in_(document_ids)).delete(synchronize_session=False)
    db.add_all(extracted_records)
    service = db.get(Service, a.service_id)
    for field in (service.form_fields if service else []):
        value = (a.form_data or {}).get(field.get('name'))
        if field.get('required') and (value is None or not str(value).strip()):
            findings.append({
                'type': 'missing_field',
                'severity': 'high',
                'title': field.get('label', field.get('name')),
                'description': 'Required application field missing',
                'status': 'WARNING',
                'checkStatus': 'missing',
                'fieldAffected': field.get('name')
            })
    findings.extend(run_rules(a.form_data or {}, rules))
    consistency_findings, consistency, consistency_meta = compare_sources(a.form_data or {}, doc_reports)
    # Internal full hashes identify identical copies without exposing them in reports.
    for doc in doc_reports:
        doc.pop('_contentHash', None)
    findings.extend(consistency_findings)
    for finding in findings:
        finding.setdefault('findingId', str(uuid.uuid4()))
        finding.setdefault('id', finding['findingId'])
        finding.setdefault(
            'checkStatus',
            'passed' if finding.get('status') == 'PASS' else 'missing' if finding.get('type') == 'missing_document' else 'review'
        )
    run = VerificationRun(
        application_id=a.id,
        status='processing_failed' if any(f.get('checkStatus') == 'processing_failed' for f in findings) else 'completed',
        overall_outcome='review_required',
        report={}
    )
    db.add(run)
    db.flush()
    for f in findings:
        db.add(VerificationCheck(
            run_id=run.id,
            category=f.get('type', 'check'),
            check_name=f.get('title', 'Check'),
            status=f.get('checkStatus', 'review'),
            message=f.get('description', ''),
            evidence=f.get('evidence') or {'fieldAffected': f.get('fieldAffected')}
        ))
    score = None  # No defensible aggregate eligibility or confidence score.
    preview = bool(job is not None and user.role == 'citizen' and not job.submit_for_review)
    suggestions = []
    service = db.get(Service, a.service_id)
    for field in (service.form_fields if service else []):
        key = field.get('name')
        candidates = {}
        for doc in doc_reports:
            if doc.get('classification', {}).get('status') != 'match':
                continue
            for name, detail in doc.get('fieldDetails', {}).items():
                if canonical(name) != canonical(key) or not detail.get('evidence_valid') or not detail.get('value'):
                    continue
                value = detail['value']
                normalized = normalize(value, canonical(key))
                if normalized is not None:
                    candidates[normalized] = (value, doc['documentId'])
        if len(candidates) == 1:
            value, docid = next(iter(candidates.values()))
            suggestions.append({
                'field': key,
                'label': field.get('label', key),
                'value': value,
                'documentId': docid
            })
    report = {
        'submissionPending': preview,
        'suggestions': suggestions,
        'processingStatus': run.status,
        'checkCounts': {
            'passed': sum(f.get('checkStatus') == 'passed' for f in findings),
            'review': sum(f.get('checkStatus') != 'passed' for f in findings)
        },
        'generatedAt': run.created_at.isoformat(),
        'overallScore': score,
        'eligibilityPassed': False,
        'completenessScore': completeness,
        'consistencyScore': consistency,
        'consistencyDetails': consistency_meta,
        'summary': 'Automated document intake and configured-rule screening only. This is not an official eligibility determination; officer review is required.',
        'missingDocuments': missing,
        'findings': findings,
        'recommendedAction': 'request_documents' if missing else 'manual_review',
        'documents': doc_reports,
        'verificationRunId': run.id
    }
    run.report = report
    a.status = 'action_required' if missing else 'documents_pending' if preview else 'under_officer_review'
    if not missing and not preview:
        assign_available_officer(db, a)
    db.add(AuditLog(
        actor_id=user.id,
        action='VERIFICATION_RUN',
        target_type='application',
        target_id=a.id,
        details=f'run={run.id};documents={len(docs)};findings={len(findings)};phase12=operational_metrics_enabled'
    ))
    if job is not None:
        job.status = "completed"
        job.run_id = run.id
    db.commit()
    return report

@router.get('/verification/{run_id}')
def get_run(run_id: str, db: Session=Depends(get_db), user=Depends(current_user)):
    run = db.query(VerificationRun).filter(VerificationRun.id == run_id).first()
    if not run:
        raise HTTPException(404, 'Verification run not found')
    a = db.query(Application).filter(Application.id == run.application_id).first()
    if user.role == 'citizen' and a.citizen_id != user.id:
        raise HTTPException(403, 'Forbidden')
    if user.role == 'officer' and a.assigned_officer_id != user.id:
        raise HTTPException(403, 'Application is not assigned to you')
    if user.role not in ('citizen', 'officer', 'admin'):
        raise HTTPException(403, 'Forbidden')
    return run.report


@router.post('/applications/{aid}/verify', status_code=202)
def enqueue(
    aid: str,
    confirmation: Confirmation | None=None,
    db: Session=Depends(get_db),
    user=Depends(current_user)
):
    a = db.get(Application, aid)
    if not a:
        raise HTTPException(404, 'Application not found')
    if user.role not in ('citizen', 'officer', 'admin') or (user.role == 'citizen' and a.citizen_id != user.id) or (user.role == 'officer' and a.assigned_officer_id != user.id):
        raise HTTPException(403, 'Forbidden')
    if a.status == 'ai_verifying':
        job = db.query(VerificationJob).filter_by(application_id=aid).order_by(VerificationJob.created_at.desc()).first()
        if job and job.status in ('queued', 'running'):
            return {'jobId': job.id, 'status': job.status}
        raise HTTPException(409, 'Application already processing')
    ensure_mutable(a)
    if user.role == 'citizen' and a.status == 'under_officer_review':
        raise HTTPException(409, 'Application already under review')
    updated_form = None
    if confirmation is not None:
        if user.role != 'citizen':
            raise HTTPException(403, 'Only the applicant can confirm suggestions')
        latest = db.query(VerificationRun).filter_by(application_id=aid).order_by(VerificationRun.created_at.desc()).first()
        if not latest or latest.id != confirmation.runId or not latest.report.get('submissionPending'):
            raise HTTPException(409, 'Run a fresh pre-check before confirming')
        if latest.report.get('missingDocuments'):
            raise HTTPException(409, 'Upload missing mandatory documents first')
        current_ids = {d.id for d in db.query(Document).filter_by(application_id=aid)}
        if current_ids != {d['documentId'] for d in latest.report.get('documents', [])}:
            raise HTTPException(409, 'Documents changed; rerun pre-check')
        service = db.get(Service, a.service_id)
        definitions = {f['name']: f for f in service.form_fields}
        updated_form = dict(a.form_data or {})
        for key, value in confirmation.corrections.items():
            if key not in definitions:
                raise HTTPException(400, 'Unknown form field')
            f = definitions[key]
            if f.get('type') == 'number':
                n = normalize(value, 'income_amount')
                if n is None:
                    raise HTTPException(400, 'Invalid numeric field')
                value = n
            if f.get('type') == 'select' and value not in f.get('options', []):
                raise HTTPException(400, 'Invalid selection')
            if len(str(value)) > 4000:
                raise HTTPException(400, 'Field too long')
            updated_form[key] = value
        for key, f in definitions.items():
            if f.get('required') and (updated_form.get(key) is None or not str(updated_form.get(key, '')).strip()):
                raise HTTPException(400, 'Required field missing: '+key)
    previous = a.status
    changed = db.query(Application).filter(
        Application.id == aid,
        Application.status == previous
    ).update({'status': 'ai_verifying'}, synchronize_session=False)
    if changed != 1:
        raise HTTPException(409, 'Application state changed; retry')
    if updated_form is not None:
        a.form_data = updated_form
    job = VerificationJob(
        application_id=aid,
        actor_id=user.id,
        previous_status=previous,
        submit_for_review=confirmation is not None or user.role != 'citizen'
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        from app.workers.tasks import run_verification_job
        run_verification_job.apply_async(args=[job.id], task_id=job.id, retry=False)
    except Exception:
        job.status = 'failed'
        a.status = previous
        db.commit()
        raise HTTPException(503, 'Verification queue unavailable; retry later')
    return {'jobId': job.id, 'status': 'queued'}

@router.get('/verification-jobs/{job_id}')
def job_status(job_id: str, db: Session=Depends(get_db), user=Depends(current_user)):
    job = db.get(VerificationJob, job_id)
    if not job:
        raise HTTPException(404, 'Job not found')
    a = db.get(Application, job.application_id)
    if user.role not in ('citizen', 'officer', 'admin') or (user.role == 'citizen' and a.citizen_id != user.id) or (user.role == 'officer' and a.assigned_officer_id != user.id):
        raise HTTPException(403, 'Forbidden')
    run = db.get(VerificationRun, job.run_id) if job.run_id else None
    return {'jobId': job.id, 'status': job.status, 'report': run.report if run else None}
