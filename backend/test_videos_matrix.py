import os
os.environ["VIDEO_RELEVANCE_THRESHOLD"] = "0.60"

from app.services.media_catalog import (
    get_video_for_category, MediaCategory, VideoModel, VIDEO_CATALOG, calculate_relevance_score
)

def run_test_matrix():
    print("==================================================")
    print("VIDEO SYSTEM MATRIX TEST")
    print("==================================================")
    
    # We will temporarily modify VIDEO_CATALOG for tests
    global VIDEO_CATALOG
    original_catalog = list(VIDEO_CATALOG)
    
    def add_video(**kwargs):
        v = VideoModel(
            video_id=kwargs.get("video_id", "test"),
            category=kwargs.get("category", MediaCategory.ADULT_CHOKING),
            title=kwargs.get("title", ""),
            description=kwargs.get("description", ""),
            provider=kwargs.get("provider", "British Red Cross"),
            url="https://youtube.com/watch?v=test",
            embed_url="https://youtube.com/embed/test",
            duration_seconds=kwargs.get("duration_seconds", 30),
            views=kwargs.get("views", 100),
            likes=kwargs.get("likes", 10),
            verified=kwargs.get("verified", True),
            source_name=kwargs.get("provider", "British Red Cross"),
            source_url="http://test.com"
        )
        VIDEO_CATALOG.append(v)
        return v
        
    def reset_catalog():
        VIDEO_CATALOG.clear()

    # A) British Red Cross relevant video <=59 sec → PASS
    reset_catalog()
    add_video(title="Choking first aid steps", description="How to help choking", duration_seconds=45)
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"A) BRC relevant <=59s -> {'PASS' if res else 'FAIL'}")

    # B) British Red Cross relevant video >59 sec → FAIL
    reset_catalog()
    add_video(title="Choking first aid steps", description="How to help choking", duration_seconds=90)
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"B) BRC relevant >59s -> {'PASS (NO VIDEO)' if not res else 'FAIL'}")

    # C) British Red Cross irrelevant video with huge views → FAIL
    reset_catalog()
    add_video(title="Funny vlog", description="Not related", views=10000000, likes=500000)
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"C) BRC irrelevant huge views -> {'PASS (NO VIDEO)' if not res else 'FAIL'}")

    # D) British Red Cross unavailable video → FAIL
    reset_catalog()
    add_video(title="Choking first aid", description="Help choking", duration_seconds=30, verified=False)
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"D) BRC unavailable (unverified) -> {'PASS (NO VIDEO)' if not res else 'FAIL'}")

    # E) No eligible British Red Cross video + eligible FAST Rescue OHS video → FALLBACK PASS
    reset_catalog()
    add_video(provider="British Red Cross", title="Choking first aid", duration_seconds=90)
    add_video(provider="FAST Rescue OHS", title="Choking first aid", description="how to help choking", duration_seconds=45)
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"E) BRC >59s, FAST Rescue <=59s -> {'PASS' if (res and res.provider == 'FAST Rescue OHS') else 'FAIL'}")

    # F) Neither source has eligible video → NO VIDEO
    reset_catalog()
    add_video(provider="British Red Cross", title="Choking first aid", duration_seconds=90)
    add_video(provider="FAST Rescue OHS", title="Choking first aid", duration_seconds=90)
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"F) Neither eligible -> {'PASS (NO VIDEO)' if not res else 'FAIL'}")

    # G) Relevant title but irrelevant description → score reduced / reject if below threshold
    reset_catalog()
    v = add_video(title="Choking first aid steps", description="Just some random text nothing related to emergency", views=1)
    score = calculate_relevance_score(v, "someone is choking")
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"G) Relevant title, irrelevant desc -> Score: {score:.2f}, Selected: {res is not None}")

    # H) Weak title but highly relevant description → may pass if final score >= threshold
    reset_catalog()
    v = add_video(title="Video 123", description="choking first aid emergency steps back blows abdominal thrusts", views=1000)
    score = calculate_relevance_score(v, "someone is choking")
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"H) Weak title, highly relevant desc -> Score: {score:.2f}, Selected: {res is not None}")

    # I) Popular irrelevant video -> never selected (Content quality signal - negative word "prank")
    reset_catalog()
    v = add_video(title="Choking prank reaction", description="funny", views=5000000)
    score = calculate_relevance_score(v, "someone is choking")
    res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
    print(f"I) Popular irrelevant (prank) -> Score: {score:.2f}, Selected: {res is not None}")

if __name__ == '__main__':
    run_test_matrix()
