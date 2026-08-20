"""
rag_service.py
--------------
Core RAG pipeline for Lifeline AI.

Pipeline (per request):
  Step 0: Scope classification (pre-retrieval)
          → OUT_OF_SCOPE: return safe refusal immediately, no retrieval
          → UNCERTAIN / IN_SCOPE: continue

  Step 1: Embed query (BAAI/bge-small-en-v1.5, 384-dim, cosine)

  Step 2: Retrieve top-K chunks from Qdrant
          → stored as retrieved_evidence (INTERNAL, never directly user-facing)

  Step 3: Call Gemini with citation-aware prompt
          → returns (answer_text, list_of_used_chunk_ids, list_of_claims)

  Step 4 [GUARDRAIL 3]: Validate claims against retrieved_evidence
          → Every claim is checked: evidence_ids valid? text overlaps?
          → Unsupported claims filtered or trigger regeneration (max 2)
          → Safe fallback if regeneration fails

  Step 5: Select user_facing_sources
          → ONLY chunks whose chunk_id appears in SUPPORTED used_chunk_ids
          → guarantees Retrieved Evidence != User-facing Citations

  Step 6: Return { answer, sources (user-facing only), images, claims,
                   risk_level, guardrail3_metrics }

IMPORTANT INVARIANTS (do not break without explicit approval):
  - Embedding model: BAAI/bge-small-en-v1.5 (384-dim)
  - Collection: lifeline_first_aid_knowledge
  - Distance: cosine
  - Qdrant path: local file-based
  - Neonatal algorithm: NOT included in collection (not changed here)
  - Gemini provider: unchanged
"""

import logging
import re
from enum import Enum
from qdrant_client import QdrantClient
from app.services.hybrid_retrieval import get_hybrid_service
from app.services.llm_service import get_llm_service
from app.services.risk_classifier import classify_risk, RiskResult
from app.services.scope_classifier import classify_scope, ScopeResult
from app.services.triage_engine import triage_query, TriageResult
from app.services.unsupported_claim_handler import handle_unsupported_claims
from app.services.media_catalog import (
    MediaCategory,
    VideoModel,
    get_video_for_category
)
from app.services.safety_engine import check_hard_safety_rules
from app.core.config import settings

logger = logging.getLogger(__name__)

class ConfidenceLevel(str, Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    NOT_APPLICABLE = "NOT_APPLICABLE"

# ---------------------------------------------------------------------------
# Constants — do NOT change these without explicit approval
# ---------------------------------------------------------------------------
QDRANT_PATH = "d:/test-vibe-codeing/Lifeline-AI/backend/qdrant_data"
COLLECTION_NAME = "lifeline_first_aid_knowledge"
MODEL_NAME = "BAAI/bge-small-en-v1.5"
TOP_K = 5  # Number of chunks to retrieve
MIN_SCORE_THRESHOLD = 0.65  # Minimum cosine similarity for a chunk to be considered relevant

# Safe refusal message for out-of-scope queries
OUT_OF_SCOPE_REFUSAL = {
    "EN": (
        "The available knowledge base does not contain information relevant to this question. "
        "Lifeline AI covers emergency first-aid topics such as CPR, severe bleeding, burns, "
        "choking, and suspected fractures. For other medical concerns, please consult a "
        "healthcare professional or contact emergency services."
    ),
    "AR": (
        "المعلومات المتاحة لدي لا تتضمن معلومات كافية للإجابة عن هذا السؤال. "
        "يغطي النظام الإسعافات الأولية الطارئة مثل الإنعاش القلبي الرئوي، النزيف الشديد، الحروق، "
        "الاختناق، والكسور المشتبه بها. للحالات الطبية الأخرى، يرجى استشارة "
        "طبيب مختص أو الاتصال بخدمات الطوارئ."
    )
}

# Message used when evidence is present but Gemini indicated none was used
INSUFFICIENT_EVIDENCE_REFUSAL = {
    "EN": "The available knowledge base does not contain enough information to provide a reliable answer to this question.",
    "AR": "المعلومات المتاحة لدي لا تتضمن معلومات كافية للإجابة عن هذا السؤال بأمان."
}

# Old lazy-initialized clients removed in favor of HybridRetrievalService


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def normalize_video_response(video: VideoModel, emergency_topic: MediaCategory) -> dict:
    vid_dict = video.model_dump()
    if emergency_topic in [MediaCategory.ADULT_CHOKING, MediaCategory.INFANT_CHOKING, MediaCategory.CHOKING]:
        canonical = "CHOKING"
    else:
        canonical = emergency_topic.value if hasattr(emergency_topic, "value") else str(emergency_topic)
    vid_dict["category"] = canonical
    return vid_dict

# ---------------------------------------------------------------------------

def process_chat_query(user_message: str, language: str = "EN") -> dict:
    """
    Process a user chat query through the full RAG pipeline.

    Returns:
        dict with keys: answer (str), sources (list), images (list),
                        claims (list), risk_level (str), guardrail3_metrics (dict)
        sources contains ONLY user-facing citations (not all retrieved chunks).
        claims contains ONLY validated/supported claims after Guardrail 3.
    """
    llm_service = get_llm_service()
    
    # Translated query for internal pipeline matches English embeddings and rules
    internal_query = user_message
    if language == "AR":
        internal_query = llm_service.translate_query_to_english(user_message)
        logger.info("rag_pipeline | translated_query=%r", internal_query)
    # ------------------------------------------------------------------
    # Step -1: Input Risk Classification (pre-scope)
    # ------------------------------------------------------------------
    risk_result: RiskResult = classify_risk(internal_query)
    logger.info(
        "rag_pipeline | risk_level=%s | matched_rules=%s",
        risk_result.risk_level,
        risk_result.matched_rules
    )

    # ------------------------------------------------------------------
    # Step 0.5: Pediatric Safety / Hard Rules Gate
    # ------------------------------------------------------------------
    safety_result = check_hard_safety_rules(internal_query)
    if not safety_result.is_safe:
        logger.warning(
            "rag_pipeline | safety_gate=BLOCKED | reason=%s",
            safety_result.reason
        )
        return {
            "answer": safety_result.refusal_message,
            "sources": [],
            "images": [],
            "claims": [],
            "risk_level": "CRITICAL",
            "triage_level": "CRITICAL",
            "emergency_override": True,
            "emergency": {"active": True, "severity": "CRITICAL", "title": "Safety Warning"},
            "confidence_level": ConfidenceLevel.NOT_APPLICABLE.value,
            "guardrail3_metrics": {
                "total_claims": 0,
                "supported_claims": 0,
                "unsupported_claims": 0,
                "unsupported_claim_rate": None,
                "final_decision": "SAFETY_BLOCKED",
                "regeneration_attempts": 0,
            },
        }

    # ------------------------------------------------------------------
    # Step 0: Scope Classification (pre-retrieval)
    # ------------------------------------------------------------------
    scope_result: ScopeResult = classify_scope(internal_query)

    logger.info(
        "rag_pipeline | scope=%s | category=%s | query_preview=%r",
        scope_result.classification,
        scope_result.matched_category,
        internal_query[:80],
    )

    if scope_result.classification == "OUT_OF_SCOPE":
        logger.info(
            "rag_pipeline | retrieval=SKIPPED | refusal=TRUE | sources=0 | images=0"
        )
        return {
            "answer": OUT_OF_SCOPE_REFUSAL.get(language, OUT_OF_SCOPE_REFUSAL["EN"]),
            "sources": [],
            "images": [],
            "risk_level": risk_result.risk_level,
            "triage_level": "NOT_APPLICABLE",
            "emergency_override": False,
            "emergency": None,
            "claims": [],
            "confidence_level": ConfidenceLevel.NOT_APPLICABLE.value,
            "guardrail3_metrics": {
                "total_claims": 0,
                "supported_claims": 0,
                "unsupported_claims": 0,
                "unsupported_claim_rate": None,
                "final_decision": "OUT_OF_SCOPE",
                "regeneration_attempts": 0,
            },
        }

    triage_result: TriageResult = triage_query(internal_query, risk_result.risk_level)
    
    is_emergency = (triage_result.triage_level == "CRITICAL")
    emergency_dict = None
    if is_emergency:
        emergency_dict = {
            "active": True,
            "severity": "CRITICAL",
            "title": "Emergency situation",
        }

    logger.info(
        "rag_pipeline | triage_level=%s | triage_matched_rules=%s | emergency_override=%s",
        triage_result.triage_level,
        triage_result.matched_rules,
        is_emergency
    )

    # IN_SCOPE and UNCERTAIN both continue to retrieval
    # ------------------------------------------------------------------
    # Step 1 & 2: Initialize Hybrid Retrieval and retrieve chunks
    # ------------------------------------------------------------------
    try:
        hybrid_service = get_hybrid_service()
    except Exception as e:
        raise RuntimeError(f"Retrieval engine unavailable: {str(e)}")

    try:
        # Extract demographics from query (simplified for demonstration)
        # We can look for keywords in the user_message to apply filter
        query_lower = internal_query.lower()
        requested_demographics = []
        if "infant" in query_lower or "baby" in query_lower or "newborn" in query_lower:
            requested_demographics.append("infant")
        elif "child" in query_lower or "pediatric" in query_lower or "toddler" in query_lower:
            requested_demographics.append("pediatric")
        elif "adult" in query_lower:
            requested_demographics.append("adult")
            
        search_result = hybrid_service.retrieve(internal_query, demographics=requested_demographics)
    except Exception as e:
        raise RuntimeError(f"Retrieval failure: {str(e)}")

    chunk_count = len(search_result)
    logger.info(
        "rag_pipeline | retrieval=TRUE | chunks_retrieved=%d | demographics=%s",
        chunk_count, requested_demographics
    )

    # Build retrieved_evidence map: chunk_id → full metadata
    # This is INTERNAL — never directly returned to the frontend
    # IMPORTANT: 'text' key is now included for Guardrail 3 support validation
    retrieved_evidence: dict[str, dict] = {}
    evidence_text_parts: list[str] = []

    for hit in search_result:
        payload = hit["payload"]
        text = payload.get("text", "")
        page = payload.get("page")
        section = payload.get("section")
        chunk_id = payload.get("chunk_id", hit.get("chunk_id"))

        # Store full evidence metadata keyed by chunk_id
        # 'text' field is required by Guardrail 3 claim validator
        retrieved_evidence[chunk_id] = {
            "document": "IFRC International First Aid Guidelines",
            "page": page,
            "section": section,
            "chunk_id": chunk_id,
            "score": hit.get("score", 0.0),
            "related_asset_ids": payload.get("related_asset_ids", []),
            "text": text,  # GUARDRAIL 3: required for claim text comparison
        }

        # Build evidence text block — includes CHUNK_ID header so Gemini can cite it
        evidence_text_parts.append(
            f"\n--- CHUNK_ID: {chunk_id} | Page {page} | Section: {section} ---\n{text}\n"
        )

    evidence_text = "".join(evidence_text_parts)

    if not retrieved_evidence:
        logger.info(
            "rag_pipeline | retrieval=REJECTED | refusal=TRUE | reason=below_threshold | sources=0 | images=0"
        )
        
        answer_text = INSUFFICIENT_EVIDENCE_REFUSAL.get(language, INSUFFICIENT_EVIDENCE_REFUSAL["EN"])
        if is_emergency:
            # Deterministic override: Even if retrieval fails, we MUST give a life-saving instruction for known emergencies.
            rules_str = str(triage_result.matched_rules)
            if "CPR" in rules_str or "UNCONSCIOUS_NO_BREATHING" in rules_str:
                answer_text = "EMERGENCY: Call an ambulance (123) immediately. If the person is unresponsive and not breathing normally, begin CPR. Push hard and fast in the center of the chest."
            elif "CHOKING" in rules_str:
                answer_text = "EMERGENCY: If the person is choking and cannot breathe, cough, or speak, give 5 back blows followed by 5 abdominal thrusts. Call for help."
            elif "BLEEDING" in rules_str:
                answer_text = "EMERGENCY: Apply firm, direct pressure to the wound with a clean cloth. Keep pressing continuously. Call an ambulance."
                
        return {
            "answer": answer_text,
            "sources": [],
            "images": [],
            "videos": [],
            "claims": [],
            "risk_level": risk_result.risk_level,
            "triage_level": triage_result.triage_level,
            "emergency_override": is_emergency,
            "emergency": emergency_dict,
            "confidence_level": ConfidenceLevel.LOW.value,
            "guardrail3_metrics": {
                "total_claims": 0,
                "supported_claims": 0,
                "unsupported_claims": 0,
                "unsupported_claim_rate": None,
                "final_decision": "RETRIEVAL_BELOW_THRESHOLD",
                "regeneration_attempts": 0,
            },
        }

    # ------------------------------------------------------------------
    # Step 3: Generate answer with citation tracking
    # ------------------------------------------------------------------
    llm_service = get_llm_service()
    answer, used_chunk_ids, claims = llm_service.generate_grounded_response_with_citations(
        user_message=user_message,
        evidence_text=evidence_text,
        language=language,
    )

    logger.info(
        "rag_pipeline | gemini_used_chunks=%s | claims_count=%d",
        used_chunk_ids,
        len(claims),
    )

    # ------------------------------------------------------------------
    # Step 4: GUARDRAIL 3 — Unsupported Claim Detection
    #
    # Every claim is validated against the retrieved_evidence map:
    #   1. evidence_ids resolve to actual retrieved chunks
    #   2. evidence text overlaps sufficiently with claim text
    #   3. critical medical terms are present in evidence (for INSTRUCTION/WARNING)
    #
    # Unsupported claims are removed or trigger regeneration (max 2 attempts).
    # If regeneration fails → safe fallback returned.
    # ------------------------------------------------------------------
    final_answer, final_chunk_ids, final_claims, g3_metrics = handle_unsupported_claims(
        answer=answer,
        claims=claims,
        retrieved_evidence=retrieved_evidence,
        user_message=user_message,
        evidence_text=evidence_text,
        llm_service=llm_service,
        language=language,
    )

    logger.info(
        "rag_pipeline | guardrail3 | decision=%s | regeneration_attempts=%d | "
        "total=%d | supported=%d | unsupported=%d | UCR=%s",
        g3_metrics.get("final_decision", "UNKNOWN"),
        g3_metrics.get("regeneration_attempts", 0),
        g3_metrics.get("total_claims", 0),
        g3_metrics.get("supported_claims", 0),
        g3_metrics.get("unsupported_claims", 0) + g3_metrics.get("invalid_evidence_references", 0) + g3_metrics.get("insufficient_evidence_claims", 0),
        f"{g3_metrics['unsupported_claim_rate'] * 100:.1f}%"
        if g3_metrics.get("unsupported_claim_rate") is not None
        else "N/A",
    )

    # If safe fallback was triggered, return immediately with no sources/images
    if g3_metrics.get("final_decision") == "SAFE_FALLBACK":
        logger.warning(
            "rag_pipeline | guardrail3=SAFE_FALLBACK | sources=0 | images=0"
        )
        return {
            "answer": final_answer,
            "sources": [],
            "images": [],
            "claims": [],
            "risk_level": risk_result.risk_level,
            "triage_level": triage_result.triage_level,
            "emergency_override": is_emergency,
            "emergency": emergency_dict,
            "confidence_level": ConfidenceLevel.LOW.value,
            "guardrail3_metrics": g3_metrics,
        }

    # ------------------------------------------------------------------
    # Step 5: Select user_facing_sources
    #         ONLY chunks that appear in SUPPORTED final_chunk_ids become citations.
    #         This enforces: Retrieved Evidence != User-facing Citations
    #         AND ensures unsupported claims cannot generate citations.
    # ------------------------------------------------------------------
    user_facing_sources: list[dict] = []
    user_facing_images: list[dict] = []

    citation_map = {}
    visual_map = {}
    citation_counter = 1

    for chunk_id in final_chunk_ids:
        evidence = retrieved_evidence.get(chunk_id)
        if evidence is None:
            # This chunk_id came from a supported claim but wasn't retrieved — skip
            logger.warning(
                "rag_pipeline | supported_chunk_id=%r NOT in retrieved_evidence — skipping",
                chunk_id,
            )
            continue

        visual_key = (evidence["document"], evidence["page"], evidence["section"])

        if visual_key not in visual_map:
            visual_map[visual_key] = citation_counter
            citation_counter += 1
            
            # Add to user-facing sources only once per visual group
            user_facing_sources.append({
                "citation_number": visual_map[visual_key],
                "document": evidence["document"],
                "page": evidence["page"],
                "section": evidence["section"],
                "score": evidence["score"],
            })

        citation_map[chunk_id] = visual_map[visual_key]

        # Resolve images from this cited chunk
        for asset_id in evidence["related_asset_ids"]:
            if len(user_facing_images) < 3:
                user_facing_images.append({
                    "image_id": asset_id,
                    "page": evidence["page"],
                    "caption": f"Related to {evidence['section']}",
                    "path": f"/assets/images/{asset_id}.png",
                    "source_name": "IFRC",
                    "source_url": "https://www.ifrc.org/"
                })

    # Swap UUIDs for citation numbers in the final answer
    for chunk_id, citation_num in citation_map.items():
        final_answer = final_answer.replace(f"[{chunk_id}]", f"[{citation_num}]")
        final_answer = final_answer.replace(chunk_id, f"[{citation_num}]")
        
    # Strip any orphaned UUIDs generated by the LLM
    uuid_pattern = r'\[?[a-f0-9]{8}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{4}-[a-f0-9]{12}\]?'
    final_answer = re.sub(uuid_pattern, '', final_answer)

    # ------------------------------------------------------------------
    # Step 6: Detect insufficient evidence refusals
    #         If Gemini used no chunks AND the answer sounds like a refusal,
    #         we ensure sources and images stay empty.
    # ------------------------------------------------------------------
    is_refusal = len(final_chunk_ids) == 0

    user_facing_videos = []
    
    if is_refusal:
        # Gemini found nothing relevant — keep answer but clear sources/images
        logger.info(
            "rag_pipeline | refusal=TRUE | user_facing_sources=0 | user_facing_images=0"
        )
    else:
        # Determine media category safely
        media_category = None
        user_upper = internal_query.upper()
        rules = triage_result.matched_rules
        if "CPR" in user_upper or "T_CRIT_UNCONSCIOUS_NO_BREATHING" in rules:
            media_category = MediaCategory.CPR
        elif "CHOK" in user_upper or "T_CRIT_CHOKING_NO_BREATH" in rules:
            media_category = MediaCategory.ADULT_CHOKING
        elif "BLEED" in user_upper or "T_CRIT_SEVERE_BLEEDING" in rules:
            media_category = MediaCategory.SEVERE_BLEEDING
        elif "BURN" in user_upper or "SCALD" in user_upper or "T_URG_BURN" in rules:
            media_category = MediaCategory.BURNS
        elif "FRACTURE" in user_upper or "BROKEN" in user_upper:
            media_category = MediaCategory.FRACTURE
        elif "STROKE" in user_upper or "FACE DROOP" in user_upper or "T_CRIT_STROKE" in rules:
            media_category = MediaCategory.STROKE
            
        if media_category:
            vid = get_video_for_category(internal_query, media_category)
            if vid:
                user_facing_videos.append(normalize_video_response(vid, media_category))

        logger.info(
            "rag_pipeline | refusal=FALSE | user_facing_sources=%d | user_facing_images=%d | user_facing_videos=%d",
            len(user_facing_sources),
            len(user_facing_images),
            len(user_facing_videos)
        )

    # ------------------------------------------------------------------
    # Step 7: Calculate Confidence Level
    # ------------------------------------------------------------------
    if is_refusal:
        confidence_level = ConfidenceLevel.LOW
    else:
        unsupported = (
            g3_metrics.get("unsupported_claims", 0) + 
            g3_metrics.get("invalid_evidence_references", 0) + 
            g3_metrics.get("insufficient_evidence_claims", 0)
        )
        supported = g3_metrics.get("supported_claims", 0)
        decision = g3_metrics.get("final_decision", "")

        if unsupported == 0 and supported > 0 and decision in ("ALL_SUPPORTED", "REGENERATED_ALL_SUPPORTED"):
            confidence_level = ConfidenceLevel.HIGH
        elif supported > 0:
            # Partial support or filtered claims means uncertainty
            confidence_level = ConfidenceLevel.MEDIUM
        else:
            confidence_level = ConfidenceLevel.LOW

    return {
        "answer": final_answer,
        "sources": user_facing_sources,
        "images": user_facing_images,
        "videos": user_facing_videos,
        "claims": final_claims,
        "risk_level": risk_result.risk_level,
        "triage_level": triage_result.triage_level,
        "emergency_override": is_emergency,
        "emergency": emergency_dict,
        "confidence_level": confidence_level.value,
        "guardrail3_metrics": g3_metrics,
    }
