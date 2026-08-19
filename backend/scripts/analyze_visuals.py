import pymupdf
import os
import json

RAW_PDF_PATH = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/raw/first_aid/IFRC_International_First_Aid_Resuscitation_Guidelines.pdf"
ASSETS_DIR = "d:/test-vibe-codeing/Lifeline-AI/knowledge_base/processed/assets"
os.makedirs(ASSETS_DIR, exist_ok=True)

def analyze_visuals():
    print("Loading PDF...")
    doc = pymupdf.open(RAW_PDF_PATH)
    
    total_images = 0
    assets = []
    
    # We will sample pages to find images. We don't need to extract everything right now, just analyze.
    for page_num in range(len(doc)):
        page = doc.load_page(page_num)
        images = page.get_images(full=True)
        
        for img_index, img in enumerate(images):
            total_images += 1
            xref = img[0]
            base_image = doc.extract_image(xref)
            image_ext = base_image["ext"]
            width = base_image["width"]
            height = base_image["height"]
            
            # Simple heuristic classification
            # Small icons / decorative are usually tiny
            if width < 100 or height < 100:
                asset_type = "decorative/icon"
                relevant = False
            else:
                asset_type = "illustration/diagram/photo"
                relevant = True
                
            # Attempt to find bounding box if possible (to get nearby text)
            # fitz get_images doesn't easily give rect without get_image_rects
            rects = page.get_image_rects(xref)
            context_text = ""
            if rects:
                rect = rects[0]
                # expand rect to find nearby text (caption)
                expanded = pymupdf.Rect(max(0, rect.x0 - 50), max(0, rect.y0 - 50), rect.x1 + 50, rect.y1 + 50)
                context_text = page.get_textbox(expanded).replace('\n', ' ').strip()
                
            assets.append({
                "image_id": f"img_p{page_num+1}_{img_index+1}",
                "page": page_num + 1,
                "type": asset_type,
                "width": width,
                "height": height,
                "context": context_text[:200] + "..." if len(context_text) > 200 else context_text,
                "relevant": relevant
            })
            
    print(f"Total visual assets detected: {total_images}")
    
    # Write analysis results
    stats = {
        "total_assets": total_images,
        "decorative": sum(1 for a in assets if not a["relevant"]),
        "potentially_relevant": sum(1 for a in assets if a["relevant"]),
    }
    
    with open(os.path.join(ASSETS_DIR, "visual_analysis.json"), "w") as f:
        json.dump({"stats": stats, "assets": assets}, f, indent=2)

if __name__ == "__main__":
    analyze_visuals()
