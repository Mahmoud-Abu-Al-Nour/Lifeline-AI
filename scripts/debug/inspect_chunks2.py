"""
inspect_chunks2.py — writes JSON output only, no print of non-ASCII
"""
import json
from collections import Counter, defaultdict
import statistics

CHUNKS_FILE = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed/chunks/ifrc_chunks.jsonl"

chunks = []
with open(CHUNKS_FILE, 'r', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line:
            chunks.append(json.loads(line))

token_counts = [c.get('token_count', 0) for c in chunks if c.get('token_count', 0) > 0]
sorted_tc = sorted(token_counts)
n = len(sorted_tc)

stats = {
    "total_chunks": len(chunks),
    "min_tokens": min(token_counts),
    "max_tokens": max(token_counts),
    "mean_tokens": round(statistics.mean(token_counts), 1),
    "median_tokens": float(statistics.median(token_counts)),
    "p25_tokens": sorted_tc[int(n*0.25)],
    "p75_tokens": sorted_tc[int(n*0.75)],
    "p95_tokens": sorted_tc[int(n*0.95)],
    "p99_tokens": sorted_tc[int(n*0.99)],
    "scope": dict(Counter(c.get('scope','') for c in chunks)),
    "sections_top60": dict(Counter(c.get('section','') for c in chunks).most_common(60)),
}

# Clinical area collection
AREA_KEYWORDS = {
    "severe_bleeding": ["severe bleeding", "hemorrhage", "haemorrhage"],
    "cpr_resuscitation": ["unresponsive and abnormal breathing", "abnormal breathing"],
    "unconscious_normal": ["unresponsive and breathing normally"],
    "choking": ["choking"],
    "burns": ["burns", "burn"],
    "fractures": ["fractures, sprains and strains", "fracture"],
    "shock": ["shock"],
    "spinal_injury": ["spinal injury"],
    "drowning": ["drowning"],
    "infant_cpr": ["unresponsive and abnormal breathing (baby and child)"],
}

area_chunks = defaultdict(list)
for c in chunks:
    section = (c.get('section') or '').lower()
    subsection = (c.get('subsection') or '').lower()
    combined = section + " " + subsection
    
    for area, keywords in AREA_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            area_chunks[area].append({
                "chunk_id": c["chunk_id"],
                "page": c["page"],
                "section": c.get("section",""),
                "subsection": c.get("subsection",""),
                "scope": c.get("scope",""),
                "contains_warning": c.get("contains_warning", False),
                "token_count": c.get("token_count",0),
                "text_preview": c.get("text","")[:300],
            })

output = {
    "stats": stats,
    "area_chunks": {k: v for k, v in area_chunks.items()},
}

with open("d:/test-vibe-codeing/Lifeline-AI/area_chunks.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2, ensure_ascii=False)

print("Done. Written to area_chunks.json")
print(f"Total chunks: {len(chunks)}")
print(f"Areas found: {', '.join(f'{k}:{len(v)}' for k,v in area_chunks.items())}")
for k, v in stats['scope'].items():
    print(f"  scope {k}: {v}")
