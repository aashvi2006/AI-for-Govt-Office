"""Seed the three fixed local-demo accounts; never change another account's role."""
import os
from app.db.database import Base, engine, SessionLocal
from app.models.models import User
from app.core.security import hash_password, verify_password

ACCOUNTS = (
    ('admin@jansahayak.com', 'admin123', 'Admin', 'admin'),
    ('citizen1@jansahayak.com', 'citizen1', 'Citizen 1', 'citizen'),
    ('officer1@jansahayak.com', 'officer1', 'Officer 1', 'officer'),
)


def main():
    if os.getenv('ENABLE_DEMO_ACCOUNTS', 'false').lower() != 'true':
        return
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        for email, password, name, role in ACCOUNTS:
            user = db.query(User).filter_by(email=email).first()
            if user is None:
                db.add(User(email=email, full_name=name, phone='', role=role,
                            status='active', password_hash=hash_password(password)))
            else:
                if user.role != role or user.status != 'active':
                    raise SystemExit(f'Demo account conflict: {email}; check role and status.')
                if not verify_password(password, user.password_hash):
                    user.password_hash = hash_password(password)
        db.commit()
    print('Three local demo accounts ready.')


if __name__ == '__main__':
    main()
