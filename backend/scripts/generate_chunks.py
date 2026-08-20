import os
import json
import re
import uuid
import hashlib
import numpy as np
from transformers import AutoTokenizer

PROCESSED_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed"
CHUNKS_DIR = os.path.join(PROCESSED_DIR, "chunks")
ASSETS_DIR = os.path.join(PROCESSED_DIR, "assets")
os.makedirs(CHUNKS_DIR, exist_ok=True)

print("Loading BAAI/bge-small-en-v1.5 tokenizer...")
tokenizer = AutoTokenizer.from_pretrained("BAAI/bge-small-en-v1.5")

TARGET_TOKENS = 550
HARD_MAX_TOKENS = 650
MIN_TOKENS = 15
OVERLAP_TOKENS = 100

# Load visual assets to map them
assets_map = {}
if os.path.exists(os.path.join(ASSETS_DIR, "visual_analysis.json")):
    with open(os.path.join(ASSETS_DIR, "visual_analysis.json"), 'r') as f:
        analysis = json.load(f)
        for a in analysis.get('assets', []):
            if a.get('relevant'):
                page = a.get('page')
                if page not in assets_map:
                    assets_map[page] = []
                assets_map[page].append(a.get('image_id'))

def get_tokens(text):
    return tokenizer.encode(text, add_special_tokens=False)

def get_text_from_tokens(tokens):
    return tokenizer.decode(tokens, skip_special_tokens=True)

def clean_text(text):
    text = re.sub(r'FIRST AID\s*\|\s*\d+', '', text)
    text = re.sub(r'International first aid, resuscitation and education guidelines 2025', '', text)
    text = re.sub(r'\|\s*\d+', '', text)
    return text.strip()

def determine_scope(record):
    chap = str(record.get('chapter', '')).upper()
    sec = str(record.get('section', '')).upper()
    if 'REFERENCES' in sec or 'REFERENCES' in chap:
        return 'references'
    if 'GLOSSARY' in chap or 'GLOSSARY' in sec:
        return 'glossary'
    if 'EDUCATION' in sec or 'EDUCATION' in chap:
        return 'education'
    return 'clinical'

def split_tokens(tokens, max_len, overlap):
    chunks = []
    i = 0
    while i < len(tokens):
        end = min(i + max_len, len(tokens))
        chunks.append(tokens[i:end])
        if end == len(tokens):
            break
        i += max_len - overlap
    return chunks

def extract_chunks(record):
    raw_text = record.get('text', '')
    cleaned = clean_text(raw_text)
    
    tokens = get_tokens(cleaned)
    if len(tokens) < MIN_TOKENS:
        return []
        
    scope = determine_scope(record)
    if scope == 'references':
        return []
        
    # narrowed warning pattern
    contains_warning = bool(re.search(r'(?i)\b(?:do not|do not attempt|should not|never|avoid|contraindicated|caution)\b', cleaned))
    has_table = bool(re.search(r'(?i)\btable\b', cleaned))
    
    chunks_text = []
    if len(tokens) <= HARD_MAX_TOKENS:
        chunks_text = [cleaned]
    else:
        paragraphs = cleaned.split('\n')
        current_p_text = ""
        current_p_tokens = []
        for p in paragraphs:
            p_tokens = get_tokens(p)
            if len(current_p_tokens) + len(p_tokens) <= TARGET_TOKENS:
                current_p_text += p + "\n"
                current_p_tokens.extend(p_tokens)
            else:
                if current_p_text:
                    chunks_text.append(current_p_text.strip())
                if len(p_tokens) > HARD_MAX_TOKENS:
                    split_t = split_tokens(p_tokens, HARD_MAX_TOKENS, OVERLAP_TOKENS)
                    for t in split_t:
                        chunks_text.append(get_text_from_tokens(t).strip())
                    current_p_text = ""
                    current_p_tokens = []
                else:
                    current_p_text = p + "\n"
                    current_p_tokens = p_tokens
        if current_p_text:
            chunks_text.append(current_p_text.strip())

    results = []
    page = record.get('page')
    chap = record.get('chapter', '')
    sec = record.get('section', '')
    subsec = record.get('subsection', '')
    
    related_assets = assets_map.get(page, [])
    
    for c_text in chunks_text:
        c_tokens = get_tokens(c_text)
        if len(c_tokens) < MIN_TOKENS:
            continue
            
        content_hash = hashlib.sha256(c_text.encode('utf-8')).hexdigest()
        # Deterministic UUID based on content hash
        namespace = uuid.UUID('6ba7b810-9dad-11d1-80b4-00c04fd430c8')
        chunk_id = str(uuid.uuid5(namespace, content_hash))
        
        parent_context = f"[{chap} > {sec} > {subsec}]".replace(" >  >", " > ").strip(" > ")
        
        results.append({
            "source_id": "ifrc_guidelines",
            "document_id": "IFRC_2025",
            "document_version": "2025.1",
            "chunk_id": chunk_id,
            "page": page,
            "chapter": chap,
            "section": sec,
            "subsection": subsec,
            "scope": scope,
            "contains_warning": contains_warning,
            "has_table": has_table,
            "parent_context": parent_context,
            "related_asset_ids": related_assets,
            "content_hash": content_hash,
            "ingestion_version": "1.0.0",
            "embedding_model": "BAAI/bge-small-en-v1.5",
            "text": c_text,
            "token_count": len(c_tokens)
        })
        
    return results

def main():
    print("Reading extracted records...")
    filepath = os.path.join(PROCESSED_DIR, "ifrc_extracted.jsonl")
    
    with open(filepath, 'r', encoding='utf-8') as f:
        records = [json.loads(line) for line in f]
        
    all_chunks = []
    excluded_refs = 0
    problematic = 0
    
    print("Chunking records...")
    for r in records:
        if determine_scope(r) == 'references':
            excluded_refs += 1
            continue
        chunks = extract_chunks(r)
        if not chunks and len(get_tokens(clean_text(r.get('text', '')))) < MIN_TOKENS:
            problematic += 1
        all_chunks.extend(chunks)
        
    out_path = os.path.join(CHUNKS_DIR, "ifrc_chunks.jsonl")
    with open(out_path, 'w', encoding='utf-8') as f:
        for c in all_chunks:
            f.write(json.dumps(c) + "\n")
            
    token_counts = [c['token_count'] for c in all_chunks]
    stats = {
        "total_chunks": len(all_chunks),
        "warning_chunks": sum(1 for c in all_chunks if c['contains_warning']),
        "warning_percentage": sum(1 for c in all_chunks if c['contains_warning']) / len(all_chunks) * 100 if all_chunks else 0,
        "clinical_chunks": sum(1 for c in all_chunks if c['scope'] == 'clinical'),
        "education_chunks": sum(1 for c in all_chunks if c['scope'] == 'education'),
        "glossary_chunks": sum(1 for c in all_chunks if c['scope'] == 'glossary'),
        "excluded_refs": excluded_refs,
        "table_chunks": sum(1 for c in all_chunks if c['has_table']),
        "visual_linked_chunks": sum(1 for c in all_chunks if len(c['related_asset_ids']) > 0),
        "min_tokens": int(np.min(token_counts)),
        "median_tokens": int(np.median(token_counts)),
        "mean_tokens": float(np.mean(token_counts)),
        "p95_tokens": int(np.percentile(token_counts, 95)),
        "p99_tokens": int(np.percentile(token_counts, 99)),
        "max_tokens": int(np.max(token_counts)),
        "chunks_over_480": sum(1 for t in token_counts if t > HARD_MAX_TOKENS),
        "chunks_over_512": sum(1 for t in token_counts if t > 512),
        "problematic_records": problematic
    }
    
    with open(os.path.join(CHUNKS_DIR, "stats.json"), 'w') as f:
        json.dump(stats, f, indent=2)
        
    print("Done. Stats saved to stats.json")
    print(json.dumps(stats, indent=2))

if __name__ == "__main__":
    main()
