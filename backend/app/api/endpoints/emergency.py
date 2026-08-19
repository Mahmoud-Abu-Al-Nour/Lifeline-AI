from fastapi import APIRouter, HTTPException, Query
from app.services.emergency_contacts import get_emergency_contacts, CountryEmergencyConfig

router = APIRouter()

@router.get("/", response_model=CountryEmergencyConfig)
def get_emergency_numbers(country: str = Query("EG", description="ISO 3166-1 alpha-2 country code")):
    """
    Retrieve deterministic, verified emergency numbers for a specified country.
    Defaults to 'EG' (Egypt).
    """
    try:
        config = get_emergency_contacts(country)
        return config
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
