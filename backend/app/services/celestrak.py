import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
import httpx

CELESTRAK_GP_URL = "https://celestrak.org/NORAD/elements/gp.php"
CELESTRAK_SATCAT_URL = "https://celestrak.org/satcat/records.php"
CACHE_TTL_SECONDS = 7200  # 2 hours (matches CelesTrak refresh policy)

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample_materials.json"

# Simple in-memory cache: {norad_id: {"timestamp": float, "data": dict}}
_orbit_cache: Dict[int, Dict[str, Any]] = {}


def load_sample_catalog() -> List[Dict[str, Any]]:
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def get_sample_by_norad(norad_id: int) -> Optional[Dict[str, Any]]:
    for item in load_sample_catalog():
        if item["norad_id"] == norad_id:
            return item
    return None


async def fetch_live_orbital_data(norad_id: int) -> Dict[str, Any]:
    """Fetch live GP orbital elements and SATCAT metadata from CelesTrak with 2h cache."""
    now = time.time()
    cached = _orbit_cache.get(norad_id)
    if cached and (now - cached["timestamp"]) < CACHE_TTL_SECONDS:
        return {**cached["data"], "cache_hit": True}

    gp_data: Dict[str, Any] = {}
    satcat_data: Dict[str, Any] = {}
    live_status = "live"

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            gp_resp = await client.get(
                CELESTRAK_GP_URL,
                params={"CATNR": norad_id, "FORMAT": "json"},
            )
            if gp_resp.status_code == 200 and gp_resp.text.strip().startswith("["):
                parsed = gp_resp.json()
                if parsed:
                    gp_data = parsed[0]
        except Exception:
            live_status = "fallback"

        try:
            sat_resp = await client.get(
                CELESTRAK_SATCAT_URL,
                params={"CATNR": norad_id, "FORMAT": "json"},
            )
            if sat_resp.status_code == 200 and sat_resp.text.strip().startswith("["):
                parsed = sat_resp.json()
                if parsed:
                    satcat_data = parsed[0]
        except Exception:
            if not gp_data:
                live_status = "fallback"

    result = {
        "norad_id": norad_id,
        "data_source": "CelesTrak GP + SATCAT" if (gp_data or satcat_data) else "Local Fallback",
        "live_status": live_status if (gp_data or satcat_data) else "fallback",
        "object_name": gp_data.get("OBJECT_NAME") or satcat_data.get("OBJECT_NAME"),
        "epoch": gp_data.get("EPOCH"),
        "inclination_deg": gp_data.get("INCLINATION"),
        "eccentricity": gp_data.get("ECCENTRICITY"),
        "mean_motion": gp_data.get("MEAN_MOTION"),
        "apogee_km": satcat_data.get("APOGEE"),
        "perigee_km": satcat_data.get("PERIGEE"),
        "period_min": satcat_data.get("PERIOD"),
        "launch_date": satcat_data.get("LAUNCH_DATE"),
        "rcs_m2": satcat_data.get("RCS"),
        "ops_status_code": satcat_data.get("OPS_STATUS_CODE"),
        "cache_hit": False,
    }

    _orbit_cache[norad_id] = {"timestamp": now, "data": result}
    return result