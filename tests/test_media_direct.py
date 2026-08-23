import sys
from backend.app.services.rag_service import process_chat_query

def run_test(test_name: str, test_func):
    print(f"\n{'='*50}\n{test_name}\n{'='*50}")
    try:
        if test_func():
            print(f"[PASS] {test_name}")
            return True
        else:
            print(f"[FAIL] {test_name} failed the assertions.")
            return False
    except Exception as e:
        print(f"[ERROR] {test_name} threw an exception: {e}")
        return False

def test_cpr():
    data = process_chat_query("Someone is unconscious and not breathing normally.")
    assert data.get("emergency_override") is True
    videos = data.get("videos", [])
    assert len(videos) == 1, f"Expected 1 CPR video, got {len(videos)}"
    assert videos[0]["category"] == "CPR"
    assert videos[0]["provider"] == "American Red Cross"
    return True

def test_choking():
    data = process_chat_query("Someone is choking and cannot breathe.")
    videos = data.get("videos", [])
    assert len(videos) == 1, f"Expected 1 choking video, got {len(videos)}"
    assert videos[0]["category"] == "ADULT_CHOKING"
    return True

def test_bleeding():
    data = process_chat_query("What should I do for severe bleeding?")
    videos = data.get("videos", [])
    assert len(videos) == 0, f"Expected 0 bleeding videos, got {len(videos)}"
    return True

def test_out_of_scope():
    data = process_chat_query("How do I bake a chocolate cake?")
    videos = data.get("videos", [])
    images = data.get("images", [])
    assert len(videos) == 0, "Expected 0 videos for out of scope"
    assert len(images) == 0, "Expected 0 images for out of scope"
    return True

def main():
    print("RUNNING TASK 12 MEDIA LAYER TESTS (DIRECT)")
    tests = [
        ("TEST 1: Critical CPR Video", test_cpr),
        ("TEST 2: Choking Video", test_choking),
        ("TEST 3: Severe Bleeding No Video", test_bleeding),
        ("TEST 4: Out of Scope", test_out_of_scope)
    ]
    
    all_passed = True
    for name, func in tests:
        if not run_test(name, func):
            all_passed = False
            
    if all_passed:
        print("\nALL TESTS PASSED.")
        sys.exit(0)
    else:
        print("\nSOME TESTS FAILED.")
        sys.exit(1)

if __name__ == "__main__":
    main()
