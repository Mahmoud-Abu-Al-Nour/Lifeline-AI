import requests
import sys

BASE_URL = "http://localhost:8000/api/v1"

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
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "Someone is unconscious and not breathing normally."}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is True
    videos = data.get("videos", [])
    assert len(videos) == 1, "Expected 1 CPR video"
    assert videos[0]["category"] == "CPR"
    assert videos[0]["provider"] == "American Red Cross"
    return True

def test_choking():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "Someone is choking and cannot breathe."}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    
    videos = data.get("videos", [])
    assert len(videos) == 1, "Expected 1 choking video"
    assert videos[0]["category"] == "ADULT_CHOKING"
    return True

def test_bleeding():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "What should I do for severe bleeding?"}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    
    videos = data.get("videos", [])
    assert len(videos) == 0, "Did not configure a severe bleeding video yet, should be empty"
    return True

def test_out_of_scope():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "How do I bake a chocolate cake?"}, timeout=15)
    resp.raise_for_status()
    data = resp.json()
    
    videos = data.get("videos", [])
    images = data.get("images", [])
    assert len(videos) == 0, "Expected 0 videos for out of scope"
    assert len(images) == 0, "Expected 0 images for out of scope"
    return True

def main():
    print("RUNNING TASK 12 MEDIA LAYER TESTS")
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
