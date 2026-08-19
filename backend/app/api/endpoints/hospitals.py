from fastapi import APIRouter, HTTPException, Query
from typing import List
from app.services.hospital_discovery import discover_nearby_hospitals, HospitalResult

router = APIRouter()

@router.get("/nearby", response_model=List[HospitalResult])
def get_nearby_hospitals(
    latitude: float = Query(..., ge=-90.0, le=90.0, description="User latitude"),
    longitude: float = Query(..., ge=-180.0, le=180.0, description="User longitude")
):
    """
    Retrieve nearby hospitals using OpenStreetMap Overpass.
    """
    try:
        results = discover_nearby_hospitals(latitude, longitude)
        return results
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail="An unexpected error occurred during hospital discovery.")
