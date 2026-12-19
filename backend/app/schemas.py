from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class MaterialItem(BaseModel):
    category: str
    share_pct: float
    est_kg: float
    confidence: float


class OrbitalTelemetry(BaseModel):
    norad_id: int
    data_source: str
    live_status: str
    object_name: Optional[str] = None
    epoch: Optional[str] = None
    inclination_deg: Optional[float] = None
    eccentricity: Optional[float] = None
    mean_motion: Optional[float] = None
    apogee_km: Optional[float] = None
    perigee_km: Optional[float] = None
    period_min: Optional[float] = None
    launch_date: Optional[str] = None
    rcs_m2: Optional[float] = None
    ops_status_code: Optional[str] = None
    cache_hit: bool = False


class SpaceObjectSummary(BaseModel):
    norad_id: int
    name: str
    object_type: str
    owner: str
    orbit_regime: str
    estimated_mass_kg: float
    is_simulated: bool = True
    evidence_source: str
    condition_notes: str
    materials: List[MaterialItem]


class SpaceObjectDetail(SpaceObjectSummary):
    telemetry: OrbitalTelemetry


class AssessmentRequest(BaseModel):
    norad_id: int
    custom_notes: Optional[str] = Field(
        default="",
        description="Optional user-entered inspection or scenario notes",
    )


class ReuseOption(BaseModel):
    application: str
    pathway: str  # Component Reuse | Material Recycling | Downcycling
    target_material: str
    suitability_score: int = Field(ge=0, le=100)
    rationale: str
    key_limitations: str


class FeasibilityCheck(BaseModel):
    category: str  # Inspection | Safety | Testing | Certification | Legal & Cost
    question: str
    risk_level: str  # Low | Medium | High
    status: str = "Required"


class AssessmentResponse(BaseModel):
    id: Optional[int] = None
    norad_id: int
    object_name: str
    overall_suitability_score: float
    recommended_pathway: str
    confidence_score: float
    is_simulated: bool = True
    engine_used: str
    summary: str
    missing_evidence: List[str]
    reuse_options: List[ReuseOption]
    feasibility_checklist: List[FeasibilityCheck]
    created_at: Optional[datetime] = None


class LedgerEntryCreate(BaseModel):
    norad_id: int
    object_name: str
    material_category: str
    quantity_kg: float = Field(gt=0)
    pathway: str
    intended_application: str
    testing_status: str = "Pending Inspection"
    is_simulated: bool = True
    notes: Optional[str] = ""


class LedgerEntryResponse(LedgerEntryCreate):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True