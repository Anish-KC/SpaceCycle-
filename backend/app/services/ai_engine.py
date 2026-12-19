import json
import os
from pathlib import Path
from typing import Any, Dict
from dotenv import load_dotenv
from google import genai
from google.genai import types

ENV_PATH = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(dotenv_path=ENV_PATH)

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
MODEL_NAME = "gemini-2.5-flash"


def _build_prompt(
    obj: Dict[str, Any],
    telemetry: Dict[str, Any],
    custom_notes: str = "",
) -> str:
    return (
        "You are the AI Material & Reuse Suitability Engine for SpaceCycle, "
        "a space-debris circular-economy decision-support platform.\n"
        "Analyze the orbital object below and return STRICT JSON only "
        "(no markdown fences).\n\n"
        "IMPORTANT RULES:\n"
        "1. Orbital tracking data does NOT prove exact alloy grade, "
        "radiation fatigue, or structural integrity. Always surface "
        "uncertainty and missing evidence.\n"
        "2. Distinguish clearly between three pathways:\n"
        '   - "Component Reuse" (intact qualified part)\n'
        '   - "Material Recycling" (reprocessing into feedstock)\n'
        '   - "Downcycling" (non-critical brackets, shielding, or ballast)\n'
        '3. Set "recommended_pathway" to one of: '
        '"Reuse", "Recycle", "Downcycle", or "Reject".\n\n'
        "OBJECT PROFILE (SIMULATED ENGINEERING RECORD):\n"
        f"{json.dumps(obj, indent=2)}\n\n"
        "LIVE ORBITAL TELEMETRY:\n"
        f"{json.dumps(telemetry, indent=2)}\n\n"
        "USER / INSPECTION NOTES:\n"
        f"{custom_notes or 'None provided.'}\n\n"
        "Return a JSON object with this exact schema:\n"
        "{\n"
        '  "overall_suitability_score": 0,\n'
        '  "recommended_pathway": "Recycle",\n'
        '  "confidence_score": 0.0,\n'
        '  "summary": "2-3 sentence evidence-aware assessment",\n'
        '  "missing_evidence": ["item 1", "item 2", "item 3"],\n'
        '  "reuse_options": [\n'
        "    {\n"
        '      "application": "specific in-space application",\n'
        '      "pathway": "Material Recycling",\n'
        '      "target_material": "material category",\n'
        '      "suitability_score": 75,\n'
        '      "rationale": "why this fits",\n'
        '      "key_limitations": "risks or processing limits"\n'
        "    }\n"
        "  ],\n"
        '  "feasibility_checklist": [\n'
        "    {\n"
        '      "category": "Inspection",\n'
        '      "question": "specific check required before recovery",\n'
        '      "risk_level": "High",\n'
        '      "status": "Required"\n'
        "    }\n"
        "  ]\n"
        "}\n"
        "Provide 3 reuse_options and 5 feasibility_checklist items "
        "(Inspection, Safety, Testing, Certification, Legal & Cost)."
    )


def _fallback_assessment(
    obj: Dict[str, Any],
    telemetry: Dict[str, Any],
    custom_notes: str = "",
) -> Dict[str, Any]:
    """Deterministic rule-based fallback if Gemini API is unavailable."""
    mass = float(obj.get("estimated_mass_kg", 0))
    obj_type = obj.get("object_type", "DEBRIS")
    materials = obj.get("materials", [])
    avg_conf = (
        round(sum(m["confidence"] for m in materials) / len(materials), 2)
        if materials
        else 0.45
    )

    if mass < 10:
        score = 18.0
        pathway = "Reject"
        summary = (
            f"{obj['name']} has negligible recoverable mass ({mass} kg) "
            "and high historical value. Recovery is operationally "
            "and economically unjustifiable."
        )
    elif "DEBRIS" in obj_type:
        score = 42.0
        pathway = "Downcycle"
        summary = (
            f"{obj['name']} is a fragmented debris object ({mass} kg) "
            "with high fatigue uncertainty. Intact component reuse is "
            "ruled out; only bulk metal downcycling is worth studying."
        )
    elif "ROCKET BODY" in obj_type:
        score = 79.0
        pathway = "Recycle"
        summary = (
            f"{obj['name']} offers a high-mass ({mass} kg) aluminium-alloy "
            "tank structure. Strong candidate for in-space material "
            "recycling into structural feedstock or propellant."
        )
    else:
        score = 68.0
        pathway = "Recycle"
        summary = (
            f"{obj['name']} contains substantial aluminium, titanium, and "
            f"solar-array mass ({mass} kg), but LEO radiation and tumble "
            "require close-proximity inspection before recovery."
        )

    if custom_notes:
        summary += f" Additional note considered: {custom_notes[:120]}"

    top_mat = materials[0]["category"] if materials else "Aluminium Alloys"
    second_mat = (
        materials[1]["category"] if len(materials) > 1 else "Titanium Alloys"
    )

    return {
        "overall_suitability_score": score,
        "recommended_pathway": pathway,
        "confidence_score": avg_conf,
        "is_simulated": True,
        "engine_used": "rule-fallback",
        "summary": summary,
        "missing_evidence": [
            "Close-proximity optical/LiDAR inspection of tumble rate",
            "Verified manufacturer alloy-grade and fatigue records",
            "Radiation embrittlement and micro-meteoroid impact data",
        ],
        "reuse_options": [
            {
                "application": "In-space structural trusses & brackets",
                "pathway": "Material Recycling",
                "target_material": top_mat,
                "suitability_score": min(95, int(score + 8)),
                "rationale": (
                    f"High estimated share of {top_mat} suits reforming "
                    "into non-critical orbital structures."
                ),
                "key_limitations": (
                    "Requires alloy separation, contaminant removal, "
                    "and microgravity processing."
                ),
            },
            {
                "application": (
                    "Scrap aluminium-to-propellant feedstock "
                    "(DEXTER-class refuellable thrusters)"
                ),
                "pathway": "Material Recycling",
                "target_material": "Aluminium Alloys",
                "suitability_score": min(90, int(score + 4)),
                "rationale": (
                    "Converts bulk scrap aluminium into propellant without "
                    "needing high-grade structural certification."
                ),
                "key_limitations": (
                    "Propellant conversion hardware is still in ground "
                    "and lab validation stages."
                ),
            },
            {
                "application": "Radiation shielding or passive ballast",
                "pathway": "Downcycling",
                "target_material": second_mat,
                "suitability_score": max(25, int(score - 6)),
                "rationale": (
                    "Lowest qualification barrier when material integrity "
                    "or alloy purity is uncertain."
                ),
                "key_limitations": (
                    "Lower economic return compared to structural "
                    "or component recovery."
                ),
            },
        ],
        "feasibility_checklist": [
            {
                "category": "Inspection",
                "question": (
                    "Has rendezvous inspection verified tumble rate "
                    "and structural integrity?"
                ),
                "risk_level": "High",
                "status": "Required",
            },
            {
                "category": "Safety",
                "question": (
                    "Are residual propellants, tanks, and batteries "
                    "confirmed passivated?"
                ),
                "risk_level": "High",
                "status": "Required",
            },
            {
                "category": "Testing",
                "question": (
                    "Has alloy composition and radiation/thermal fatigue "
                    "been sampled and verified?"
                ),
                "risk_level": "Medium",
                "status": "Required",
            },
            {
                "category": "Certification",
                "question": (
                    "Does the target application have a qualification "
                    "standard for recycled feedstock?"
                ),
                "risk_level": "Medium",
                "status": "Required",
            },
            {
                "category": "Legal & Cost",
                "question": (
                    "Has the launching state granted ownership transfer, "
                    "and does recovery beat launch cost?"
                ),
                "risk_level": "High",
                "status": "Required",
            },
        ],
    }


def run_material_assessment(
    obj: Dict[str, Any],
    telemetry: Dict[str, Any],
    custom_notes: str = "",
) -> Dict[str, Any]:
    """Run AI assessment via Gemini API, falling back cleanly if unavailable."""
    if not GEMINI_API_KEY or GEMINI_API_KEY == "your_google_ai_studio_key_here":
        return _fallback_assessment(obj, telemetry, custom_notes)

    try:
        client = genai.Client(api_key=GEMINI_API_KEY)
        prompt = _build_prompt(obj, telemetry, custom_notes)

        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.3,
            ),
        )

        raw_text = (response.text or "").strip()
        parsed = json.loads(raw_text)

        return {
            "overall_suitability_score": float(
                parsed.get("overall_suitability_score", 50)
            ),
            "recommended_pathway": str(
                parsed.get("recommended_pathway", "Recycle")
            ),
            "confidence_score": float(parsed.get("confidence_score", 0.65)),
            "is_simulated": True,
            "engine_used": MODEL_NAME,
            "summary": str(parsed.get("summary", "")),
            "missing_evidence": list(parsed.get("missing_evidence", [])),
            "reuse_options": list(parsed.get("reuse_options", [])),
            "feasibility_checklist": list(
                parsed.get("feasibility_checklist", [])
            ),
        }
    except Exception:
        return _fallback_assessment(obj, telemetry, custom_notes)