"""
inspect_collection.py
Inspect the Qdrant collection: count, payload structure, section distribution,
token statistics from chunk metadata.
"""
import sys
sys.path.insert(0, 'd:/test-vibe-codeing/Lifeline-AI/backend')

from qdrant_client import QdrantClient
import json
from collections import Counter

QDRANT_PATH = "d:/test-vibe-codeing/Lifeline-AI/backend/qdrant_data"
COLLECTION_NAME = "lifeline_first_aid_knowledge"

client = QdrantClient(path=QDRANT_PATH)

# Collection info
info = client.get_collection(COLLECTION_NAME)
print(f"Collection: {COLLECTION_NAME}")
print(f"Points count: {info.points_count}")
print(f"Vector size: {info.config.params.vectors.size}")
print(f"Distance: {info.config.params.vectors.distance}")
print()

# Scroll all points to inspect
all_points = []
offset = None
while True:
    batch, offset = client.scroll(
        collection_name=COLLECTION_NAME,
        limit=200,
        offset=offset,
        with_payload=True,
        with_vectors=False,
    )
    all_points.extend(batch)
    if offset is None:
        break

print(f"Total points fetched: {len(all_points)}")
print()

# Section distribution
section_counter = Counter()
scope_counter = Counter()
token_counts = []
pages_with_data = set()

# Relevant section keywords for our clinical scope
CLINICAL_SECTIONS = {
    "bleeding": [],
    "cpr": [],
    "choking": [],
    "burns": [],
    "fracture": [],
}

for p in all_points:
    payload = p.payload
    section = (payload.get("section") or "").lower()
    subsection = (payload.get("subsection") or "").lower()
    scope = payload.get("scope", "")
    token_count = payload.get("token_count", 0)
    page = payload.get("page")
    chunk_id = payload.get("chunk_id", str(p.id))
    
    section_counter[payload.get("section", "(none)")] += 1
    scope_counter[scope] += 1
    token_counts.append(token_count)
    if page:
        pages_with_data.add(page)
    
    # Classify into clinical areas
    combined = section + " " + subsection
    if any(k in combined for k in ["bleed", "hemorrhage", "haemorrhage"]):
        CLINICAL_SECTIONS["bleeding"].append({
            "chunk_id": chunk_id,
            "page": page,
            "section": payload.get("section"),
            "subsection": payload.get("subsection"),
            "text_preview": payload.get("text", "")[:120],
        })
    if any(k in combined for k in ["cpr", "resuscit", "cardiac arrest", "unresponsive", "unconscious", "abnormal breath"]):
        CLINICAL_SECTIONS["cpr"].append({
            "chunk_id": chunk_id,
            "page": page,
            "section": payload.get("section"),
            "subsection": payload.get("subsection"),
            "text_preview": payload.get("text", "")[:120],
        })
    if any(k in combined for k in ["chok"]):
        CLINICAL_SECTIONS["choking"].append({
            "chunk_id": chunk_id,
            "page": page,
            "section": payload.get("section"),
            "subsection": payload.get("subsection"),
            "text_preview": payload.get("text", "")[:120],
        })
    if any(k in combined for k in ["burn", "scald"]):
        CLINICAL_SECTIONS["burns"].append({
            "chunk_id": chunk_id,
            "page": page,
            "section": payload.get("section"),
            "subsection": payload.get("subsection"),
            "text_preview": payload.get("text", "")[:120],
        })
    if any(k in combined for k in ["fracture", "sprain", "strain", "broken bone", "disloc"]):
        CLINICAL_SECTIONS["fracture"].append({
            "chunk_id": chunk_id,
            "page": page,
            "section": payload.get("section"),
            "subsection": payload.get("subsection"),
            "text_preview": payload.get("text", "")[:120],
        })

print("=== SCOPE DISTRIBUTION ===")
for k, v in scope_counter.most_common():
    print(f"  {k}: {v}")

print()
print("=== TOKEN STATISTICS ===")
if token_counts:
    import statistics
    token_counts_sorted = sorted(token_counts)
    print(f"  Total chunks: {len(token_counts)}")
    print(f"  Min tokens: {min(token_counts)}")
    print(f"  Max tokens: {max(token_counts)}")
    print(f"  Mean tokens: {statistics.mean(token_counts):.1f}")
    print(f"  Median tokens: {statistics.median(token_counts):.1f}")
    n = len(token_counts_sorted)
    p25 = token_counts_sorted[int(n*0.25)]
    p75 = token_counts_sorted[int(n*0.75)]
    p95 = token_counts_sorted[int(n*0.95)]
    print(f"  P25 tokens: {p25}")
    print(f"  P75 tokens: {p75}")
    print(f"  P95 tokens: {p95}")
    print(f"  Chunks with 0 tokens recorded: {sum(1 for t in token_counts if t == 0)}")

print()
print("=== TOP 50 SECTIONS ===")
for section, count in section_counter.most_common(50):
    print(f"  {count:4d}  {section}")

print()
print("=== CLINICAL SECTIONS FOUND ===")
for category, chunks in CLINICAL_SECTIONS.items():
    print(f"\n--- {category.upper()} ({len(chunks)} chunks) ---")
    for c in chunks[:5]:
        print(f"  chunk_id: {c['chunk_id']}")
        print(f"  page: {c['page']} | section: {c['section']} | subsection: {c['subsection']}")
        print(f"  preview: {c['text_preview']!r}")
        print()

# Save full clinical sections data for evaluation dataset building
with open("d:/test-vibe-codeing/Lifeline-AI/backend/evaluation_scratch.json", "w") as f:
    json.dump(CLINICAL_SECTIONS, f, indent=2)
print("Full clinical sections saved to evaluation_scratch.json")
