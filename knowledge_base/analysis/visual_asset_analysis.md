# Visual Asset Analysis Report

## 1. Overview and Statistics

A systematic scan of the authoritative `IFRC_International_First_Aid_Resuscitation_Guidelines.pdf` was performed using PyMuPDF to detect embedded visual assets, extract their bounding boxes, and infer their relevance and context.

- **Total visual assets detected:** 30
- **Number of potentially medical/relevant assets:** 25
- **Number of decorative/non-relevant assets:** 5 (e.g., social media icons, logos on page 594).
- **Number of tables:** 0 detected as embedded images (IFRC tables are primarily native text/vector constructs, which were handled during the text extraction phase).
- **Number of diagrams/flowcharts/illustrations:** ~4 direct medical instructional illustrations (e.g., page 403 physical counterpressure techniques). The remainder of the 25 are large chapter header graphics (e.g., "TRAUMA", "ENVIRONMENTAL").
- **Pages containing highly relevant medical visuals:** Page 403 (Syncope/Fainting counterpressure maneuvers), Page 74 (Education diagrams), Page 25 (Chain of survival domain diagram).

## 2. Extraction Limitations

- Many "images" in the PDF are actually full-page graphic chapter dividers (e.g., "MEDICAL CONDITIONS", "TRAUMA") rather than clinical diagrams.
- The IFRC tables are not embedded as flat images, meaning PyMuPDF's `get_images()` does not capture them. They must be parsed via text block analysis or markdown conversion (which is handled in the text extraction pipeline).
- We **did not** perform visual semantic interpretation (e.g., using Vision LLMs to transcribe diagrams), as this risks hallucinating medical meaning.
- Bounding box context extraction occasionally captures decorative text or partial captions due to layout constraints.

## 3. Recommended Strategies

### Image Storage Strategy
- Store extracted images locally in `knowledge_base/processed/assets/images/`.
- Name them using a deterministic ID: `{document_id}_p{page_number}_img{index}.png`.

### Metadata Schema
```json
{
  "image_id": "ifrc_2025_p403_img1",
  "document_id": "IFRC_2025",
  "page": 403,
  "chapter": "MEDICAL CONDITIONS",
  "section": "Fainting",
  "type": "medical_illustration",
  "caption": "Lower-body counterpressure...",
  "relevant_for_display": true,
  "linked_chunk_ids": ["uuid-of-fainting-chunk-1"]
}
```

### Linking Strategy (Images to Text Chunks)
1. Do **not** create image embeddings or a multimodal vector space.
2. Link images to text chunks **deterministically by Page Number and Section**.
3. If the Triage Engine retrieves a text chunk from Page 403, it checks the Asset Registry for any `relevant_for_display == true` images on Page 403.
4. If found, the image path is appended to the LLM's context or the UI payload, allowing the frontend to render the visual instruction alongside the text.

---

## 4. Representative Visual Assets (Real Data from IFRC PDF)

### Asset 1: Medical Illustration (Highly Relevant)
- **image_id:** img_p403_1
- **page:** 403
- **type:** illustration/diagram/photo
- **section:** Fainting (Syncope)
- **caption/context:** "Lower-body counterpressure... Squatting... Leg tension..."
- **relevance:** Highly Relevant. Visualizes physical maneuvers to prevent fainting.
- **related chunk:** Any text chunk on page 403 regarding physical counterpressure.

### Asset 2: Medical Illustration (Highly Relevant)
- **image_id:** img_p403_2
- **page:** 403
- **type:** illustration/diagram/photo
- **section:** Fainting (Syncope)
- **caption/context:** "Arm tension... Ad mu..."
- **relevance:** Highly Relevant. Second part of the counterpressure maneuvers.
- **related chunk:** Any text chunk on page 403.

### Asset 3: Education Diagram (Relevant)
- **image_id:** img_p74_1
- **page:** 74
- **type:** illustration/diagram/photo
- **section:** Education
- **caption/context:** "Assessment of first aid curricula should ensure that each domain is accounted for..."
- **relevance:** Relevant for education context.
- **related chunk:** Chunks on page 74 discussing education evaluation.

### Asset 4: Chain of Survival Domains (Relevant)
- **image_id:** img_p25_1
- **page:** 25
- **type:** illustration/diagram/photo
- **section:** Introduction / General
- **caption/context:** "mains represent the most effective actions to prevent, recognize or treat an illness or inju..."
- **relevance:** Relevant context showing the Chain of Survival.
- **related chunk:** Chunks on page 25.

### Asset 5: Chapter Header (Low Relevance)
- **image_id:** img_p255_1
- **page:** 255
- **type:** illustration/diagram/photo
- **section:** TRAUMA
- **caption/context:** "TRAUMA"
- **relevance:** Low. It is merely a large cover image for the chapter.
- **related chunk:** None required.

### Asset 6: Chapter Header (Low Relevance)
- **image_id:** img_p445_1
- **page:** 445
- **type:** illustration/diagram/photo
- **section:** ENVIRONMENTAL
- **caption/context:** "ENVIRONMENTAL"
- **relevance:** Low.
- **related chunk:** None required.

### Asset 7: Decorative Icon (Not Relevant)
- **image_id:** img_p594_2
- **page:** 594
- **type:** decorative/icon
- **section:** Back Cover / Contact
- **caption/context:** "first.aid@... Global First Aid Reference Centre"
- **relevance:** Not Relevant.
- **related chunk:** None.

### Asset 8: Decorative Icon (Not Relevant)
- **image_id:** img_p594_3
- **page:** 594
- **type:** decorative/icon
- **section:** Back Cover
- **caption/context:** Social media or web icon.
- **relevance:** Not Relevant.
- **related chunk:** None.

### Asset 9: Chapter Header (Low Relevance)
- **image_id:** img_p357_1
- **page:** 357
- **type:** illustration/diagram/photo
- **section:** MEDICAL CONDITIONS
- **caption/context:** "MEDICAL CONDITIONS"
- **relevance:** Low.
- **related chunk:** None.

### Asset 10: Chapter Header (Low Relevance)
- **image_id:** img_p151_1
- **page:** 151
- **type:** illustration/diagram/photo
- **section:** RESUSCITATION
- **caption/context:** "RESUSCITATION"
- **relevance:** Low.
- **related chunk:** None.
