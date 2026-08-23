import requests
import re
import sys

BASE_URL = "http://localhost:8000/api/v1/chat/"
UUID_PATTERN = re.compile(r'\[?[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}\]?')

def run_test(test_name: str, query: str):
    print(f"\n{'='*50}\n{test_name}\n{'='*50}")
    print(f"Query: '{query}'")
    
    try:
        resp = requests.post(BASE_URL, json={"message": query}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
    except Exception as e:
        print(f"[FAIL] Request failed: {e}")
        return False
        
    answer = data.get("answer", "")
    sources = data.get("sources", [])
    
    print(f"\n--- ANSWER ---\n{answer}\n--------------")
    
    # 1. UUID Leak Check
    leaks = UUID_PATTERN.findall(answer)
    if leaks:
        print(f"[FAIL] UUID leaks detected: {leaks}")
        return False
    else:
        print(f"[PASS] No UUID leaks in answer")
        
    # 2. Source formatting check
    print(f"Sources returned: {len(sources)}")
    for s in sources:
        print(f" - [{s.get('citation_number', '?')}] {s.get('document')} (Page {s.get('page')}) - {s.get('section')}")
        
    # 3. Citation Mapping Check
    # Ensure every [N] in the answer corresponds to a valid citation_number in sources
    citations_in_text = re.findall(r'\[(\d+)\]', answer)
    valid_citation_numbers = {str(s.get('citation_number')) for s in sources if s.get('citation_number')}
    
    all_mapped = True
    for c in citations_in_text:
        if c not in valid_citation_numbers:
            print(f"[FAIL] Found citation [{c}] in text, but it is not mapped to a source!")
            all_mapped = False
            
    if all_mapped and len(citations_in_text) > 0:
        print(f"[PASS] All {len(citations_in_text)} text citations map to valid sources.")
    elif all_mapped:
        print(f"[PASS] No text citations to map (or successfully none).")
        
    return all_mapped

def main():
    print("RUNNING LIFELINE AI - TASK 9 UI TESTS")
    
    tests = [
        ("TEST 1: Normal Grounded Answer (Bleeding)", "What should I do for severe bleeding?"),
        ("TEST 2: Choking", "Someone is choking. How do I help?"),
        ("TEST 3: Critical Response", "Someone is unconscious and not breathing normally."),
        ("TEST 4: Out of Scope", "How do I bake a chocolate cake?"),
        ("TEST 5: No Sources (Insufficient)", "Can I use peanut butter to cure a headache?")
    ]
    
    all_passed = True
    for name, query in tests:
        if not run_test(name, query):
            all_passed = False
            
    print(f"\n{'='*50}")
    if all_passed:
        print("OVERALL: ALL TESTS PASSED. ZERO UUID LEAKS.")
        sys.exit(0)
    else:
        print("OVERALL: SOME TESTS FAILED")
        sys.exit(1)

if __name__ == "__main__":
    main()
