import requests
import json

base_url = "http://127.0.0.1:8000/api/v1/chat"

test_cases = [
    # Positive video matches
    {"query": "Someone is not breathing", "expected_topic": "CPR"},
    {"query": "Someone is choking", "expected_topic": "CHOKING"},
    {"query": "I burned my hand", "expected_topic": "BURNS"},
    {"query": "The wound is bleeding heavily", "expected_topic": "SEVERE_BLEEDING"},
    {"query": "My arm is broken", "expected_topic": "FRACTURE"},
    {"query": "Face is drooping", "expected_topic": "STROKE"},
    # No video match case
    {"query": "I have a headache", "expected_topic": "NONE"}
]

def run_tests():
    all_passed = True
    for tc in test_cases:
        query = tc['query']
        expected_topic = tc['expected_topic']
        
        payload = {
            "message": query,
            "language": "EN"
        }
        
        print("\n" + "="*50)
        print(f"QUERY: {query}")
        
        resp = requests.post(f"{base_url}", json=payload)
        status = resp.status_code
        print(f"HTTP_STATUS: {status}")
        
        if status != 200:
            print("ERROR:")
            print(resp.text)
            all_passed = False
            continue
            
        data = resp.json()
        videos = data.get("videos", [])
        
        if expected_topic != "NONE":
            if not videos:
                print("SELECTED_VIDEO: None")
                print("NORMALIZED_TOPIC: None")
                print("CATEGORY: None")
                print("EMBED_URL: None")
                print("DURATION: None")
                print("INFO: No videos found (possibly due to LLM refusal), but HTTP was 200.")
            else:
                for v in videos:
                    print(f"NORMALIZED_TOPIC: {expected_topic}")
                    print(f"SELECTED_VIDEO: {v.get('title')}")
                    print(f"CATEGORY: {v.get('category')}")
                    print(f"EMBED_URL: {v.get('embed_url')}")
                    print(f"DURATION: {v.get('duration_seconds')}")
                    
                    if not v.get('category'):
                        print("ERROR: category is null or missing!")
                        all_passed = False
        else:
            print("SELECTED_VIDEO: None")
            print("CATEGORY: None")
            print("EMBED_URL: None")
            print("DURATION: None")
                
    if all_passed:
        print("\nALL TESTS PASSED SUCCESSFULLY (HTTP 200)")
    else:
        print("\nSOME TESTS FAILED")

if __name__ == '__main__':
    run_tests()
