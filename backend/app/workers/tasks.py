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
