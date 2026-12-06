"""A separate application attachment per requirement, even for identical bytes."""
from pathlib import Path
from uuid import uuid4
from app.models.models import Document, AuditLog


def attach_document(db, application, requirement, user, content, filename, mime,
                    upload_dir, action, details):
    """Replace just this requirement's attachment; never share physical file paths.

    The caller validates ownership, state, requirement, format and size first.
    Each requirement is classified independently during application verification.
    """
    root = Path(upload_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    filename = Path(filename.replace('\\', '/')).name
    path = root / (uuid4().hex + Path(filename).suffix.lower())
    with path.open('xb') as stored:
        stored.write(content)
    old_paths = []
    try:
        old_docs = db.query(Document).filter_by(
            application_id=application.id, requirement_id=requirement.id).all()
        old_paths = [old.file_path for old in old_docs]
        for old in old_docs:
            db.delete(old)
        d = Document(application_id=application.id, requirement_id=requirement.id,
                     document_type=requirement.document_type, title=requirement.title,
                     file_name=filename, file_path=str(path), file_size_bytes=len(content),
                     mime_type=mime, status='pending')
        db.add(d)
        db.flush()
        db.add(AuditLog(actor_id=user.id, action=action,
                        target_type='application' if action == 'WALLET_REUSED' else 'document',
                        target_id=application.id if action == 'WALLET_REUSED' else d.id, details=details))
        db.commit()
    except Exception:
        db.rollback()
        path.unlink(missing_ok=True)
        raise
    # Only remove obsolete, unreferenced files after a successful commit.
    for old_path in old_paths:
        try:
            old = Path(old_path).resolve()
            if old.is_relative_to(root) and not db.query(Document).filter_by(file_path=old_path).first():
                old.unlink(missing_ok=True)
        except OSError:
            pass
    db.refresh(d)
    return d
