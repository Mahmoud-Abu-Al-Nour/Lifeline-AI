from enum import Enum
from typing import List
from pydantic import BaseModel

class ServiceType(str, Enum):
    AMBULANCE = "AMBULANCE"
    POLICE = "POLICE"
    FIRE = "FIRE"
    GENERAL_EMERGENCY = "GENERAL_EMERGENCY"

class EmergencyContact(BaseModel):
    service_type: ServiceType
    display_name: str
    phone_number: str

class CountryEmergencyConfig(BaseModel):
    country_code: str
    country_name: str
    source_name: str
    source_url: str
    verified_at: str
    contacts: List[EmergencyContact]

# In-memory configuration store
# Source: Egyptian Ministry of Communications and Information Technology
_CONFIG_DB = {
    "EG": CountryEmergencyConfig(
        country_code="EG",
        country_name="Egypt",
        source_name="Egyptian Ministry of Communications and Information Technology",
        source_url="https://mcit.gov.eg/",
        verified_at="2026-08-19",
        contacts=[
            EmergencyContact(service_type=ServiceType.AMBULANCE, display_name="Ambulance", phone_number="123"),
            EmergencyContact(service_type=ServiceType.POLICE, display_name="Police", phone_number="122"),
            EmergencyContact(service_type=ServiceType.FIRE, display_name="Fire Department", phone_number="180"),
            EmergencyContact(service_type=ServiceType.GENERAL_EMERGENCY, display_name="General Emergency", phone_number="112"),
        ]
    )
}

def get_emergency_contacts(country_code: str) -> CountryEmergencyConfig:
    """Retrieve verified emergency contacts for a given country code."""
    config = _CONFIG_DB.get(country_code.upper())
    if not config:
        raise ValueError(f"No emergency contact configuration found for country: {country_code}")
    return config
