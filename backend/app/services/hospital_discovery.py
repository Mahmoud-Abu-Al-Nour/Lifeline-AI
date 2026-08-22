import math
import requests
import logging
from typing import List, Optional
from pydantic import BaseModel
from app.core.config import settings

logger = logging.getLogger(__name__)

class HospitalResult(BaseModel):
    name: str
    latitude: float
    longitude: float
    distance_meters: int
    distance_km: float
    address: Optional[str] = None
    phone: Optional[str] = None
    source: str = "OpenStreetMap"
    is_demo_fallback: bool = False

DEMO_FALLBACK_HOSPITALS = [
    HospitalResult(
        name="El-Dorah",
        latitude=0.0,
        longitude=0.0,
        distance_meters=0,
        distance_km=0.0,
        phone="01028110027",
        source="Demo Fallback",
        is_demo_fallback=True
    ),
    HospitalResult(
        name="مستشفى المعلمين (الأصالة)",
        latitude=0.0,
        longitude=0.0,
        distance_meters=0,
        distance_km=0.0,
        phone=None,
        source="Demo Fallback",
        is_demo_fallback=True
    ),
    HospitalResult(
        name="Elmawada[h] Hospital",
        latitude=0.0,
        longitude=0.0,
        distance_meters=0,
        distance_km=0.0,
        phone="0482198818",
        source="Demo Fallback",
        is_demo_fallback=True
    )
]

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate the great circle distance in meters between two points on the earth."""
    # Earth radius in meters
    R = 6371000
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + \
        math.cos(phi1) * math.cos(phi2) * \
        math.sin(delta_lambda / 2.0) ** 2

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def _is_valid_hospital(tags: dict) -> tuple[bool, str]:
    """Validate hospital tags and return (is_valid, rejection_reason)."""
    name = tags.get("name", "").strip()

    # 1. Missing name
    if not name:
        return False, "missing name"

    name_lower = name.lower()

    # 2. Generic/invalid names
    forbidden_names = {"home", "house", "unnamed", "unknown", "null", "unnamed hospital", "hospital"}
    if name_lower in forbidden_names:
        return False, "generic/invalid name (home/house/etc)"

    # 3. Not a hospital (clinic/dispensary)
    clinic_keywords = ["مستوصف", "عيادة", "عيادات", "clinic", "dispensary", "pharmacy"]
    for kw in clinic_keywords:
        if kw in name_lower:
            return False, f"invalid facility type ({kw})"

    # 4. Check amenity/healthcare tags
    amenity = tags.get("amenity")
    healthcare = tags.get("healthcare")
    if amenity != "hospital" and healthcare != "hospital":
        return False, "not tagged as hospital"

    return True, ""

def discover_nearby_hospitals(latitude: float, longitude: float) -> List[HospitalResult]:
    """
    Query OpenStreetMap Overpass API for nearby hospitals with strict filtering.
    """
    url = settings.OVERPASS_API_URL
    radius = 20000  # Discover a broad set of hospitals (20km)

    headers = {
        "User-Agent": "curl/7.81.0",
        "Accept": "*/*"
    }

    logger.info(f"hospital_discovery | Starting live search for USER: lat={latitude}, lon={longitude}")

    query = f"""
    [out:json][timeout:15];
    (
      nwr["amenity"="hospital"](around:{radius},{latitude},{longitude});
      nwr["healthcare"="hospital"](around:{radius},{latitude},{longitude});
    );
    out center;
    """

    try:
        payload = {"data": query}
        resp = requests.post(url, data=payload, headers=headers, timeout=20)
        resp.raise_for_status()
        data = resp.json()
    except (requests.exceptions.RequestException, ValueError) as e:
        logger.error(f"hospital_discovery | Overpass API failure: {e}")
        return DEMO_FALLBACK_HOSPITALS

    elements = data.get("elements", [])
    if not elements:
        logger.info("hospital_discovery | No elements found. Returning fallback.")
        return DEMO_FALLBACK_HOSPITALS

    logger.info(f"hospital_discovery | RAW CANDIDATES: {len(elements)}")

    raw_results = []
    seen_ids = set()

    # 1. Discover many candidates & Validate coordinates
    for el in elements:
        el_id = el.get("id")
        tags = el.get("tags", {})
        el_lat = el.get("lat") or (el.get("center", {}).get("lat"))
        el_lon = el.get("lon") or (el.get("center", {}).get("lon"))

        if not el_lat or not el_lon:
            logger.info(f"candidate {el_id} | REJECT | reason: missing coordinates")
            continue

        # 2. Calculate distance
        dist_meters = haversine(latitude, longitude, el_lat, el_lon)
        dist_km = round(dist_meters / 1000.0, 1)

        raw_results.append({
            "id": el_id,
            "tags": tags,
            "lat": el_lat,
            "lon": el_lon,
            "dist_meters": dist_meters,
            "dist_km": dist_km
        })

    # 3. Sort by distance ascending FIRST
    raw_results.sort(key=lambda x: x["dist_meters"])

    final_results: List[HospitalResult] = []

    # 4. Remove duplicates & Filter invalid records
    for cand in raw_results:
        el_id = cand["id"]

        # Deduplicate
        if el_id in seen_ids:
            continue
        seen_ids.add(el_id)

        tags = cand["tags"]
        name = tags.get("name", "Unnamed")
        dist_km = cand["dist_km"]

        is_valid, reason = _is_valid_hospital(tags)

        if not is_valid:
            logger.info(f"candidate {el_id} '{name}' ({dist_km}km) | REJECT | reason: {reason}")
            continue

        # 5. Build final valid candidate
        logger.info(f"candidate {el_id} '{name}' ({dist_km}km) | ACCEPT | amenity={tags.get('amenity')} healthcare={tags.get('healthcare')}")

        address_parts = []
        street = tags.get("addr:street")
        housenumber = tags.get("addr:housenumber")
        city = tags.get("addr:city")
        if housenumber and street:
            address_parts.append(f"{housenumber} {street}")
        elif street:
            address_parts.append(street)
        if city:
            address_parts.append(city)
        full_address = ", ".join(address_parts) if address_parts else None

        phone = tags.get("phone") or tags.get("contact:phone")

        final_results.append(HospitalResult(
            name=name,
            latitude=cand["lat"],
            longitude=cand["lon"],
            distance_meters=int(cand["dist_meters"]),
            distance_km=dist_km,
            address=full_address,
            phone=phone
        ))

        if len(final_results) >= settings.HOSPITAL_RESULTS_LIMIT:
            break

    logger.info(f"hospital_discovery | VALID HOSPITALS: {len(final_results)}")
    logger.info("hospital_discovery | --- FINAL TOP 3 ---")
    for i, h in enumerate(final_results):
        logger.info(f"[{i+1}] {h.name} | {h.distance_km}km | lat={h.latitude} lon={h.longitude}")

    if not final_results:
        return DEMO_FALLBACK_HOSPITALS

    return final_results
