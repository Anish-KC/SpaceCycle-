from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text
from backend.app.database import Base


class AssessmentRecord(Base):
    __tablename__ = "assessments"

    id = Column(Integer, primary_key=True, index=True)
    norad_id = Column(Integer, index=True, nullable=False)
    object_name = Column(String(120), nullable=False)
    overall_suitability_score = Column(Float, nullable=False)
    recommended_pathway = Column(String(60), nullable=False)  # Reuse | Recycle | Downcycle | Reject
    confidence_score = Column(Float, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    engine_used = Column(String(60), nullable=False)  # gemini-2.5-flash | rule-fallback
    summary = Column(Text, nullable=False)
    payload_json = Column(Text, nullable=False)  # Full JSON (reuse options, checks, missing evidence)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)


class LedgerEntry(Base):
    __tablename__ = "ledger_entries"

    id = Column(Integer, primary_key=True, index=True)
    norad_id = Column(Integer, index=True, nullable=False)
    object_name = Column(String(120), nullable=False)
    material_category = Column(String(80), nullable=False)
    quantity_kg = Column(Float, nullable=False)
    pathway = Column(String(60), nullable=False)  # Component Reuse | Material Recycling | Downcycling
    intended_application = Column(String(200), nullable=False)
    testing_status = Column(String(60), default="Pending Inspection", nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    notes = Column(Text, default="", nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)