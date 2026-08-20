import os
os.environ["VIDEO_RELEVANCE_THRESHOLD"] = "0.60"

from app.services.media_catalog import (
    get_video_for_category, MediaCategory, VideoModel, VIDEO_CATALOG
)

def run_duration_test():
    print("==================================================")
    print("GLOBAL DURATION MATRIX TEST")
    print("==================================================")
    
    global VIDEO_CATALOG
    
    def test_duration(dur):
        VIDEO_CATALOG.clear()
        v = VideoModel(
            video_id="test",
            category=MediaCategory.ADULT_CHOKING,
            title="Choking first aid steps",
            description="How to help choking",
            provider="British Red Cross",
            url="https://youtube.com/watch?v=test",
            embed_url="https://youtube.com/embed/test",
            duration_seconds=dur,
            views=10000,
            likes=100,
            verified=True,
            source_name="British Red Cross",
            source_url="http://test.com"
        )
        VIDEO_CATALOG.append(v)
        res = get_video_for_category("someone is choking", MediaCategory.ADULT_CHOKING)
        status = "PASS" if res else "FAIL"
        print(f"{dur}s -> {status}")

    for d in [59, 60, 89, 90, 91, 120]:
        test_duration(d)

if __name__ == '__main__':
    run_duration_test()
