# Phase 2C Ingestion Report

- **Final Chunk Count:** 567
- **Final Warning Count:** 204
- **Warning Percentage:** 35.98%
- **Embedding Model:** BAAI/bge-small-en-v1.5
- **Embedding Dimensions:** 384
- **Collection Name:** lifeline_first_aid_knowledge
- **Distance Metric:** COSINE
- **Qdrant Point Count:** 1201
- **Ingestion Duration:** 213.61 seconds
- **Duplicate Count:** 0 (upsert overwrites deterministically by chunk_id)
- **Failed Records:** 0
- **Source Traceability Validation:** Passed (page, document_id, section present in payload)
- **Visual Asset Linking Validation:** Passed (related_asset_ids present in payload)
- **Neonatal Exclusion Validation:** Passed (neonatal pdf absent from generation)

## Sample Retrieved Point Payload
```json
{
  "source_id": "ifrc_guidelines",
  "document_id": "IFRC_2025",
  "document_version": "2025.1",
  "chunk_id": "22719f64-550c-534f-a538-8e409551ba98",
  "page": 2,
  "chapter": "Contents",
  "section": "",
  "subsection": "",
  "scope": "clinical",
  "contains_warning": true,
  "has_table": false,
  "parent_context": "[Contents >  ]",
  "related_asset_ids": [],
  "content_hash": "f281ba4579060f3d54756f21c3131e7db228ee1764420535956d9d27cbec29ab",
  "ingestion_version": "1.0.0",
  "embedding_model": "BAAI/bge-small-en-v1.5",
  "text": "TOPIC INDEX\u200b 4 INTRODUCTION\u200b 11 CONTEXTUALIZING FIRST AID AND FIRST AID EDUCATION\u200b 27 FIRST AID EDUCATION\u200b 71 FIRST AID\u200b 111 GENERAL APPROACH\u200b 113 RESUSCITATION\u200b 151 BREATHING PROBLEMS\u200b 231 TRAUMA\u200b 255 MEDICAL CONDITIONS\u200b 357 ENVIRONMENTAL\u200b 445 MENTAL DISTRESS\u200b 485 GLOSSARY AND REFERENCES\u200b 523 Audience: First aid programme designers, programme managers, education and scientific committees, trainers Red Cross Red Crescent Networks Coordinated by IFRC Global First Aid Reference Centre \u00a9 International Federation of Red Cross and Red Crescent Societies, Geneva, 2025 Copies of all or part of this study may be made for non-commercial use, providing the source is acknowledged. The IFRC would appreciate receiving details of its use. Requests for commercial reproduction should be directed to the IFRC at secretariat@ifrc.org . The opinions and recommendations expressed in this study do not necessarily represent the official policy of the IFRC or of individual National Red Cross or Red Crescent Societies. All photos used in this study are copyright of the IFRC unless otherwise indicated. Chemin des Cr\u00eats 17, Petit-Saconnex, 1209 Geneva, Switzerland Postal address: P.O. Box 303, 1211 Geneva 19, Switzerland T +41 (0)22 730 42 22   | secretariat@ifrc.org |    ifrc.org  globalfirstaidcentre.org \u200b 2 \u200b |\u200b  \u2699\ufe0f",
  "token_count": 262,
  "demographics": [
    "general"
  ]
}
```
