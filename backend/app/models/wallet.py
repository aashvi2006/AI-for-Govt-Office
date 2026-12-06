from sqlalchemy import String, ForeignKey, Integer, DateTime, Boolean, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.models.models import uid, now
from app.db.database import Base

class WalletDocument(Base):
    __tablename__ = 'wallet_documents'
    __table_args__ = (UniqueConstraint('citizen_id', 'sha256', 'document_type'),)
    id: Mapped[str] = mapped_column(String, primary_key=True, default=uid)
    citizen_id: Mapped[str] = mapped_column(ForeignKey('users.id'), index=True)
    source_document_id: Mapped[str] = mapped_column(String)
    document_type: Mapped[str] = mapped_column(String)
    file_name: Mapped[str] = mapped_column(String)
    file_path: Mapped[str] = mapped_column(String)
    mime_type: Mapped[str] = mapped_column(String)
    file_size_bytes: Mapped[int] = mapped_column(Integer)
    sha256: Mapped[str] = mapped_column(String(64))
    reviewed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
