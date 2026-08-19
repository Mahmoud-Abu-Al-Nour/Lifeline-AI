import json
import urllib.request
import statistics

def is_relevant(chunk: dict, item: dict) -> bool:
    if item["scope"] == "OUT_OF_SCOPE":
        return False
    expected_section = item.get("expected_section") or ""
    expected_pages = set(item.get("expected_pages", []))
    chunk_section = (chunk.get("section") or "").strip()
    chunk_page = chunk.get("page")
    if expected_section and chunk_section:
        if chunk_section.lower() == expected_section.lower():
            return True
    if chunk_page is not None and chunk_page in expected_pages:
        return True
    return False

def query(q, k=5):
    body = json.dumps({"query": q, "k": k}).encode("utf-8")
    req = urllib.request.Request("http://localhost:8000/api/v1/internal/eval_retrieve", data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read()).get("chunks", [])
    except Exception as e:
        return []

with open("backend/evaluation/eval_dataset.json") as f:
    dataset = json.load(f)

in_scope = [d for d in dataset if d["scope"] == "IN_SCOPE"]
out_scope = [d for d in dataset if d["scope"] == "OUT_OF_SCOPE"]

thresholds = [0.0, 0.65, 0.70, 0.75, 0.80]

results = {t: {"relevant_retained": 0, "total_retained": 0, "in_scope_rejected": 0, "out_scope_rejected": 0} for t in thresholds}

print("Evaluating IN_SCOPE...")
for item in in_scope:
    chunks = query(item["question"], k=5)
    for t in thresholds:
        retained = [c for c in chunks if c["score"] >= t]
        if not retained:
            results[t]["in_scope_rejected"] += 1
        results[t]["total_retained"] += len(retained)
        results[t]["relevant_retained"] += sum(1 for c in retained if is_relevant(c, item))

print("Evaluating OUT_OF_SCOPE...")
for item in out_scope:
    chunks = query(item["question"], k=5)
    for t in thresholds:
        retained = [c for c in chunks if c["score"] >= t]
        if not retained:
            results[t]["out_scope_rejected"] += 1

print("\n--- Threshold Analysis (Top K=5) ---")
for t in thresholds:
    r = results[t]
    print(f"Threshold {t:.2f}:")
    print(f"  Relevant chunks retained: {r['relevant_retained']} / {results[0.0]['relevant_retained']}")
    print(f"  Total chunks retained: {r['total_retained']} / {results[0.0]['total_retained']}")
    print(f"  IN_SCOPE queries fully rejected: {r['in_scope_rejected']} / {len(in_scope)}")
    print(f"  OUT_OF_SCOPE queries fully rejected: {r['out_scope_rejected']} / {len(out_scope)}")
