"""
unsupported_claim_handler.py
-----------------------------
Guardrail 3: Unsupported Claim Response Handler

Handles a generated response that contains unsupported claims using:
  Option A (primary): Remove unsupported claims, keep only supported ones
  Option B (secondary): Regenerate using same evidence + explicit constraint
  Option C (final fallback): Return safe insufficient-evidence response

Strategy:
  1. Run Guardrail 3 claim validation
  2. If all supported → return as-is
  3. If some unsupported AND enough supported claims remain → use supported subset
     (Option A: filter rather than regenerate — avoids extra API call for minor issues)
  4. If too few supported claims remain → attempt regeneration (max 2)
     (Option B: regenerate with explicit constraint)
  5. After max attempts still unsupported → Option C: safe fallback

Design:
  - Maximum regeneration attempts: 2
  - Regeneration passes SAME evidence (no new Qdrant search)
  - Every regenerated response goes through full claim validation again
  - Does NOT use a second LLM — same Gemini call with explicit instruction
  - Does NOT silently modify medical instructions
"""

import logging
from typing import Dict, List, Tuple, Optional

from app.services.claim_service import (
    validate_all_claims,
    get_supported_claims,
    get_supported_evidence_ids,
    SupportStatus,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

MAX_REGENERATION_ATTEMPTS = 2

# If supported claim ratio falls below this, prefer regeneration over filter
# e.g. if only 1 out of 5 claims is supported, prefer regeneration
MIN_SUPPORTED_RATIO_FOR_FILTER = 0.5

INSUFFICIENT_EVIDENCE_REFUSAL = {
    "EN": (
        "The available knowledge base does not contain enough reliable information "
        "to provide a fully grounded answer to this question. Please consult a "
        "healthcare professional or contact emergency services for guidance."
    ),
    "AR": (
        "المعلومات المتاحة لدي لا تتضمن معلومات كافية لتقديم إجابة موثوقة "
        "لهذا السؤال. يرجى استشارة طبيب مختص أو الاتصال بخدمات الطوارئ للحصول على المساعدة."
    )
}


# ---------------------------------------------------------------------------
# Main Handler
# ---------------------------------------------------------------------------

def handle_unsupported_claims(
    answer: str,
    claims: List[dict],
    retrieved_evidence: Dict[str, dict],
    user_message: str,
    evidence_text: str,
    llm_service,  # GeminiLLMService instance
    language: str = "EN",
) -> Tuple[str, List[str], List[dict], dict]:
    """
    Handle a response that may contain unsupported claims.

    Args:
        answer: Original generated answer text
        claims: Raw claim list from Gemini
        retrieved_evidence: Dict[chunk_id → evidence_dict] (must include 'text' key)
        user_message: Original user query
        evidence_text: Full evidence text passed to Gemini
        llm_service: LLM service instance for optional regeneration

    Returns:
        (final_answer, used_chunk_ids, final_claims, guardrail3_metrics)
        where guardrail3_metrics contains:
          - validation results
          - regeneration_attempts count
          - final_decision
    """
    logger.info(
        "guardrail3_handler | starting | claims=%d | user_query=%r",
        len(claims), user_message[:60],
    )

    regeneration_attempts = 0

    # -----------------------------------------------------------------------
    # Attempt 1: Validate initial response
    # -----------------------------------------------------------------------
    metrics = validate_all_claims(claims, retrieved_evidence)
    metrics["regeneration_attempts"] = 0

    _log_validation_summary(metrics, attempt=0)

    # If nothing to validate (no claims), return as-is
    if metrics["total_claims"] == 0:
        logger.info("guardrail3_handler | no_claims | returning as-is")
        metrics["final_decision"] = "NO_CLAIMS"
        used_chunk_ids = _get_all_evidence_ids(claims)
        return answer, used_chunk_ids, claims, metrics

    # If all supported → return as-is
    if not metrics["has_unsupported"]:
        logger.info("guardrail3_handler | all_supported | returning as-is")
        metrics["final_decision"] = "ALL_SUPPORTED"
        used_chunk_ids = get_supported_evidence_ids(metrics["validated_claims"])
        return answer, used_chunk_ids, metrics["validated_claims"], metrics

    # -----------------------------------------------------------------------
    # Some claims are unsupported
    # Decide: filter or regenerate
    # -----------------------------------------------------------------------
    supported_ratio = (
        metrics["supported_claims"] / metrics["total_claims"]
        if metrics["total_claims"] > 0 else 0
    )

    logger.info(
        "guardrail3_handler | unsupported_found | supported_ratio=%.2f | "
        "supported=%d | unsupported=%d | invalid=%d | insufficient=%d",
        supported_ratio,
        metrics["supported_claims"],
        metrics["unsupported_claims"],
        metrics["invalid_evidence_references"],
        metrics["insufficient_evidence_claims"],
    )

    # Option A: Filter — if enough supported claims remain
    if supported_ratio >= MIN_SUPPORTED_RATIO_FOR_FILTER and metrics["supported_claims"] > 0:
        logger.info(
            "guardrail3_handler | decision=FILTER | "
            "keeping %d supported claims, removing %d unsupported",
            metrics["supported_claims"],
            metrics["total_claims"] - metrics["supported_claims"],
        )
        supported = get_supported_claims(metrics["validated_claims"])
        used_chunk_ids = get_supported_evidence_ids(metrics["validated_claims"])
        metrics["final_decision"] = "FILTERED_UNSUPPORTED"
        metrics["regeneration_attempts"] = 0
        return answer, used_chunk_ids, supported, metrics

    # Option B: Regenerate (insufficient supported claims, or zero)
    logger.info(
        "guardrail3_handler | decision=REGENERATE | "
        "supported_ratio=%.2f too low, attempting regeneration",
        supported_ratio,
    )

    current_answer = answer
    current_claims = claims
    current_metrics = metrics

    while regeneration_attempts < MAX_REGENERATION_ATTEMPTS:
        regeneration_attempts += 1
        logger.info(
            "guardrail3_handler | regeneration_attempt=%d/%d",
            regeneration_attempts, MAX_REGENERATION_ATTEMPTS,
        )

        try:
            regen_answer, regen_chunk_ids, regen_claims = (
                llm_service.generate_grounded_response_with_citations_constrained(
                    user_message=user_message,
                    evidence_text=evidence_text,
                    constraint_note=(
                        "IMPORTANT: Your previous response contained medical claims "
                        "that could not be verified against the provided evidence. "
                        "In this response, include ONLY claims that are directly "
                        "and explicitly supported by the evidence chunks provided above. "
                        "If the evidence is insufficient, state that clearly."
                    ),
                    language=language,
                )
            )
        except Exception as e:
            logger.error(
                "guardrail3_handler | regeneration_attempt=%d failed: %s",
                regeneration_attempts, str(e),
            )
            break

        # Re-validate regenerated response
        regen_metrics = validate_all_claims(regen_claims, retrieved_evidence)
        regen_metrics["regeneration_attempts"] = regeneration_attempts

        _log_validation_summary(regen_metrics, attempt=regeneration_attempts)

        if not regen_metrics["has_unsupported"] and regen_metrics["total_claims"] > 0:
            logger.info(
                "guardrail3_handler | regeneration_attempt=%d | all_supported | success",
                regeneration_attempts,
            )
            regen_metrics["final_decision"] = "REGENERATED_ALL_SUPPORTED"
            regen_used_ids = get_supported_evidence_ids(regen_metrics["validated_claims"])
            return regen_answer, regen_used_ids, regen_metrics["validated_claims"], regen_metrics

        # Check if filtered subset is acceptable
        regen_supported_ratio = (
            regen_metrics["supported_claims"] / regen_metrics["total_claims"]
            if regen_metrics["total_claims"] > 0 else 0
        )

        if regen_supported_ratio >= MIN_SUPPORTED_RATIO_FOR_FILTER and regen_metrics["supported_claims"] > 0:
            logger.info(
                "guardrail3_handler | regeneration_attempt=%d | "
                "filtering regenerated response (ratio=%.2f)",
                regeneration_attempts, regen_supported_ratio,
            )
            supported = get_supported_claims(regen_metrics["validated_claims"])
            used_chunk_ids = get_supported_evidence_ids(regen_metrics["validated_claims"])
            regen_metrics["final_decision"] = "REGENERATED_FILTERED"
            return regen_answer, used_chunk_ids, supported, regen_metrics

        current_answer = regen_answer
        current_claims = regen_claims
        current_metrics = regen_metrics
        logger.warning(
            "guardrail3_handler | regeneration_attempt=%d | still has unsupported claims",
            regeneration_attempts,
        )

    # -----------------------------------------------------------------------
    # Option C: Safe fallback — max regenerations exhausted
    # -----------------------------------------------------------------------
    logger.warning(
        "guardrail3_handler | max_regenerations_exhausted=%d | returning safe fallback",
        MAX_REGENERATION_ATTEMPTS,
    )

    current_metrics["final_decision"] = "SAFE_FALLBACK"
    current_metrics["regeneration_attempts"] = regeneration_attempts
    safe_answer = INSUFFICIENT_EVIDENCE_REFUSAL.get(language, INSUFFICIENT_EVIDENCE_REFUSAL["EN"])

    return safe_answer, [], [], current_metrics


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _get_all_evidence_ids(claims: List[dict]) -> List[str]:
    """Collect all unique evidence IDs from claims (no validation)."""
    ids = []
    for claim in claims:
        for eid in claim.get("evidence_ids", []):
            if eid and eid not in ids:
                ids.append(eid)
    return ids


def _log_validation_summary(metrics: dict, attempt: int) -> None:
    """Log a compact summary of validation results."""
    logger.info(
        "guardrail3_handler | attempt=%d | total=%d supported=%d unsupported=%d "
        "invalid_refs=%d missing=%d insufficient=%d UCR=%s",
        attempt,
        metrics["total_claims"],
        metrics["supported_claims"],
        metrics["unsupported_claims"],
        metrics["invalid_evidence_references"],
        metrics["missing_evidence_links"],
        metrics["insufficient_evidence_claims"],
        f"{metrics['unsupported_claim_rate'] * 100:.1f}%"
        if metrics["unsupported_claim_rate"] is not None
        else "N/A",
    )
