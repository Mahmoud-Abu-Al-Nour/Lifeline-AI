"""
claim_service.py
-----------------
Guardrail 3: Unsupported Claim Detection for Lifeline AI.

Implements deterministic claim-to-evidence support validation using:
  - Meaningful token overlap (stopword-filtered)
  - Critical medical term boosting for safety-critical claim types
  - Evidence ID resolution and verification against retrieved evidence map
  - Type-aware validation thresholds:
      INSTRUCTION / WARNING  → threshold 0.50 (stricter)
      FACT / ESCALATION       → threshold 0.40
      GENERAL                 → threshold 0.30

Support Status definitions:
  SUPPORTED               — claim has sufficient textual evidence
  UNSUPPORTED             — claim does not meet overlap threshold
  INSUFFICIENT_EVIDENCE   — evidence text is empty or IDs resolve to nothing
  INVALID_EVIDENCE_REFERENCE — claimed evidence_id not in retrieved_evidence map

Design principles:
  - No secondary LLM is used
  - Prefer false negatives over false positives for medical safety
  - Critical medical instructions receive stricter validation
  - Token overlap is not semantic correctness — limitations are documented
"""

from enum import Enum
import re
import logging
from typing import Dict, List, Tuple, Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

class ClaimType(str, Enum):
    INSTRUCTION = "INSTRUCTION"
    FACT = "FACT"
    WARNING = "WARNING"
    ESCALATION = "ESCALATION"
    GENERAL = "GENERAL"


class SupportStatus(str, Enum):
    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"
    INVALID_EVIDENCE_REFERENCE = "INVALID_EVIDENCE_REFERENCE"


# ---------------------------------------------------------------------------
# Critical Medical Term Sets
# Presence in both claim AND evidence increases confidence in support.
# Absence in evidence when present in claim triggers stricter rejection.
# ---------------------------------------------------------------------------

# Terms that indicate a safety-critical claim needing stricter validation
CRITICAL_SAFETY_TERMS: frozenset = frozenset({
    # CPR / Cardiac
    "cpr", "chest", "compressions", "compression", "resuscitation", "cardiac",
    "arrest", "defibrillator", "aed", "pulse", "heartbeat",
    # Airway / Choking
    "airway", "choking", "choke", "heimlich", "thrust", "thrusts", "breathe",
    "breathing", "breath", "unconscious", "unresponsive", "suffocating",
    # Bleeding / Hemorrhage
    "bleeding", "hemorrhage", "hemorrhaging", "tourniquet", "pressure", "wound",
    "blood", "artery", "arterial", "laceration", "severe",
    # Burns
    "burn", "burns", "scalding", "scald", "blister", "blisters",
    "cooling", "cool",
    # Fracture
    "fracture", "fractured", "broken", "bone", "splint", "immobilize",
    "immobilization",
    # Emergency
    "emergency", "ambulance", "911", "999", "112", "hospital", "ems",
    "paramedic",
})

# Claims of these types get stricter thresholds
STRICT_CLAIM_TYPES: frozenset = frozenset({
    ClaimType.INSTRUCTION.value,
    ClaimType.WARNING.value,
})

# Threshold configuration by claim type
THRESHOLD_BY_TYPE: Dict[str, float] = {
    ClaimType.INSTRUCTION.value: 0.50,
    ClaimType.WARNING.value: 0.50,
    ClaimType.FACT.value: 0.40,
    ClaimType.ESCALATION.value: 0.40,
    ClaimType.GENERAL.value: 0.30,
}

DEFAULT_THRESHOLD = 0.40  # Used when claim_type is unknown or None


# ---------------------------------------------------------------------------
# Basic stopword list
# ---------------------------------------------------------------------------

STOPWORDS: frozenset = frozenset({
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and",
    "any", "are", "aren't", "as", "at", "be", "because", "been", "before", "being",
    "below", "between", "both", "but", "by", "can't", "cannot", "could", "couldn't",
    "did", "didn't", "do", "does", "doesn't", "doing", "don't", "down", "during",
    "each", "few", "for", "from", "further", "had", "hadn't", "has", "hasn't",
    "have", "haven't", "having", "he", "he'd", "he'll", "he's", "her", "here",
    "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i",
    "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's",
    "its", "itself", "let's", "me", "more", "most", "mustn't", "my", "myself",
    "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "ought",
    "our", "ours", "ourselves", "out", "over", "own", "same", "shan't", "she",
    "she'd", "she'll", "she's", "should", "shouldn't", "so", "some", "such",
    "than", "that", "that's", "the", "their", "theirs", "them", "themselves",
    "then", "there", "there's", "these", "they", "they'd", "they'll", "they're",
    "they've", "this", "those", "through", "to", "too", "under", "until", "up",
    "very", "was", "wasn't", "we", "we'd", "we'll", "we're", "we've", "were",
    "weren't", "what", "what's", "when", "when's", "where", "where's", "which",
    "while", "who", "who's", "whom", "why", "why's", "with", "won't", "would",
    "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours",
    "yourself", "yourselves", "always", "never", "can", "may", "might",
    "use", "using", "used", "make", "making", "made", "get", "getting", "got",
    "take", "taking", "taken", "give", "giving", "given", "help", "helping",
    "helped", "someone", "person",
})


# ---------------------------------------------------------------------------
# Text Utilities
# ---------------------------------------------------------------------------

def clean_text(text: str) -> str:
    """Lowercase and remove punctuation."""
    return re.sub(r'[^\w\s]', '', text.lower())


def extract_meaningful_tokens(text: str) -> set:
    """Extract non-stopword tokens of length > 2."""
    cleaned = clean_text(text)
    tokens = cleaned.split()
    return {t for t in tokens if t not in STOPWORDS and len(t) > 2}


def extract_critical_terms(text: str) -> set:
    """Extract tokens from text that are also critical safety terms."""
    tokens = extract_meaningful_tokens(text)
    return tokens & CRITICAL_SAFETY_TERMS


# ---------------------------------------------------------------------------
# Core Support Validator (Claim vs Evidence Text)
# ---------------------------------------------------------------------------

def validate_claim_support(
    claim_text: str,
    evidence_text: str,
    claim_type: Optional[str] = None,
) -> SupportStatus:
    """
    Deterministic check if claim_text is supported by evidence_text.

    Uses token-overlap analysis with:
    - Stopword removal
    - Type-aware threshold (INSTRUCTION/WARNING = 0.50, others = 0.40)
    - Critical medical term verification for safety-critical claims

    Returns:
        SUPPORTED               — reasonable textual evidence found
        UNSUPPORTED             — insufficient overlap
        INSUFFICIENT_EVIDENCE   — evidence or claim is empty
    """
    if not claim_text or not claim_text.strip():
        logger.debug("validate_claim_support: claim is empty → INSUFFICIENT_EVIDENCE")
        return SupportStatus.INSUFFICIENT_EVIDENCE

    if not evidence_text or not evidence_text.strip():
        logger.debug("validate_claim_support: evidence is empty → INSUFFICIENT_EVIDENCE")
        return SupportStatus.INSUFFICIENT_EVIDENCE

    claim_tokens = extract_meaningful_tokens(claim_text)

    # If claim has no meaningful tokens (e.g., very short general statement) → SUPPORTED
    if not claim_tokens:
        logger.debug(
            "validate_claim_support: no meaningful tokens in claim %r → SUPPORTED (general)",
            claim_text[:60],
        )
        return SupportStatus.SUPPORTED

    evidence_tokens = extract_meaningful_tokens(evidence_text)

    matched_tokens = claim_tokens & evidence_tokens
    match_ratio = len(matched_tokens) / len(claim_tokens)

    # Determine threshold based on claim type
    threshold = THRESHOLD_BY_TYPE.get(
        claim_type if claim_type else "",
        DEFAULT_THRESHOLD,
    )

    # Critical term check for safety-critical claim types
    # If the claim uses critical safety terms, verify at least some appear in evidence
    if claim_type in STRICT_CLAIM_TYPES:
        claim_critical = extract_critical_terms(claim_text)
        if claim_critical:
            evidence_critical = extract_critical_terms(evidence_text)
            critical_overlap = claim_critical & evidence_critical
            critical_match_ratio = len(critical_overlap) / len(claim_critical)

            if critical_match_ratio < 0.25:
                # Less than 25% of critical terms from claim appear in evidence
                logger.debug(
                    "validate_claim_support: CRITICAL_TERM_MISMATCH "
                    "claim_critical=%s evidence_critical=%s overlap=%s → UNSUPPORTED",
                    claim_critical, evidence_critical, critical_overlap,
                )
                return SupportStatus.UNSUPPORTED

    if match_ratio >= threshold:
        logger.debug(
            "validate_claim_support: ratio=%.2f (%d/%d) threshold=%.2f type=%s → SUPPORTED",
            match_ratio, len(matched_tokens), len(claim_tokens), threshold, claim_type,
        )
        return SupportStatus.SUPPORTED
    else:
        logger.debug(
            "validate_claim_support: ratio=%.2f (%d/%d) threshold=%.2f type=%s → UNSUPPORTED",
            match_ratio, len(matched_tokens), len(claim_tokens), threshold, claim_type,
        )
        return SupportStatus.UNSUPPORTED


# ---------------------------------------------------------------------------
# Claim-against-retrieved-evidence Validator
# ---------------------------------------------------------------------------

def validate_claim_against_retrieved_evidence(
    claim: dict,
    retrieved_evidence: Dict[str, dict],
) -> Tuple[SupportStatus, List[str], str]:
    """
    Validate a single claim against the retrieved_evidence map.

    Pipeline:
      1. claim_id exists
      2. claim text is non-empty
      3. evidence_ids list is non-empty
      4. each evidence_id exists in retrieved_evidence
      5. pull evidence text for each valid ID
      6. validate claim against combined evidence text
      7. return (SupportStatus, valid_evidence_ids, diagnostic_message)

    Args:
        claim: dict with keys: claim_id, claim_type, text, evidence_ids
        retrieved_evidence: dict[chunk_id → evidence_dict]
                            evidence_dict must contain 'text' key

    Returns:
        (SupportStatus, resolved_evidence_ids, diagnostic_message)
    """
    claim_id = claim.get("claim_id", "<no_id>")
    claim_text = claim.get("text", "").strip()
    claim_type = claim.get("claim_type", ClaimType.GENERAL.value)
    evidence_ids = claim.get("evidence_ids", [])

    # 1. Claim text must exist
    if not claim_text:
        msg = f"[{claim_id}] claim text is empty"
        logger.warning("guardrail3: %s → INSUFFICIENT_EVIDENCE", msg)
        return SupportStatus.INSUFFICIENT_EVIDENCE, [], msg

    # 2. evidence_ids must be provided
    if not evidence_ids or not isinstance(evidence_ids, list):
        msg = f"[{claim_id}] no evidence_ids provided for claim"
        logger.warning("guardrail3: %s → UNSUPPORTED (no evidence link)", msg)
        return SupportStatus.UNSUPPORTED, [], msg

    # 3. Resolve each evidence_id
    valid_evidence_ids: List[str] = []
    invalid_ids: List[str] = []
    combined_evidence_text_parts: List[str] = []

    for eid in evidence_ids:
        eid_str = str(eid).strip()
        if not eid_str:
            continue

        if eid_str not in retrieved_evidence:
            invalid_ids.append(eid_str)
            logger.warning(
                "guardrail3: [%s] evidence_id=%r NOT in retrieved_evidence → INVALID_EVIDENCE_REFERENCE",
                claim_id, eid_str,
            )
            continue

        evidence_record = retrieved_evidence[eid_str]
        evidence_text = evidence_record.get("text", "").strip()

        if not evidence_text:
            logger.warning(
                "guardrail3: [%s] evidence_id=%r has empty text → skipping",
                claim_id, eid_str,
            )
            continue

        valid_evidence_ids.append(eid_str)
        combined_evidence_text_parts.append(evidence_text)

    # 4. All cited IDs were invalid
    if invalid_ids and not valid_evidence_ids:
        msg = (
            f"[{claim_id}] all cited evidence_ids are invalid: {invalid_ids}"
        )
        logger.warning("guardrail3: %s → INVALID_EVIDENCE_REFERENCE", msg)
        return SupportStatus.INVALID_EVIDENCE_REFERENCE, [], msg

    # 5. No valid evidence text could be resolved
    if not combined_evidence_text_parts:
        msg = f"[{claim_id}] evidence resolved but all texts are empty"
        logger.warning("guardrail3: %s → INSUFFICIENT_EVIDENCE", msg)
        return SupportStatus.INSUFFICIENT_EVIDENCE, valid_evidence_ids, msg

    # 6. Token overlap check
    combined_evidence_text = " ".join(combined_evidence_text_parts)
    support_status = validate_claim_support(
        claim_text=claim_text,
        evidence_text=combined_evidence_text,
        claim_type=claim_type,
    )

    diagnostic = (
        f"[{claim_id}] type={claim_type} status={support_status.value} "
        f"valid_ids={valid_evidence_ids} invalid_ids={invalid_ids}"
    )

    if invalid_ids:
        # Partial: some IDs were invalid but claim still validated against good ones
        logger.info("guardrail3: partial invalid refs — %s", diagnostic)
    else:
        logger.info("guardrail3: %s", diagnostic)

    return support_status, valid_evidence_ids, diagnostic


# ---------------------------------------------------------------------------
# Batch Validation and Metrics
# ---------------------------------------------------------------------------

def validate_all_claims(
    claims: List[dict],
    retrieved_evidence: Dict[str, dict],
) -> dict:
    """
    Validate all claims in a response against the retrieved_evidence map.

    Returns a metrics dict:
    {
        "total_claims": int,
        "supported_claims": int,
        "unsupported_claims": int,
        "invalid_evidence_references": int,
        "missing_evidence_links": int,
        "insufficient_evidence_claims": int,
        "unsupported_claim_rate": float or None,
        "validated_claims": [
            {
                "claim_id": str,
                "claim_type": str,
                "text": str,
                "support_status": str,
                "valid_evidence_ids": [...],
                "diagnostic": str
            },
            ...
        ],
        "has_unsupported": bool
    }
    """
    if not claims:
        logger.info("guardrail3: no claims to validate — metrics not applicable")
        return {
            "total_claims": 0,
            "supported_claims": 0,
            "unsupported_claims": 0,
            "invalid_evidence_references": 0,
            "missing_evidence_links": 0,
            "insufficient_evidence_claims": 0,
            "unsupported_claim_rate": None,
            "validated_claims": [],
            "has_unsupported": False,
        }

    validated_claims = []
    supported = 0
    unsupported = 0
    invalid_refs = 0
    missing_links = 0
    insufficient = 0

    for claim in claims:
        status, valid_ids, diagnostic = validate_claim_against_retrieved_evidence(
            claim=claim,
            retrieved_evidence=retrieved_evidence,
        )

        # Count by status
        if status == SupportStatus.SUPPORTED:
            supported += 1
        elif status == SupportStatus.UNSUPPORTED:
            unsupported += 1
            # Check if the reason is missing evidence IDs
            evidence_ids = claim.get("evidence_ids", [])
            if not evidence_ids:
                missing_links += 1
        elif status == SupportStatus.INVALID_EVIDENCE_REFERENCE:
            invalid_refs += 1
        elif status == SupportStatus.INSUFFICIENT_EVIDENCE:
            insufficient += 1

        validated_claims.append({
            "claim_id": claim.get("claim_id", "<no_id>"),
            "claim_type": claim.get("claim_type", ClaimType.GENERAL.value),
            "text": claim.get("text", ""),
            "support_status": status.value,
            "valid_evidence_ids": valid_ids,
            "evidence_ids": claim.get("evidence_ids", []),
            "diagnostic": diagnostic,
        })

    total = len(claims)
    # Unsupported Claim Rate: unsupported / total (includes invalid_refs and insufficient)
    # Only count claims with no support evidence
    not_supported_count = unsupported + invalid_refs + insufficient
    ucr = not_supported_count / total if total > 0 else None

    has_unsupported = not_supported_count > 0

    logger.info(
        "guardrail3 | total_claims=%d | supported=%d | unsupported=%d | "
        "invalid_refs=%d | missing_links=%d | insufficient=%d | UCR=%.2f%%",
        total, supported, unsupported, invalid_refs, missing_links, insufficient,
        (ucr * 100) if ucr is not None else 0,
    )

    return {
        "total_claims": total,
        "supported_claims": supported,
        "unsupported_claims": unsupported,
        "invalid_evidence_references": invalid_refs,
        "missing_evidence_links": missing_links,
        "insufficient_evidence_claims": insufficient,
        "unsupported_claim_rate": ucr,
        "validated_claims": validated_claims,
        "has_unsupported": has_unsupported,
    }


# ---------------------------------------------------------------------------
# Filter helpers
# ---------------------------------------------------------------------------

def get_supported_claims(validated_claims: List[dict]) -> List[dict]:
    """Return only claims with SUPPORTED status."""
    return [
        c for c in validated_claims
        if c["support_status"] == SupportStatus.SUPPORTED.value
    ]


def get_supported_evidence_ids(validated_claims: List[dict]) -> List[str]:
    """Return all evidence IDs that appear in SUPPORTED claims."""
    ids = []
    for claim in validated_claims:
        if claim["support_status"] == SupportStatus.SUPPORTED.value:
            for eid in claim.get("valid_evidence_ids", []):
                if eid not in ids:
                    ids.append(eid)
    return ids
