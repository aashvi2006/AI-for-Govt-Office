import os
from email_validator import validate_email, EmailNotValidError
from app.db.database import Base, engine, SessionLocal
from app.models.models import User
from app.core.security import hash_password


def main():
    email = os.environ.get("ADMIN_EMAIL", "admin@jansahayak.com").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")
    if not email or not password or len(password.encode("utf-8")) > 72:
        raise SystemExit("Set a valid ADMIN_EMAIL and ADMIN_PASSWORD (max 72 UTF-8 bytes).")
    try:
        email = validate_email(email, check_deliverability=False).normalized.lower()
    except EmailNotValidError as exc:
        raise SystemExit(f"Invalid ADMIN_EMAIL: {exc}") from exc
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        existing = db.query(User).filter_by(email=email).first()
        if existing:
            if existing.role != "admin" or existing.status != "active":
                raise SystemExit("Configured admin email belongs to a non-admin or inactive account; choose another ADMIN_EMAIL.")
            print("Admin already exists; password unchanged.")
            return
        db.add(User(full_name=os.getenv("ADMIN_NAME", "JanSahayak Admin"), email=email,
                    phone="", password_hash=hash_password(password), role="admin", status="active"))
        db.commit()
        print("Admin account created:", email)


if __name__ == "__main__":
    main()
