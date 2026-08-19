from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, HttpUrl
from urllib.parse import urlparse

class MediaCategory(str, Enum):
    CPR = "CPR"
    ADULT_CHOKING = "ADULT_CHOKING"
    INFANT_CHOKING = "INFANT_CHOKING"
    SEVERE_BLEEDING = "SEVERE_BLEEDING"
    BURNS = "BURNS"
    FRACTURE = "FRACTURE"

class VideoModel(BaseModel):
    video_id: str
    category: MediaCategory
    title: str
    provider: str
    url: str
    embed_url: str
    duration_seconds: Optional[int] = None
    source_name: str
    source_url: str

# Allowlist for safe iframe embedding
TRUSTED_VIDEO_DOMAINS = [
    "www.youtube-nocookie.com",
    "www.youtube.com",
    "youtube.com",
    "youtu.be"
]

def is_trusted_domain(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.hostname in TRUSTED_VIDEO_DOMAINS
    except Exception:
        return False

# Trusted curations
VIDEO_CATALOG: List[VideoModel] = [
    VideoModel(
        video_id="redcross_cpr_1",
        category=MediaCategory.CPR,
        title="Hands-Only CPR",
        provider="American Red Cross",
        url="https://www.youtube.com/watch?v=-Yqk5cHXmgg",
        embed_url="https://www.youtube-nocookie.com/embed/-Yqk5cHXmgg",
        duration_seconds=90,
        source_name="American Red Cross",
        source_url="https://www.redcross.org/"
    ),
    VideoModel(
        video_id="redcross_choking_1",
        category=MediaCategory.ADULT_CHOKING,
        title="First Aid for Choking Adults",
        provider="Canadian Red Cross",
        url="https://www.youtube.com/watch?v=F3zWvL-qG-E",
        embed_url="https://www.youtube-nocookie.com/embed/F3zWvL-qG-E",
        duration_seconds=120,
        source_name="Canadian Red Cross",
        source_url="https://www.redcross.ca/"
    )
]

def get_video_for_category(category: MediaCategory) -> Optional[VideoModel]:
    for video in VIDEO_CATALOG:
        if video.category == category and is_trusted_domain(video.embed_url):
            return video
    return None
