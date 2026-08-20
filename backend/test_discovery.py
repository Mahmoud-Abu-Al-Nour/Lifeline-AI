import os
from app.services.media_catalog import (
    get_video_for_category, MediaCategory, VideoModel, VIDEO_CATALOG, is_video_eligible
)

test_cases = [
    # CPR
    {"query": "Someone is not breathing", "category": MediaCategory.CPR, "lang": "English"},
    {"query": "مش بيتنفس", "category": MediaCategory.CPR, "lang": "Egyptian Arabic"},
    # Choking
    {"query": "Someone is choking", "category": MediaCategory.CHOKING, "lang": "English"},
    {"query": "شخص بيختنق", "category": MediaCategory.CHOKING, "lang": "Egyptian Arabic"},
    # Burns
    {"query": "My hand is burned", "category": MediaCategory.BURNS, "lang": "English"},
    {"query": "إيدي اتحرقت", "category": MediaCategory.BURNS, "lang": "Egyptian Arabic"},
    # Bleeding
    {"query": "Blood is coming out heavily", "category": MediaCategory.SEVERE_BLEEDING, "lang": "English"},
    {"query": "الدم بينزف جامد", "category": MediaCategory.SEVERE_BLEEDING, "lang": "Egyptian Arabic"},
    # Fracture
    {"query": "My arm is broken", "category": MediaCategory.FRACTURE, "lang": "English"},
    {"query": "دراعي اتكسر", "category": MediaCategory.FRACTURE, "lang": "Egyptian Arabic"},
    # Stroke
    {"query": "Face is drooping", "category": MediaCategory.STROKE, "lang": "English"},
    {"query": "وشه مايل", "category": MediaCategory.STROKE, "lang": "Egyptian Arabic"},
]

def run_tests():
    for tc in test_cases:
        query = tc['query']
        category = tc['category']
        lang = tc['lang']
        
        print("\n" + "="*50)
        print(f"query: {query}")
        print(f"normalized_topic: {category.name}")
        
        selected_vid = get_video_for_category(query, category)
        if selected_vid:
            print(f"selected_video: {selected_vid.title}")
            print(f"source: {selected_vid.provider}")
            print(f"duration: {selected_vid.duration_seconds}s")
            print(f"embed_url: {selected_vid.embed_url}")
        else:
            print("selected_video: None")
            print("source: None")
            print("duration: None")
            print("embed_url: None")
            
if __name__ == '__main__':
    run_tests()
