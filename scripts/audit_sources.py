import os
import fitz

RAW_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/raw"

def audit_sources():
    total_pages = 0
    total_words = 0
    source_count = 0
    
    print("--- SOURCE AUDIT ---")
    
    for root, _, files in os.walk(RAW_DIR):
        for file in files:
            if file.endswith(".pdf"):
                source_count += 1
                filepath = os.path.join(root, file)
                doc = fitz.open(filepath)
                pages = len(doc)
                words = 0
                
                for page_num in range(pages):
                    text = doc[page_num].get_text()
                    words += len(text.split())
                
                total_pages += pages
                total_words += words
                
                print(f"SOURCE NAME: {file}")
                print(f"PAGE COUNT: {pages}")
                print(f"WORD COUNT: {words}")
                print("--------------------")

    print(f"SOURCE COUNT: {source_count}")
    print(f"TOTAL PAGES: {total_pages}")
    print(f"TOTAL WORDS: {total_words}")

if __name__ == "__main__":
    audit_sources()
