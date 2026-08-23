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

def test_emergency_contact_api():
    url = f"{BASE_URL}/emergency-contacts?country=EG"
    print(f"GET {url}")
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    data = resp.json()
    
    assert data["country_code"] == "EG"
    assert data["source_name"] == "Egyptian Ministry of Communications and Information Technology"
    
    contacts = data["contacts"]
    assert len(contacts) == 4
    
    ambulance = next(c for c in contacts if c["service_type"] == "AMBULANCE")
    assert ambulance["phone_number"] == "123"
    print(f"Ambulance: {ambulance['phone_number']}")
    
    return True

def test_critical_cpr():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "Someone is unconscious and not breathing normally."}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is True, "Expected emergency override to be TRUE"
    print("Emergency Override is TRUE.")
    return True

def test_severe_bleeding():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "Someone has severe bleeding that will not stop."}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is True
    print("Emergency Override is TRUE. The frontend will show contacts.")
    
    assert len(data.get("sources", [])) > 0, "Expected sources for severe bleeding"
    print(f"Standard medical answer preserved with {len(data['sources'])} sources.")
    return True

def test_non_critical():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "What is CPR?"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is False
    print("Emergency Override is FALSE.")
    return True

def test_out_of_scope():
    resp = requests.post(f"{BASE_URL}/chat/", json={"message": "How do I bake a chocolate cake?"}, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    
    assert data.get("emergency_override") is False
    assert len(data.get("sources", [])) == 0
    print("Out of scope refusal safely triggered.")
    return True

def main():
    print("RUNNING TASK 10 EMERGENCY NUMBERS API TESTS")
    tests = [
        ("TEST 1: Emergency Contacts API (EG)", test_emergency_contact_api),
        ("TEST 2: Critical CPR", test_critical_cpr),
        ("TEST 3: Severe Bleeding", test_severe_bleeding),
        ("TEST 4: Non-critical", test_non_critical),
        ("TEST 5: Out of scope", test_out_of_scope)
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
