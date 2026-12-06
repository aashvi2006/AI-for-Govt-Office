from app.workers.celery_app import celery_app

@celery_app.task(
    bind=True,
    max_retries=2,
    ignore_result=True,
    soft_time_limit=1100,
    time_limit=1200
)
def run_verification_job(self, job_id):
    from app.db.database import SessionLocal
    from app.models.verification import VerificationJob
    from app.models.models import Application, User
    from app.api.routes.verification import verify
    with SessionLocal() as db:
        if db.query(VerificationJob).filter_by(id=job_id, status='queued').update(
            {'status': 'running'},
            synchronize_session=False
        ) != 1:
            return
        db.commit()
        job = db.get(VerificationJob, job_id)
        try:
            user = db.get(User, job.actor_id)
            if not user or user.status != 'active':
                raise ValueError('Actor inactive')
            verify(job.application_id, db, user, job)
        except Exception:
            db.rollback()
            job = db.get(VerificationJob, job_id)
            if self.request.retries < self.max_retries:
                job.status = 'queued'
                db.commit()
                raise self.retry(countdown=5*(self.request.retries+1))
            job.status = 'failed'
            a = db.get(Application, job.application_id)
            if a.status == 'ai_verifying':
                a.status = job.previous_status
            db.commit()

@celery_app.task(bind=True, ignore_result=True, soft_time_limit=1100, time_limit=1200)
def run_vault_scan(self, wallet_id, attempt):
    from app.db.database import SessionLocal
    from app.models.vault_scan import VaultScan
    from app.models.wallet import WalletDocument
    from app.models.models import now
    from app.core.config import settings
    from app.ai.pipeline import run_document_pipeline
    from app.api.routes.wallet import read_safe
    from hashlib import sha256
    from types import SimpleNamespace
    with SessionLocal() as db:
        if db.query(VaultScan).filter_by(wallet_id=wallet_id, attempt=attempt, status='queued').update({'status': 'running', 'updated_at': now()}, synchronize_session=False) != 1:
            return
        db.commit()
        item = db.get(WalletDocument, wallet_id)
        if not item or not item.active:
            return
        doc = SimpleNamespace(file_path=item.file_path, mime_type=item.mime_type, document_type=item.document_type)
        digest = item.sha256
        db.commit()  # no DB transaction during OCR or provider requests
        try:
            if sha256(read_safe(doc.file_path)).hexdigest() != digest:
                raise ValueError('Integrity mismatch')
            report = run_document_pipeline(doc, settings.gemini_api_key, settings.gemini_model)
            if report.get('document_hash') != digest:
                raise ValueError('Integrity mismatch')
            failed = report.get('ocr_status') != 'completed' or report.get('extraction_status') != 'validated'
            review = any(f['status'] in ('review', 'missing', 'processing_failed') for f in report.get('feedback', []))
            status = 'failed' if failed else 'review_required' if review else 'completed'
        except Exception:
            report = {'notes': 'Document processing could not complete. Retry the scan.'}
            status = 'failed'
        # Conditional update discards stale results after revocation or a newer retry.
        db.query(VaultScan).filter_by(wallet_id=wallet_id, attempt=attempt, status='running').update({'status': status, 'report': report, 'updated_at': now()}, synchronize_session=False)
        db.commit()
