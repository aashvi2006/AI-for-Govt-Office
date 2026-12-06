"""Additive table; existing wallet records retain their officer-reviewed provenance."""
from sqlalchemy import String, ForeignKey, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime
from app.db.database import Base
from app.models.models import now

class VaultScan(Base):
    __tablename__ = 'vault_scans'
    wallet_id: Mapped[str] = mapped_column(ForeignKey('wallet_documents.id'), primary_key=True)
    status: Mapped[str] = mapped_column(String(30), default='queued')
    attempt: Mapped[str] = mapped_column(String(40))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    report: Mapped[dict] = mapped_column(JSON, default=dict)
