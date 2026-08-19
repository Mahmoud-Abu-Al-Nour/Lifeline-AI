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

def test_api_health():
    url = f"{BASE_URL}/health"
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    print("API is healthy.")
    return True

def test_valid_search():
    # Coordinates in Cairo, Egypt where we know hospitals exist
    lat = 30.0444
    lon = 31.2357
    url = f"{BASE_URL}/hospitals/nearby?latitude={lat}&longitude={lon}"
    print(f"GET {url}")
    resp = requests.get(url, timeout=20)
    resp.raise_for_status()
    data = resp.json()
    
    assert isinstance(data, list)
    assert len(data) > 0, "Expected at least one hospital"
    
    for h in data:
        assert h.get("name")
        assert "distance_km" in h
        assert h.get("source") == "OpenStreetMap"
        
    print(f"Found {len(data)} hospitals.")
    
    # Check ordering
    distances = [h["distance_km"] for h in data]
    assert distances == sorted(distances), "Hospitals not sorted by distance"
    
    return True

def test_invalid_coordinates():
    url = f"{BASE_URL}/hospitals/nearby?latitude=95&longitude=31.2357"
    resp = requests.get(url, timeout=10)
    assert resp.status_code == 422, f"Expected 422, got {resp.status_code}"
    print("Invalid coordinates safely rejected.")
    return True

def test_critical_integration():
    # Send critical prompt to check logic
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "Someone is unconscious and not breathing normally."}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is True
    print("Emergency override is true. UI will display Find Nearby Hospital.")
    return True

def test_out_of_scope():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "How do I bake a chocolate cake?"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is False
    print("Out of scope safely triggered. No emergency panel will show.")
    return True

def main():
    print("RUNNING TASK 11 HOSPITAL DISCOVERY TESTS")
    tests = [
        ("TEST 1: API Health", test_api_health),
        ("TEST 2: Valid Search & Ordering", test_valid_search),
        ("TEST 3: Invalid Coordinates", test_invalid_coordinates),
        ("TEST 4: Critical Integration", test_critical_integration),
        ("TEST 5: Out of Scope", test_out_of_scope)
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
