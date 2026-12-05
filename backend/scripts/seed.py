"""Create additional local checklist-testing accounts; run as scripts.seed."""
import os

from app.db.database import Base, engine, SessionLocal
from app.models.models import User
from app.core.security import hash_password, verify_password


def main():
    if os.getenv('ENABLE_DEMO_ACCOUNTS', 'false').lower() != 'true':
        raise SystemExit('Enable demo accounts first. Never run on a public production database.')

    accounts = [
        (f'cit{i}@gmail.com', f'citien{i}', f'Test Citizen {i}', 'citizen')
        for i in range(1, 11)
    ] + [
        (f'officer{i}@gmail.com', 'officer12345', f'Test Officer {i}', 'officer')
        for i in range(1, 6)
    ]
    Base.metadata.create_all(bind=engine)
    created = 0
    with SessionLocal() as db:
        for email, password, name, role in accounts:
            user = db.query(User).filter_by(email=email).first()
            if user is not None:
                if user.role != role or user.status != 'active' or not verify_password(password, user.password_hash):
                    raise SystemExit(f'Account conflict: {email}. Existing account left unchanged; resolve manually and rerun.')
                continue
            db.add(User(email=email, full_name=name, phone='', role=role,
                        status='active', password_hash=hash_password(password)))
            created += 1
        db.commit()
    print(f'{created} accounts created; {len(accounts)-created} already ready.')
    for email, _, _, role in accounts:
        print(f'{role}: {email}')


if __name__ == '__main__':
    main()
