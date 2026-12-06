"""Create the initial non-demo administrator interactively inside the backend container."""
from getpass import getpass
from app.db.database import SessionLocal, Base, engine
from app.models.models import User
from app.core.security import hash_password

def main():
    email = input('Admin email: ').strip().lower()
    name = input('Admin name: ').strip()
    password = getpass('Password (12+ characters): ')
    if '@' not in email or not name or len(password) < 12 or len(password.encode()) > 72:
        raise SystemExit('Invalid input')
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if db.query(User).filter_by(email=email).first():
            raise SystemExit('Account exists; no changes made')
        db.add(User(
            email=email,
            full_name=name,
            role='admin',
            status='active',
            password_hash=hash_password(password)
        ))
        db.commit()
    print('Administrator created.')
if __name__ == '__main__':
    main()
