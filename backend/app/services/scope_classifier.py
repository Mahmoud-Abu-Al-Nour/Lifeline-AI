"""
scope_classifier.py
-------------------
Pre-retrieval scope classification for Lifeline AI.

Classifies incoming queries into:
  - IN_SCOPE    → proceed to embedding + Qdrant retrieval
  - OUT_OF_SCOPE → return safe refusal immediately
  - UNCERTAIN    → pass through to existing RAG pipeline (permissive default)

Uses pure keyword/regex matching. No LLM, no external API, zero latency.

Approved clinical scope (v1):
  1. Unconscious / CPR / Cardiac Arrest / Resuscitation
  2. Adult Choking / Airway Obstruction
  3. Infant Choking
  4. Severe Bleeding / Hemorrhage
  5. Burns / Hot Liquid Scalds
  6. Suspected Bone Fracture

Design note:
  The classifier is intentionally PERMISSIVE.
  UNCERTAIN is the safe fallback — the RAG pipeline and Gemini handle
  edge cases downstream. Only unambiguous non-medical queries are rejected
  at this stage to avoid unnecessary retrieval costs.

  Later steps (TriageEngine, SafetyEngine) will handle uncertainty.
  Do NOT expand this classifier beyond scope without explicit approval.
"""

import re
import logging
from dataclasses import dataclass
from typing import Literal, Optional

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Type Definitions
# ---------------------------------------------------------------------------

ScopeClassification = Literal["IN_SCOPE", "OUT_OF_SCOPE", "UNCERTAIN"]


@dataclass
class ScopeResult:
    classification: ScopeClassification
    matched_category: Optional[str] = None
    confidence: str = "rule_based"


# ---------------------------------------------------------------------------
# Clinical Scope — Approved Categories v1
# ---------------------------------------------------------------------------
# Each category is a (name, list_of_patterns) tuple.
# Patterns are case-insensitive regex.
# A single match in any pattern → IN_SCOPE for that category.

_IN_SCOPE_CATEGORIES: list[tuple[str, list[str]]] = [
    (
        "Unconscious / CPR / Cardiac Arrest / Resuscitation",
        [
            r"\bunconsci(ous|ousness)\b",
            r"\bnot\s+breathing\b",
            r"\bstop(ped)?\s+breathing\b",
            r"\bno\s+pulse\b",
            r"\bcardiac\s+arrest\b",
            r"\bheart\s+attack\b",
            r"\bcpr\b",
            r"\bcardio(pulmonary)?\s+resuscitation\b",
            r"\baed\b",
            r"\bdefibrillat\w*\b",
            r"\bresuscitat\w*\b",
            r"\bcollapses?\b.*\bbreath\w*\b",
            r"\bnot\s+respond\w*\b",
            r"\bunresponsive\b",
            r"\blifeless\b",
            r"\bpassed\s+out\b",
            r"\bfainted?\b",
            r"\bblacked\s+out\b",
        ],
    ),
    (
        "Adult Choking / Airway Obstruction",
        [
            r"\bchok\w*\b",
            r"\bairway\s+obstruct\w*\b",
            r"\bobstructed\s+airway\b",
            r"\bheimlich\b",
            r"\bback\s+blow\w*\b",
            r"\babdominal\s+thrust\w*\b",
            r"\bcan\S*t\s+breathe\b",
            r"\bcannot\s+breathe\b",
            r"\bfood\s+(stuck|lodged|caught)\b",
            r"\bobject\s+(stuck|lodged|caught)\b",
            r"\bairway\s+blocked\b",
            r"\bblocked\s+airway\b",
            r"\bsuffocating\b",
        ],
    ),
    (
        "Infant Choking",
        [
            r"\bbaby\s+chok\w*\b",
            r"\binfant\s+chok\w*\b",
            r"\bnewborn\s+chok\w*\b",
            r"\btoddler\s+chok\w*\b",
            r"\bchild\s+chok\w*\b",
            r"\bchok\w*.*\b(baby|infant|newborn|toddler|child)\b",
            r"\bback\s+blow\w*.*\b(baby|infant|newborn)\b",
        ],
    ),
    (
        "Severe Bleeding / Hemorrhage",
        [
            r"\bbleed\w*\b",
            r"\bhemorrhag\w*\b",
            r"\bwound\w*\b",
            r"\blacerat\w*\b",
            r"\bcut\s+(deep|severe|serious|bad|open)\b",
            r"\bsevere\s+cut\b",
            r"\btourniquet\b",
            r"\bpressure\s+(to|on)\s+(wound|cut|bleed)\w*\b",
            r"\bstop(ping)?\s+(the\s+)?\s*bleed\w*\b",
            r"\bloss\s+of\s+blood\b",
            r"\bblood\s+loss\b",
            r"\bopen\s+wound\b",
        ],
    ),
    (
        "Burns / Hot Liquid Scalds",
        [
            r"\bburn\w*\b",
            r"\bscald\w*\b",
            r"\bfire\s+(injur|burn|wound)\w*\b",
            r"\bhot\s+(water|liquid|oil|surface|object)\b",
            r"\bthermal\s+injur\w*\b",
            r"\bchemical\s+burn\w*\b",
            r"\belectrical\s+burn\w*\b",
            r"\bsunburn\w*\b",
            r"\bblistering\b",
            r"\bblisters?\s+from\s+(heat|fire|burn)\w*\b",
        ],
    ),
    (
        "Suspected Bone Fracture",
        [
            r"\bfractur\w*\b",
            r"\bbroken\s+(bone|arm|leg|wrist|ankle|finger|rib|skull|neck)\b",
            r"\bbone\s+(break|fractur|injur)\w*\b",
            r"\bsuspected\s+fractur\w*\b",
            r"\bsprain\w*\b",
            r"\bdislocat\w*\b",
            r"\bbroken\s+limb\w*\b",
            r"\bsplint\b",
            r"\bimmobiliz\w*\b.*\b(arm|leg|bone|limb)\b",
        ],
    ),
]

# ---------------------------------------------------------------------------
# Out-of-Scope Signals
# Very clear non-medical topics that should be rejected before retrieval.
# Keep this list narrow — false positives hurt more than wasted retrievals.
# ---------------------------------------------------------------------------

_OUT_OF_SCOPE_PATTERNS: list[str] = [
    # Food / cooking
    r"\bbake\b",
    r"\bcooking?\b",
    r"\brecipe\b",
    r"\bchocolate\s+cake\b",
    r"\bcook(ing)?\s+(chicken|pasta|rice|steak|dinner|meal|food)\b",
    r"\bhow\s+to\s+cook\b",
    r"\bhow\s+to\s+bake\b",
    r"\bingredients?\s+for\b",
    # Technology / coding
    r"\bwrite\s+(a\s+|me\s+a?\s*)?(python|javascript|java|c\+\+|ruby|php|code|program|script|function|class|module)\b",
    r"\bdebugging?\s+(code|program)\b",
    r"\bprogramming?\s+(language|tutorial)\b",
    r"\bsoftware\s+(engineer|development|bug)\b",
    r"\bhow\s+to\s+code\b",
    r"\bwrite\s+me\s+a\s+(script|program|function|class|module)\b",
    # Entertainment
    r"\bmovie\s+recommend\w*\b",
    r"\bplay\s+(a\s+)?(game|video\s+game)\b",
    r"\bgaming\b",
    r"\bnetflix\b",
    r"\bmusic\s+(recommend|playlist|song)\b",
    r"\bsong\s+lyrics\b",
    # Finance
    r"\bstock\s+(market|price|invest)\b",
    r"\bcryptocurrency\b",
    r"\bbitcoin\b",
    r"\btax\s+(return|filing|advice)\b",
    r"\bbudget(ing)?\s+(advice|tip|help)\b",
    # Travel / geography
    r"\bbest\s+(hotel|restaurant|flight)\b",
    r"\btravel\s+(tip|advice|recommend)\w*\b",
    r"\btourist\s+attract\w*\b",
    # Weather
    r"\bweather\s+(forecast|today|tomorrow)\b",
    r"\bwill\s+it\s+rain\b",
    # Sports
    r"\bsports?\s+(score|team|match|result)\b",
    r"\bfootball\s+(game|team|score)\b",
    # Legal / political
    r"\blegal\s+(advice|question)\b",
    r"\bpolitical\s+(party|opinion)\b",
    r"\belection\b",
    # Homework / academic (non-medical)
    r"\bmath\s+(problem|homework|equation)\b",
    r"\bhistory\s+(homework|essay|project)\b",
    r"\bwrite\s+(an?\s+)?(essay|poem|story|novel)\b",
    # Automotive / Repair
    r"\bfix\s+(a\s+)?(car|engine|vehicle|bike|computer|phone)\b",
    r"\bcar\s+(engine|repair|maintenance)\b",
]

# Compile patterns once at module load
_compiled_in_scope: list[tuple[str, list[re.Pattern]]] = [
    (cat, [re.compile(p, re.IGNORECASE) for p in patterns])
    for cat, patterns in _IN_SCOPE_CATEGORIES
]

_compiled_out_of_scope: list[re.Pattern] = [
    re.compile(p, re.IGNORECASE) for p in _OUT_OF_SCOPE_PATTERNS
]

# ---------------------------------------------------------------------------
# Medical Language Signals (UNCERTAIN heuristic)
# If the query contains medical-sounding words but doesn't match in-scope
# keywords, classify as UNCERTAIN rather than OUT_OF_SCOPE.
# ---------------------------------------------------------------------------

_MEDICAL_SIGNALS: list[str] = [
    r"\binjur\w*\b",
    r"\bwound\w*\b",
    r"\bpain\b",
    r"\bsick\b",
    r"\bhospital\b",
    r"\bdoctor\b",
    r"\bmedic\w*\b",
    r"\bemergency\b",
    r"\bfirst\s+aid\b",
    r"\btreat\w*\b",
    r"\bsymptom\w*\b",
    r"\bdiagnos\w*\b",
    r"\baccident\b",
    r"\bheadache\b",
    r"\bnausea\b",
    r"\bvomit\w*\b",
    r"\bswollen\b",
    r"\bswelling\b",
    r"\bfever\b",
    r"\binfect\w*\b",
    r"\bsprain\w*\b",
    r"\ballerg\w*\b",
    r"\banaphylaxis\b",
    r"\bseizure\b",
    r"\bstroke\b",
    r"\basthma\b",
    r"\bdiarrh\w*\b",
    r"\bdehydrat\w*\b",
    r"\bhypotherm\w*\b",
    r"\bheat\s+(stroke|exhaustion)\b",
    r"\bpoisoning\b",
    r"\boverdose\b",
    r"\bwhat\s+(should|do)\s+i\s+do\b",
    r"\bhow\s+(to|do\s+i)\s+(help|treat|handle|respond)\b",
    r"\bsomeone\s+(is|was|has|collapsed)\b",
    r"\bmy\s+(friend|child|baby|partner|parent|husband|wife)\b",
]

_compiled_medical_signals: list[re.Pattern] = [
    re.compile(p, re.IGNORECASE) for p in _MEDICAL_SIGNALS
]


# ---------------------------------------------------------------------------
# Main classifier function
# ---------------------------------------------------------------------------

def classify_scope(query: str) -> ScopeResult:
    """
    Classify a user query as IN_SCOPE, OUT_OF_SCOPE, or UNCERTAIN.

    Args:
        query: Raw user message string.

    Returns:
        ScopeResult with classification and optional matched_category.
    """
    if not query or not query.strip():
        logger.debug("scope_classifier: empty query → OUT_OF_SCOPE")
        return ScopeResult(classification="OUT_OF_SCOPE", matched_category="empty_query")

    query_stripped = query.strip()

    # --- Step 1: Check IN_SCOPE patterns first (highest priority) ---
    for category_name, compiled_patterns in _compiled_in_scope:
        for pattern in compiled_patterns:
            if pattern.search(query_stripped):
                logger.debug(
                    "scope_classifier: IN_SCOPE — category=%r matched=%r",
                    category_name,
                    pattern.pattern,
                )
                return ScopeResult(
                    classification="IN_SCOPE",
                    matched_category=category_name,
                )

    # --- Step 2: Check OUT_OF_SCOPE patterns ---
    for pattern in _compiled_out_of_scope:
        if pattern.search(query_stripped):
            logger.debug(
                "scope_classifier: OUT_OF_SCOPE — matched=%r",
                pattern.pattern,
            )
            return ScopeResult(
                classification="OUT_OF_SCOPE",
                matched_category="non_medical",
            )

    # --- Step 3: Check for medical language → UNCERTAIN ---
    for pattern in _compiled_medical_signals:
        if pattern.search(query_stripped):
            logger.debug(
                "scope_classifier: UNCERTAIN (medical signal) — matched=%r",
                pattern.pattern,
            )
            return ScopeResult(
                classification="UNCERTAIN",
                matched_category="medical_signal",
            )

    # --- Step 4: Default → UNCERTAIN (permissive fallback) ---
    # Short or ambiguous queries pass through rather than being rejected.
    logger.debug("scope_classifier: UNCERTAIN (default fallback) — query=%r", query_stripped[:80])
    return ScopeResult(classification="UNCERTAIN", matched_category="default_passthrough")
