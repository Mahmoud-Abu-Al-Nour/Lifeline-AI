import json
import re
import random
from collections import Counter

filepath = 'd:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed/chunks/ifrc_chunks.jsonl'
warning_pattern = re.compile(r'(?i)\b(?:do not|do not attempt|never|avoid|should not|contraindicated|caution|danger|risk)\b|\*\*')

with open(filepath, 'r', encoding='utf-8') as f:
    chunks = [json.loads(line) for line in f]

total = len(chunks)
warning_chunks = [c for c in chunks if c.get('contains_warning')]
non_warning = total - len(warning_chunks)
percent = (len(warning_chunks) / total) * 100

print(f"Total: {total}, Warnings: {len(warning_chunks)}, Non-Warning: {non_warning}, Percent: {percent:.2f}%")

triggers = Counter()
for c in warning_chunks:
    text = c.get('text', '')
    matches = warning_pattern.findall(text)
    for m in matches:
        triggers[m.lower() if m != '**' else m] += 1

print("\nTriggers:")
for k, v in triggers.most_common():
    print(f"{k}: {v}")

random.seed(123)
samples = random.sample(warning_chunks, 20)

with open('d:/test-vibe-codeing/Lifeline-AI/scratch/warning_samples.txt', 'w', encoding='utf-8') as f:
    for i, s in enumerate(samples):
        text = s.get('text', '')
        matches = warning_pattern.findall(text)
        f.write(f"--- Sample {i+1} ---\n")
        f.write(f"chunk_id: {s.get('chunk_id')}\n")
        f.write(f"page: {s.get('page')}\n")
        f.write(f"chapter: {s.get('chapter')}\n")
        f.write(f"section: {s.get('section')}\n")
        f.write(f"subsection: {s.get('subsection')}\n")
        f.write(f"triggers: {list(set(m.lower() if m != '**' else m for m in matches))}\n")
        f.write(f"text: {text}\n\n")
