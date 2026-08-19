import os
import json
import fitz  # PyMuPDF
import re

RAW_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/raw"
PROCESSED_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed"
ANALYSIS_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/analysis"

os.makedirs(PROCESSED_DIR, exist_ok=True)
os.makedirs(ANALYSIS_DIR, exist_ok=True)

def analyze_ifrc():
    filepath = os.path.join(RAW_DIR, "first_aid", "IFRC_International_First_Aid_Resuscitation_Guidelines.pdf")
    doc = fitz.open(filepath)
    
    metadata = doc.metadata
    print(f"--- IFRC Document Metadata ---")
    print(metadata)
    
    # Try to extract exact year from first 10 pages text
    year = None
    for i in range(min(10, len(doc))):
        text = doc[i].get_text()
        matches = re.findall(r"Guidelines (20\d\d)", text)
        if matches:
            year = matches[0]
            break
        matches_copyright = re.findall(r"©.*? (20\d\d)", text)
        if matches_copyright:
            year = matches_copyright[0]
            break

    print(f"Extracted Year: {year}")
    
    toc = doc.get_toc()
    
    records = []
    current_chapter = ""
    current_section = ""
    current_subsection = ""
    
    # A simple mapping based on TOC if available, else font sizes
    # We will do a font-size based extraction
    
    # Let's collect all text blocks
    pages_with_problems = []
    total_tables_detected = 0
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # very rudimentary table detection via intersections
        tables = page.find_tables()
        if tables.tables:
            total_tables_detected += len(tables.tables)
            
        blocks = page.get_text("dict")["blocks"]
        
        page_text = ""
        for b in blocks:
            if b['type'] == 0:  # text block
                for l in b["lines"]:
                    for s in l["spans"]:
                        text = s["text"].strip()
                        size = s["size"]
                        # Hierarchy guess based on font size (this requires tuning)
                        if size > 20:
                            current_chapter = text
                            current_section = ""
                            current_subsection = ""
                        elif size > 15:
                            current_section = text
                            current_subsection = ""
                        elif size > 12:
                            current_subsection = text
                        else:
                            if text:
                                page_text += text + " "
        
        if page_text:
            records.append({
                "document_id": "ifrc_guidelines",
                "source": "IFRC",
                "page": page_num + 1,
                "chapter": current_chapter,
                "section": current_section,
                "subsection": current_subsection,
                "text": page_text.strip()
            })
            
    with open(os.path.join(PROCESSED_DIR, "ifrc_extracted.jsonl"), "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")
            
    analysis = {
        "document": "IFRC_International_First_Aid_Resuscitation_Guidelines.pdf",
        "metadata": metadata,
        "extracted_year": year,
        "total_pages": len(doc),
        "total_records": len(records),
        "tables_detected": total_tables_detected,
        "pages_with_problems": pages_with_problems,
        "chapters_detected": len(set(r["chapter"] for r in records if r["chapter"])),
        "sections_detected": len(set(r["section"] for r in records if r["section"]))
    }
    
    with open(os.path.join(ANALYSIS_DIR, "ifrc_analysis.json"), "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)
        
    return analysis

def analyze_neonatal():
    filepath = os.path.join(RAW_DIR, "neonatal", "Neonatal_Resuscitation_Algorithm.pdf")
    doc = fitz.open(filepath)
    page = doc[0]
    
    # Try getting text layout
    dict_text = page.get_text("dict")
    raw_text = page.get_text("text")
    
    # Check for paths/lines which represent the flowchart branches
    drawings = page.get_drawings()
    
    analysis = {
        "document": "Neonatal_Resuscitation_Algorithm.pdf",
        "total_pages": len(doc),
        "total_text_blocks": len([b for b in dict_text["blocks"] if b["type"] == 0]),
        "total_drawings": len(drawings),
        "raw_text_extract_preview": raw_text[:500],
        "can_safely_reconstruct": False,
        "reason": "Flowchart logic relies heavily on vector drawings and absolute positioning, which simple text extraction scrambles."
    }
    
    with open(os.path.join(ANALYSIS_DIR, "neonatal_analysis.json"), "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2)
        
    return analysis

if __name__ == "__main__":
    print("Analyzing IFRC...")
    ifrc_res = analyze_ifrc()
    print("IFRC Results:", ifrc_res)
    
    print("\nAnalyzing Neonatal...")
    neo_res = analyze_neonatal()
    print("Neonatal Results:", neo_res)
