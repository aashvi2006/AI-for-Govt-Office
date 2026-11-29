from pathlib import Path
from sqlalchemy import create_engine, event
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from app.core.config import settings

url = make_url(settings.database_url)
options = {"pool_pre_ping": True}
if url.get_backend_name() == "sqlite":
    if url.database and url.database != ":memory:":
        Path(url.database).parent.mkdir(parents=True, exist_ok=True)
    options["connect_args"] = {"check_same_thread": False, "timeout": 30}
engine = create_engine(url, **options)

if url.get_backend_name() == "sqlite":
    @event.listens_for(engine, "connect")
    def configure_sqlite(connection, record):
        cursor = connection.cursor()
        try:
            cursor.execute("PRAGMA busy_timeout=30000")
            cursor.execute("PRAGMA foreign_keys=ON")
            # Rollback journal is safer for Docker Desktop Windows bind mounts.
            cursor.execute("PRAGMA journal_mode=DELETE")
        finally:
            cursor.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
