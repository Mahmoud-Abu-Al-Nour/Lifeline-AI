import os
import json
import numpy as np

CHUNKS_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed/chunks"

def audit_chunks():
    total_chunks = 0
    chunks_by_source = {}
    word_counts = []
    char_counts = []
    
    for root, _, files in os.walk(CHUNKS_DIR):
        for file in files:
            if file.endswith(".jsonl"):
                filepath = os.path.join(root, file)
                with open(filepath, 'r', encoding='utf-8') as f:
                    for line in f:
                        if not line.strip(): continue
                        chunk = json.loads(line)
                        total_chunks += 1
                        
                        source = chunk.get("source_id", "Unknown")
                        chunks_by_source[source] = chunks_by_source.get(source, 0) + 1
                        
                        text = chunk.get("text", "")
                        words = len(text.split())
                        chars = len(text)
                        
                        word_counts.append(words)
                        char_counts.append(chars)
    
    print("--- CHUNK AUDIT ---")
    print(f"total_chunks: {total_chunks}")
    print("chunks_by_source:")
    for source, count in chunks_by_source.items():
        print(f"  {source}: {count}")
    
    if word_counts:
        print(f"average_words: {np.mean(word_counts):.2f}")
        print(f"median_words: {np.median(word_counts):.2f}")
        print(f"min_words: {np.min(word_counts)}")
        print(f"max_words: {np.max(word_counts)}")
        print(f"average_chars: {np.mean(char_counts):.2f}")
    
    # Overlap statistics is hard to calculate exactly without reconstructing the document,
    # but based on generate_chunks.py logic, overlap is configured to 50 tokens (approx 35-40 words).
    print("overlap_statistics: Overlap configured at 50 tokens (approx 15-20% of 300 token target chunk size) in generate_chunks.py")
    print("chunks_per_source:")
    for source, count in chunks_by_source.items():
        print(f"  {source}: {count}")

if __name__ == "__main__":
    audit_chunks()
