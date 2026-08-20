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

def discover_nearby_hospitals(latitude: float, longitude: float) -> List[HospitalResult]:
    """
    Query OpenStreetMap Overpass API for nearby hospitals.
    Does NOT use LLM or fabricate any data.
    """
    radius = settings.HOSPITAL_SEARCH_RADIUS_METERS
    url = settings.OVERPASS_API_URL
    
    # Overpass QL query: find nodes, ways, and relations with amenity=hospital within radius
    query = f"""
    [out:json][timeout:10];
    (
      nwr["amenity"="hospital"](around:{radius},{latitude},{longitude});
    );
    out center;
    """
    
    headers = {
        "User-Agent": "curl/7.81.0",
        "Accept": "*/*"
    }
    
    logger.info(f"hospital_discovery | Overpass query for lat={latitude}, lon={longitude}, radius={radius}")
    
    try:
        # Pass query as urlencoded string mimicking curl -d "data=..."
        payload = {"data": query}
        resp = requests.post(url, data=payload, headers=headers, timeout=15)
        resp.raise_for_status()
        data = resp.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"hospital_discovery | Overpass API failure: {e}")
        # Fallback logic: strictly return empty list to prevent hallucination
        return []
    
    elements = data.get("elements", [])
    results: List[HospitalResult] = []
    
    for el in elements:
        tags = el.get("tags", {})
        
        # Coordinates can be on the element itself or in 'center' for ways/relations
        el_lat = el.get("lat") or (el.get("center", {}).get("lat"))
        el_lon = el.get("lon") or (el.get("center", {}).get("lon"))
        
        if not el_lat or not el_lon:
            continue
            
        dist_meters = haversine(latitude, longitude, el_lat, el_lon)
        dist_km = round(dist_meters / 1000.0, 1)
        
        # Extract metadata
        name = tags.get("name", "Unnamed hospital")
        
        # Compile address if available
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
        
        results.append(HospitalResult(
            name=name,
            latitude=el_lat,
            longitude=el_lon,
            distance_meters=int(dist_meters),
            distance_km=dist_km,
            address=full_address,
            phone=phone
        ))
        
    # Sort by distance
    results.sort(key=lambda x: x.distance_meters)
    
    # Limit to top N
    return results[:settings.HOSPITAL_RESULTS_LIMIT]
