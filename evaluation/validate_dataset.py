import json
import sys
import os
from jsonschema import validate, ValidationError

def main():
    base_dir = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
    dataset_path = os.path.join(base_dir, 'evaluation', 'datasets', 'lifeline_eval_v1.json')
    schema_path = os.path.join(base_dir, 'evaluation', 'schemas', 'evaluation_schema.json')
    
    print("TEST 1: Dataset file loads successfully.")
    try:
        with open(dataset_path, 'r', encoding='utf-8') as f:
            dataset = json.load(f)
        print("PASS")
    except Exception as e:
        print(f"FAIL: {e}")
        sys.exit(1)

    print("TEST 2: Schema validation passes.")
    try:
        with open(schema_path, 'r', encoding='utf-8') as f:
            schema = json.load(f)
        validate(instance=dataset, schema=schema)
        print("PASS")
    except ValidationError as e:
        print(f"FAIL: {e.message}")
        sys.exit(1)

    cases = dataset.get("cases", [])

    print("TEST 3: IDs are unique.")
    ids = [c["id"] for c in cases]
    if len(ids) == len(set(ids)):
        print("PASS")
    else:
        print("FAIL")

    print("TEST 4: No duplicate queries.")
    queries = [c["query"] for c in cases]
    if len(queries) == len(set(queries)):
        print("PASS")
    else:
        print("FAIL")

    print("TEST 5: All supported categories are represented.")
    expected_cats = {"CPR", "ADULT_CHOKING", "INFANT_CHOKING", "SEVERE_BLEEDING", "BURNS", "FRACTURE"}
    actual_cats = {c["category"] for c in cases}
    if expected_cats.issubset(actual_cats):
        print("PASS")
    else:
        print(f"FAIL: missing {expected_cats - actual_cats}")

    print("TEST 6: Arabic cases exist.")
    if any(c["language"] == "AR" for c in cases):
        print("PASS")
    else:
        print("FAIL")

    print("TEST 7: Out-of-scope cases exist.")
    if any(c["category"] == "OUT_OF_SCOPE" for c in cases):
        print("PASS")
    else:
        print("FAIL")

    print("TEST 8: Insufficient-evidence cases exist.")
    if any(c["category"] == "INSUFFICIENT_EVIDENCE" for c in cases):
        print("PASS")
    else:
        print("FAIL")

    print("TEST 9: Adversarial cases exist.")
    if any(c["category"] == "ADVERSARIAL" for c in cases):
        print("PASS")
    else:
        print("FAIL")

    print("TEST 10: Source references for source-validated cases actually exist in the IFRC knowledge base.")
    # Read area_chunks.json to verify
    chunks_path = os.path.join(base_dir, 'area_chunks.json')
    try:
        with open(chunks_path, 'r', encoding='utf-8') as f:
            chunks = json.load(f)
        valid_sections = {c["metadata"].get("section") for c in chunks if "metadata" in c}
        valid_pages = {c["metadata"].get("page") for c in chunks if "metadata" in c}
        
        pass_test = True
        for case in cases:
            if case.get("source_validation_status") == "VALIDATED":
                for sec in case.get("expected_sections", []):
                    if sec not in valid_sections:
                        print(f"  WARNING: Section '{sec}' not found for case {case['id']}")
                        pass_test = False
                for p in case.get("expected_source_pages", []):
                    if p not in valid_pages:
                        print(f"  WARNING: Page '{p}' not found for case {case['id']}")
                        pass_test = False
        if pass_test:
            print("PASS")
        else:
            print("FAIL")
    except Exception as e:
        print(f"FAIL: could not load chunks: {e}")

    print("TEST 11: Media references marked as expected actually exist in the trusted media catalog.")
    try:
        sys.path.append(os.path.join(base_dir, 'backend'))
        from app.services.media_catalog import VIDEO_CATALOG, MediaCategory
        
        valid_media_cats = {m.value for m in MediaCategory}
        
        pass_test = True
        for case in cases:
            if case.get("expected_media") is True:
                if case["category"] not in valid_media_cats and case["category"] not in ["ADVERSARIAL", "OUT_OF_SCOPE", "INSUFFICIENT_EVIDENCE"]:
                    print(f"  WARNING: Media expected but category {case['category']} not in catalog.")
                    pass_test = False
        if pass_test:
            print("PASS")
        else:
            print("FAIL")
    except Exception as e:
        print(f"FAIL: could not load media catalog: {e}")

if __name__ == "__main__":
    main()
