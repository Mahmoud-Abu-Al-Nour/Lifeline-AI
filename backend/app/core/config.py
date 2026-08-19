from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import AnyHttpUrl, PostgresDsn
from pathlib import Path
from dotenv import load_dotenv
import os

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
ENV_FILE_PATH = ROOT_DIR / ".env"

# Explicitly load .env so that os.environ is populated early
# Using override=True to ensure .env variables are loaded even if empty vars exist
if ENV_FILE_PATH.exists():
    load_dotenv(dotenv_path=ENV_FILE_PATH, override=True)

class Settings(BaseSettings):
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Lifeline AI"

    # API Keys
    GEMINI_API_KEY: str | None = None
    GROQ_API_KEY: str | None = None
    LLM_PROVIDER: str = "gemini"
    LLM_MODEL: str = "gemini-2.5-flash-lite"
    
    DEBUG: bool = False
    
    EMBEDDING_API_KEY: str | None = None
    
    # Qdrant
    QDRANT_URL: str | None = None
    QDRANT_API_KEY: str | None = None
    RETRIEVAL_MIN_SCORE: float = 0.5

    # Database
    DATABASE_URL: str | None = None

    # Maps
    MAPS_API_KEY: str | None = None
    
    # Hospital Discovery (Overpass OSM)
    OVERPASS_API_URL: str = "https://overpass-api.de/api/interpreter"
    HOSPITAL_SEARCH_RADIUS_METERS: int = 5000
    HOSPITAL_RESULTS_LIMIT: int = 5

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE_PATH),
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

settings = Settings()
