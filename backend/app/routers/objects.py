from typing import List
from fastapi import APIRouter, HTTPException
from backend.app.schemas import SpaceObjectDetail, SpaceObjectSummary
from backend.app.services.celestrak import (
    fetch_live_orbital_data,
    get_sample_by_norad,
    load_sample_catalog,
)

router = APIRouter(prefix="/api/objects", tags=["Objects"])


@router.get("", response_model=List[SpaceObjectSummary])
def list_objects():
    """Return all sample orbital objects in the SpaceCycle registry."""
    return load_sample_catalog()


@router.get("/{norad_id}", response_model=SpaceObjectDetail)
async def get_object_detail(norad_id: int):
    """Return an object's material profile merged with live CelesTrak telemetry."""
    obj = get_sample_by_norad(norad_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Object not found in catalog")

    telemetry = await fetch_live_orbital_data(norad_id)
    return {**obj, "telemetry": telemetry}