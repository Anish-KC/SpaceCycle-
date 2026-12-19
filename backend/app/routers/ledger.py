from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models import LedgerEntry
from backend.app.schemas import LedgerEntryCreate, LedgerEntryResponse

router = APIRouter(prefix="/api/ledger", tags=["Resource Ledger"])


@router.get("", response_model=List[LedgerEntryResponse])
def list_ledger_entries(db: Session = Depends(get_db)):
    """Return all simulated recovered-material ledger entries."""
    return (
        db.query(LedgerEntry)
        .order_by(LedgerEntry.created_at.desc())
        .all()
    )


@router.post("", response_model=LedgerEntryResponse)
def add_ledger_entry(
    entry: LedgerEntryCreate,
    db: Session = Depends(get_db),
):
    """Log a hypothetical recovered material entry to the circular ledger."""
    row = LedgerEntry(**entry.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/{entry_id}")
def delete_ledger_entry(entry_id: int, db: Session = Depends(get_db)):
    """Remove a ledger entry by ID."""
    row = db.query(LedgerEntry).filter(LedgerEntry.id == entry_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Ledger entry not found")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": entry_id}