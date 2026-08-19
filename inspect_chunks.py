"""
inspect_chunks.py
Inspect the ifrc_chunks.jsonl file to understand sections and build evaluation dataset.
No Qdrant access needed — works from the source chunk file.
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

print(f"Total chunks loaded: {len(chunks)}")
print()

# Token statistics
token_counts = [c.get('token_count', 0) for c in chunks]
token_counts_nonzero = [t for t in token_counts if t > 0]
sorted_tc = sorted(token_counts_nonzero)
n = len(sorted_tc)

print("=== TOKEN STATISTICS ===")
print(f"  Total chunks: {len(chunks)}")
print(f"  Min tokens:   {min(token_counts_nonzero)}")
print(f"  Max tokens:   {max(token_counts_nonzero)}")
print(f"  Mean tokens:  {statistics.mean(token_counts_nonzero):.1f}")
print(f"  Median tokens:{statistics.median(token_counts_nonzero):.1f}")
print(f"  P25 tokens:   {sorted_tc[int(n*0.25)]}")
print(f"  P75 tokens:   {sorted_tc[int(n*0.75)]}")
print(f"  P95 tokens:   {sorted_tc[int(n*0.95)]}")
print(f"  P99 tokens:   {sorted_tc[int(n*0.99)]}")
print()

# Scope distribution
scope_counter = Counter(c.get('scope', 'unknown') for c in chunks)
print("=== SCOPE DISTRIBUTION ===")
for k, v in scope_counter.most_common():
    print(f"  {k}: {v}")
print()

# Section distribution
section_counter = Counter(c.get('section', '(none)') for c in chunks)
print("=== TOP 60 SECTIONS ===")
for section, count in section_counter.most_common(60):
    print(f"  {count:4d}  {section!r}")
print()

# Clinical scope areas — collect chunks by area
AREA_KEYWORDS = {
    "severe_bleeding": ["severe bleeding", "hemorrhage", "haemorrhage", "bleed"],
    "cpr_resuscitation": ["cpr", "resuscit", "cardiac arrest", "unresponsive and abnormal", "unresponsive and not", "not breathing"],
    "unconscious": ["unresponsive and breathing", "unconscious"],
    "choking_adult": ["choking", "foreign body", "airway obstruction"],
    "burns": ["burns", "burn", "scald"],
    "fracture": ["fracture", "sprain", "strain", "disloc"],
    "shock": ["shock"],
}

area_chunks = defaultdict(list)

for c in chunks:
    section = (c.get('section') or '').lower()
    subsection = (c.get('subsection') or '').lower()
    combined = section + " " + subsection
    
    for area, keywords in AREA_KEYWORDS.items():
        if any(kw in combined for kw in keywords):
            area_chunks[area].append(c)

print("=== CLINICAL AREA CHUNKS ===")
for area, chunk_list in area_chunks.items():
    print(f"\n--- {area.upper()} ({len(chunk_list)} chunks) ---")
    for c in chunk_list[:10]:
        print(f"  chunk_id: {c['chunk_id']}")
        print(f"  page: {c['page']} | section: {c.get('section')!r} | subsection: {c.get('subsection')!r}")
        print(f"  tokens: {c.get('token_count')} | scope: {c.get('scope')}")
        print(f"  preview: {c.get('text','')[:100]!r}")
        print()

# Save structured data for dataset building
output = {area: [
    {
        "chunk_id": c["chunk_id"],
        "page": c["page"],
        "section": c.get("section"),
        "subsection": c.get("subsection"),
        "scope": c.get("scope"),
        "token_count": c.get("token_count"),
        "text_preview": c.get("text", "")[:200],
    }
    for c in chunk_list
] for area, chunk_list in area_chunks.items()}

with open("d:/test-vibe-codeing/Lifeline-AI/area_chunks.json", "w", encoding="utf-8") as f:
    json.dump(output, f, indent=2)

print("\nArea chunks saved to area_chunks.json")
