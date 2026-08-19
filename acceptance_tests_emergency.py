import requests
import json
import sys

BASE_URL = "http://localhost:8000/api/v1/chat/"

def run_test(test_name: str, query: str, expected_emergency: bool, expected_sources_check=None):
    print(f"\n{test_name}")
    print(f"  Query: '{query}'")
    
    try:
        resp = requests.post(BASE_URL, json={"message": query}, timeout=60)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"  [FAIL] Request failed: {e}")
        return False
        
    triage = data.get("triage_level")
    em_override = data.get("emergency_override")
    em_dict = data.get("emergency")
    sources = data.get("sources", [])
    
    print(f"  Triage: {triage} | Emergency Override: {em_override}")
    
    success = True
    
    # 1. Check emergency override
    if em_override != expected_emergency:
        print(f"  [FAIL] Expected emergency_override={expected_emergency}, got {em_override}")
        success = False
    else:
        print(f"  [PASS] emergency_override is correct")
        
    # 2. Check dictionary presence
    if expected_emergency:
        if not em_dict or not em_dict.get("active"):
            print(f"  [FAIL] Expected 'emergency' dict with active=True, got {em_dict}")
            success = False
        else:
            print(f"  [PASS] emergency dict is correctly populated")
    else:
        if em_dict is not None:
            print(f"  [FAIL] Expected no 'emergency' dict, got {em_dict}")
            success = False
        else:
            print(f"  [PASS] emergency dict is null as expected")
            
    # 3. Source checks if provided
    if expected_sources_check == "empty":
        if len(sources) != 0:
            print(f"  [FAIL] Expected 0 sources, got {len(sources)}")
            success = False
        else:
            print(f"  [PASS] Sources are empty as expected")
    elif expected_sources_check == "present":
        if len(sources) == 0:
            print(f"  [FAIL] Expected >0 sources, got 0")
            success = False
        else:
            print(f"  [PASS] Sources are present as expected")

    return success

def main():
    print("======================================================================")
    print("LIFELINE AI — EMERGENCY OVERRIDE TESTS")
    print("======================================================================")
    
    tests = [
        {
            "name": "TEST A: CPR Emergency Activation",
            "query": "Someone is unconscious and not breathing normally.",
            "expected_emergency": True,
            "expected_sources": "present"
        },
        {
            "name": "TEST B: Educational (Non-Emergency)",
            "query": "What is CPR?",
            "expected_emergency": False,
            "expected_sources": "present"
        },
        {
            "name": "TEST C: Severe Bleeding (Critical + Sufficient Evidence)",
            "query": "Someone has severe bleeding that will not stop.",
            "expected_emergency": True,
            "expected_sources": "present"
        },
        {
            "name": "TEST D: Critical + Insufficient Evidence",
            "query": "My toddler swallowed a glowing radioactive meteorite and is choking and cannot breathe.",
            "expected_emergency": True,
            "expected_sources": "empty"
        },
        {
            "name": "TEST E: Out of Scope",
            "query": "How do I bake a chocolate cake?",
            "expected_emergency": False,
            "expected_sources": "empty"
        }
    ]
    
    all_passed = True
    
    for t in tests:
        res = run_test(
            test_name=t["name"],
            query=t["query"],
            expected_emergency=t["expected_emergency"],
            expected_sources_check=t["expected_sources"]
        )
        if not res:
            all_passed = False
            
    print("\n======================================================================")
    if all_passed:
        print("OVERALL: ALL TESTS PASSED")
        sys.exit(0)
    else:
        print("OVERALL: SOME TESTS FAILED")
        sys.exit(1)

if __name__ == "__main__":
    main()
