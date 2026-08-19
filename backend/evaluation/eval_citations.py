import json
import os
import sys
import time

# Ensure we can import from app
backend_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.append(backend_dir)

import urllib.request
import urllib.error

EVAL_DATASET_PATH = os.path.join(backend_dir, "evaluation", "eval_dataset.json")
EVAL_ENDPOINT = "http://localhost:8000/api/v1/internal/eval_retrieve"
CHAT_ENDPOINT = "http://localhost:8000/api/v1/chat/"

def query_eval_endpoint(query: str, limit: int = 10):
    body = json.dumps({"query": query, "k": limit}).encode("utf-8")
    req = urllib.request.Request(
        EVAL_ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read())
            return data.get("chunks", [])
    except Exception as e:
        print(f"Error querying eval endpoint: {e}")
        return None

def query_chat_endpoint(query: str):
    body = json.dumps({"message": query}).encode("utf-8")
    req = urllib.request.Request(
        CHAT_ENDPOINT,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST"
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read())

def is_chunk_relevant(chunk: dict, item: dict) -> tuple[bool, str]:
    """Returns (is_relevant, failure_reason)"""
    expected_section = item.get("expected_section", "")
    expected_pages = set(item.get("expected_pages", []))
    
    chunk_page = chunk.get("page")
    chunk_section = chunk.get("section", "")
    
    # 1. Match section
    if expected_section and chunk_section:
        if chunk_section.lower() == expected_section.lower():
            return True, "Correct citation"
            
    # 2. Match page
    if chunk_page is not None and chunk_page in expected_pages:
        if expected_section and chunk_section.lower() != expected_section.lower():
            return True, "Correct page but wrong section"
        return True, "Correct citation"
        
    return False, "Citation does not support claim"

def run_citation_evaluation():
    print("=" * 70)
    print("LIFELINE AI — CITATION ACCURACY EVALUATION")
    print("=" * 70)

    with open(EVAL_DATASET_PATH, "r", encoding="utf-8") as f:
        dataset = json.load(f)
        
    in_scope = [d for d in dataset if d["scope"] == "IN_SCOPE"]
    
    # We will sample 15 items to keep evaluation time reasonable (Gemini calls take 2-3s each)
    sample_size = min(15, len(in_scope))
    test_items = in_scope[:sample_size]
    
    print(f"Evaluating {sample_size} IN_SCOPE items...")
    
    total_claims = 0
    total_cited_claims = 0
    correctly_supported_claims = 0
    incorrectly_cited_claims = 0
    missing_citations = 0
    invalid_evidence_ids = 0
    
    for i, item in enumerate(test_items):
        print(f"[{i+1:02d}/{sample_size}] {item['id']} — {item['question'][:50]}...")
        
        # Get chunks to resolve metadata
        chunks = query_eval_endpoint(item["question"], 10)
        chunk_map = {c["chunk_id"]: c for c in (chunks or [])}
        
        try:
            # Hit the chat endpoint
            result = query_chat_endpoint(item["question"])
            claims = result.get("claims", [])
        except Exception as e:
            print(f"  -> FAILED chat endpoint: {str(e)}")
            continue
            
        print(f"  -> Generated {len(claims)} claims.")
        total_claims += len(claims)
        
        for claim in claims:
            evidence_ids = claim.get("evidence_ids", [])
            
            if not evidence_ids:
                print(f"     [MISSING] Claim: {claim.get('text', '')[:40]}...")
                missing_citations += 1
                continue
                
            total_cited_claims += 1
            
            # Check if all cited evidence_ids support the claim
            claim_is_correct = False
            for eid in evidence_ids:
                if eid not in chunk_map:
                    print(f"     [INVALID_ID] ID '{eid}' not in retrieved context")
                    invalid_evidence_ids += 1
                    continue
                    
                chunk = chunk_map[eid]
                is_rel, reason = is_chunk_relevant(chunk, item)
                
                if is_rel:
                    claim_is_correct = True
                    break # As long as one cited evidence supports it, we count it as correctly supported
                else:
                    print(f"     [INCORRECT] Reason: {reason} | Cited Section: {chunk.get('section')}")
                    
            if claim_is_correct:
                correctly_supported_claims += 1
            else:
                incorrectly_cited_claims += 1

    print("=" * 70)
    print("CITATION ACCURACY RESULTS")
    print("=" * 70)
    print(f"Total claims generated:    {total_claims}")
    print(f"Total cited claims:        {total_cited_claims}")
    print(f"Correctly supported:       {correctly_supported_claims}")
    print(f"Incorrectly cited:         {incorrectly_cited_claims}")
    print(f"Missing citations:         {missing_citations}")
    print(f"Invalid evidence IDs:      {invalid_evidence_ids}")
    
    if total_cited_claims > 0:
        accuracy = (correctly_supported_claims / total_cited_claims) * 100
        print(f"\nCITATION ACCURACY = {accuracy:.1f}%")
    else:
        print("\nCITATION ACCURACY = Not applicable — no citations were produced.")
    print("=" * 70)

if __name__ == "__main__":
    run_citation_evaluation()
