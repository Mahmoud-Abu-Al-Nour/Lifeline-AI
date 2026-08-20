import os
import re
import math
from enum import Enum
from typing import List, Optional
from pydantic import BaseModel
from urllib.parse import urlparse

class MediaCategory(str, Enum):
    CPR = "CPR"
    ADULT_CHOKING = "ADULT_CHOKING"
    INFANT_CHOKING = "INFANT_CHOKING"
    CHOKING = "CHOKING"
    SEVERE_BLEEDING = "SEVERE_BLEEDING"
    BURNS = "BURNS"
    FRACTURE = "FRACTURE"
    STROKE = "STROKE"

class VideoModel(BaseModel):
    video_id: str
    topic: List[MediaCategory]
    title: str
    description: str = ""
    provider: str
    channel: str = ""
    url: str
    embed_url: str
    duration_seconds: Optional[int] = None
    views: int = 0
    likes: int = 0
    verified: bool = True
    verified_at: Optional[str] = None
    source_name: str
    source_url: str

TRUSTED_VIDEO_DOMAINS = [
    "www.youtube-nocookie.com",
    "www.youtube.com",
    "youtube.com",
    "youtu.be"
]

APPROVED_SOURCES = [
    "British Red Cross",
    "FAST Rescue OHS"
]

VIDEO_RELEVANCE_THRESHOLD = float(os.getenv("VIDEO_RELEVANCE_THRESHOLD", "0.70"))
MAX_VIDEO_DURATION_SECONDS = 90

TAXONOMY_KEYWORDS = {
    MediaCategory.CPR: ["cpr", "cardiopulmonary resuscitation", "resuscitation", "chest compressions", "cardiac arrest", "not breathing", "unconscious and not breathing", "adult cpr", "child cpr", "infant cpr", "unresponsive", "breathing", "aed", "defibrillator"],
    MediaCategory.ADULT_CHOKING: ["choking", "choked", "airway obstruction", "blocked airway", "foreign body airway obstruction", "back blows", "abdominal thrusts", "heimlich"],
    MediaCategory.INFANT_CHOKING: ["choking", "choked", "airway obstruction", "blocked airway", "foreign body airway obstruction", "back blows", "abdominal thrusts", "heimlich"],
    MediaCategory.CHOKING: ["choking", "choked", "airway obstruction", "blocked airway", "foreign body airway obstruction", "back blows", "abdominal thrusts", "heimlich"],
    MediaCategory.SEVERE_BLEEDING: ["severe bleeding", "heavy bleeding", "blood loss", "spurting blood", "bleeding heavily", "hemorrhage", "major bleeding", "wound bleeding", "tourniquet", "bleeding", "wound", "pressure"],
    MediaCategory.BURNS: ["burn", "burns", "burn injury", "scald", "hot water burn", "thermal burn", "burned", "burnt", "thermal injury", "cool running water"],
    MediaCategory.FRACTURE: ["fracture", "broken bone", "broken arm", "broken leg", "broken wrist", "broken ankle", "bone sticking out", "bone fracture", "broken", "twisted ankle", "sprain", "immobilize", "injury"],
    MediaCategory.STROKE: ["stroke", "face drooping", "arm weakness", "speech difficulty", "slurred speech", "fast", "sudden weakness"]
}

def is_trusted_domain(url: str) -> bool:
    try:
        parsed = urlparse(url)
        return parsed.hostname in TRUSTED_VIDEO_DOMAINS
    except Exception:
        return False

def is_video_eligible(video: VideoModel, query: str, detected_category: MediaCategory) -> bool:
    if not video.verified:
        return False
    if video.provider not in APPROVED_SOURCES:
        return False
    if video.duration_seconds is None or video.duration_seconds > MAX_VIDEO_DURATION_SECONDS:
        return False
    if not is_trusted_domain(video.embed_url):
        return False
        
    # Topic matching is now the core requirement for eligibility as per specification
    if detected_category not in video.topic:
        return False
        
    return True

VIDEO_CATALOG: List[VideoModel] = [
    VideoModel(
        video_id="ewmbiHraztk",
        topic=[MediaCategory.CHOKING, MediaCategory.ADULT_CHOKING, MediaCategory.INFANT_CHOKING],
        title="Choking: First aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=ewmbiHraztk",
        embed_url="https://www.youtube.com/embed/ewmbiHraztk",
        duration_seconds=60,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    ),
    VideoModel(
        video_id="0AuQ30idF0c",
        topic=[MediaCategory.BURNS],
        title="Burns and scalds: First aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=0AuQ30idF0c",
        embed_url="https://www.youtube.com/embed/0AuQ30idF0c",
        duration_seconds=35,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    ),
    VideoModel(
        video_id="i-NfLrppr9g",
        topic=[MediaCategory.SEVERE_BLEEDING],
        title="Bleeding heavily: First aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=i-NfLrppr9g",
        embed_url="https://www.youtube.com/embed/i-NfLrppr9g",
        duration_seconds=28,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    ),
    VideoModel(
        video_id="IPlazeozEOU",
        topic=[MediaCategory.FRACTURE],
        title="Broken bone: First aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=IPlazeozEOU",
        embed_url="https://www.youtube.com/embed/IPlazeozEOU",
        duration_seconds=32,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    ),
    VideoModel(
        video_id="yFFptA_IWS0",
        topic=[MediaCategory.STROKE],
        title="Stroke: First aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=yFFptA_IWS0",
        embed_url="https://www.youtube.com/embed/yFFptA_IWS0",
        duration_seconds=57,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    ),
    # TWO CPR VIDEOS from British Red Cross
    VideoModel(
        video_id="eeGlb7VfeI4",
        topic=[MediaCategory.CPR],
        title="Unresponsive and not breathing (AED available): First aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=eeGlb7VfeI4",
        embed_url="https://www.youtube.com/embed/eeGlb7VfeI4",
        duration_seconds=77,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    ),
    VideoModel(
        video_id="dlkgjYvHx-U",
        topic=[MediaCategory.CPR],
        title="Unresponsive and not breathing: first aid steps and key action",
        provider="British Red Cross",
        url="https://www.youtube.com/watch?v=dlkgjYvHx-U",
        embed_url="https://www.youtube.com/embed/dlkgjYvHx-U",
        duration_seconds=70,
        verified=True,
        source_name="British Red Cross",
        source_url="https://www.redcross.org.uk/"
    )
]

def get_video_for_category(query: str, category: MediaCategory) -> Optional[VideoModel]:
    eligible_videos = []
    
    # Handle category aliases if necessary
    if category == MediaCategory.ADULT_CHOKING or category == MediaCategory.INFANT_CHOKING:
        detected_category = MediaCategory.CHOKING
    else:
        detected_category = category
        
    for video in VIDEO_CATALOG:
        if is_video_eligible(video, query, detected_category):
            eligible_videos.append(video)
            
    if not eligible_videos:
        return None
        
    # 1. Primary Source: British Red Cross
    for video in eligible_videos:
        if video.provider == "British Red Cross":
            return video
            
    # 2. Fallback Source: FAST Rescue OHS
    for video in eligible_videos:
        if video.provider == "FAST Rescue OHS":
            return video
            
    return None
