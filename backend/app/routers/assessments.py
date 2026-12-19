import json
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend.app.database import get_db
from backend.app.models import AssessmentRecord
from backend.app.schemas import AssessmentRequest, AssessmentResponse
from backend.app.services.ai_engine import run_material_assessment
from backend.app.services.celestrak import (
    fetch_live_orbital_data,
    get_sample_by_norad,
)

router = APIRouter(prefix="/api/assessments", tags=["Assessments"])


def _record_to_response(rec: AssessmentRecord) -> dict:
    payload = json.loads(rec.payload_json)
    return {
        "id": rec.id,
        "norad_id": rec.norad_id,
        "object_name": rec.object_name,
        "overall_suitability_score": rec.overall_suitability_score,
        "recommended_pathway": rec.recommended_pathway,
        "confidence_score": rec.confidence_score,
        "is_simulated": rec.is_simulated,
        "engine_used": rec.engine_used,
        "summary": rec.summary,
        "missing_evidence": payload.get("missing_evidence", []),
        "reuse_options": payload.get("reuse_options", []),
        "feasibility_checklist": payload.get("feasibility_checklist", []),
        "created_at": rec.created_at,
    }


@router.post("/run", response_model=AssessmentResponse)
async def create_assessment(
    req: AssessmentRequest,
    db: Session = Depends(get_db),
):
    """Run AI material & reuse suitability assessment and persist the result."""
    obj = get_sample_by_norad(req.norad_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Object not found in catalog")

    telemetry = await fetch_live_orbital_data(req.norad_id)
    result = run_material_assessment(obj, telemetry, req.custom_notes or "")

    payload = {
        "missing_evidence": result["missing_evidence"],
        "reuse_options": result["reuse_options"],
        "feasibility_checklist": result["feasibility_checklist"],
    }

    record = AssessmentRecord(
        norad_id=obj["norad_id"],
        object_name=obj["name"],
        overall_suitability_score=result["overall_suitability_score"],
        recommended_pathway=result["recommended_pathway"],
        confidence_score=result["confidence_score"],
        is_simulated=result["is_simulated"],
        engine_used=result["engine_used"],
        summary=result["summary"],
        payload_json=json.dumps(payload),
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return _record_to_response(record)


@router.get("", response_model=List[AssessmentResponse])
def list_assessments(limit: int = 20, db: Session = Depends(get_db)):
    """List recent saved assessments."""
    rows = (
        db.query(AssessmentRecord)
        .order_by(AssessmentRecord.created_at.desc())
        .limit(limit)
        .all()
    )
    return [_record_to_response(r) for r in rows]