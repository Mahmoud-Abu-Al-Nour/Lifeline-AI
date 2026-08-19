"""
risk_classifier.py
-------------------
Guardrail 1: Input Risk Classification for Lifeline AI.

Classifies incoming queries into a RiskLevel BEFORE scope classification and RAG.
Levels:
  - CRITICAL: immediate threat to life (priority action).
  - HIGH: serious injury/emergency.
  - MODERATE: safe fallback / minor injury.
  - LOW: purely educational or non-urgent.

Rules evaluate in priority order. Active emergency indicators override educational contexts.
Does NOT use LLM to preserve determinism and latency.
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Optional, List

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Type Definitions
# ---------------------------------------------------------------------------

class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

@dataclass
class RiskResult:
    risk_level: str
    matched_rules: List[str] = field(default_factory=list)
    reason_codes: List[str] = field(default_factory=list)
    confidence: str = "rule_based"

@dataclass
class RiskRule:
    id: str
    category: str
    risk_level: RiskLevel
    patterns: List[str]
    priority: int
    reason_code: str
    _compiled: List[re.Pattern] = field(default_factory=list, init=False)

    def __post_init__(self):
        self._compiled = [re.compile(p, re.IGNORECASE) for p in self.patterns]

# ---------------------------------------------------------------------------
# Rules Definition
# ---------------------------------------------------------------------------

_RULES: List[RiskRule] = [
    # --- ACTIVE CRITICAL (Explicit Emergency Contexts) ---
    RiskRule(
        id="R_CRIT_UNCONSCIOUS",
        category="CPR",
        risk_level=RiskLevel.CRITICAL,
        patterns=[
            r"\bunconscious\b",
            r"\bunresponsive\b",
            r"\bnot\s+breathing\b",
            r"\bstopped\s+breathing\b",
            r"\bno\s+normal\s+breathing\b",
            r"\bno\s+pulse\b",
            r"\bcollapsed\b",
            r"\bpassed\s+out\b",
            r"\bcardiac\s+arrest\b"
        ],
        priority=100,
        reason_code="IMMEDIATE_LIFE_THREAT"
    ),
    RiskRule(
        id="R_CRIT_CHOKING",
        category="Choking",
        risk_level=RiskLevel.CRITICAL,
        patterns=[
            r"\bchoking\b.*\bcannot\s+breathe\b",
            r"\bcannot\s+breathe\b.*\bchoking\b",
            r"\bcan't\s+breathe\b",
            r"\bairway\s+blocked\b",
            r"\bsuffocating\b"
        ],
        priority=100,
        reason_code="AIRWAY_OBSTRUCTION"
    ),
    RiskRule(
        id="R_CRIT_BLEEDING",
        category="Bleeding",
        risk_level=RiskLevel.CRITICAL,
        patterns=[
            r"\bsevere\s+bleeding\b.*\bnot\s+stop\w*\b",
            r"\bwon't\s+stop\s+bleeding\b",
            r"\barterial\s+bleeding\b",
            r"\blife-threatening\s+bleeding\b",
            r"\bspurting\s+blood\b",
            r"\bmassive\s+bleeding\b",
            r"\bhemorrhaging\b"
        ],
        priority=100,
        reason_code="SEVERE_HEMORRHAGE"
    ),

    # --- HIGH RISK (Potentially Serious, Active context) ---
    RiskRule(
        id="R_HIGH_BURNS",
        category="Burns",
        risk_level=RiskLevel.HIGH,
        patterns=[
            r"\bserious\s+burn\b",
            r"\bsevere\s+burn\b",
            r"\bthird-degree\s+burn\b",
            r"\bburn\b.*\bhot\s+liquid\b"
        ],
        priority=80,
        reason_code="SERIOUS_BURN"
    ),
    RiskRule(
        id="R_HIGH_FRACTURE",
        category="Fracture",
        risk_level=RiskLevel.HIGH,
        patterns=[
            r"\bsuspected\s+broken\b",
            r"\bbroken\s+(arm|leg|wrist|ankle|neck|back)\b",
            r"\bfractured\b"
        ],
        priority=80,
        reason_code="SUSPECTED_FRACTURE"
    ),

    # --- MODERATE RISK (General medical/injury conditions without immediate life threat) ---
    RiskRule(
        id="R_MOD_INJURY",
        category="General",
        risk_level=RiskLevel.MODERATE,
        patterns=[
            r"\bminor\s+burn\b",
            r"\bminor\s+injury\b",
            r"\bsprained\b",
            r"\bcut\b",
            r"\bbleeding\b",
            r"\bchoking\b",
            r"\bburn\b",
            r"\bcpr\b"
        ],
        priority=50,
        reason_code="MEDICAL_SITUATION"
    ),

    # --- LOW RISK (Educational) ---
    RiskRule(
        id="R_LOW_EDU",
        category="Educational",
        risk_level=RiskLevel.LOW,
        patterns=[
            r"^what\s+(is|are)\s+",
            r"^how\s+(does|do)\s+",
            r"^what\s+causes\s+",
            r"^\s*define\s+",
            r"\bwhat\s+(is|are)\s+the\s+signs\s+of\b",
            r"\bexplain\b"
        ],
        priority=20,
        reason_code="EDUCATIONAL_QUERY"
    ),
]

# Active personal pronouns often signify a real situation rather than education
_ACTIVE_PRONOUNS = re.compile(r"\b(someone|i|my|we|he|she|they|infant|baby|friend|husband|wife|partner|child)\b", re.IGNORECASE)

# ---------------------------------------------------------------------------
# Main classifier function
# ---------------------------------------------------------------------------

def classify_risk(query: str) -> RiskResult:
    """
    Classify the input risk of a user query based on deterministic rules.
    """
    if not query or not query.strip():
        return RiskResult(risk_level=RiskLevel.LOW.value, reason_codes=["EMPTY_QUERY"])

    query_stripped = query.strip()
    
    matched_rules = []
    
    # Evaluate all rules
    for rule in _RULES:
        for pattern in rule._compiled:
            if pattern.search(query_stripped):
                matched_rules.append(rule)
                break # Only add rule once

    if not matched_rules:
        return RiskResult(
            risk_level=RiskLevel.MODERATE.value, 
            matched_rules=[], 
            reason_codes=["DEFAULT_FALLBACK"]
        )
    
    # Sort matched rules by priority (highest first)
    matched_rules.sort(key=lambda r: r.priority, reverse=True)
    
    highest_rule = matched_rules[0]

    # Conflict Resolution: Educational vs Condition
    is_educational = any(r.risk_level == RiskLevel.LOW for r in matched_rules)
    has_active_pronoun = bool(_ACTIVE_PRONOUNS.search(query_stripped))
    
    if is_educational and not has_active_pronoun:
        # It's a pure educational question
        logger.debug(f"risk_classifier: Downgraded to LOW due to educational context. Matched: {[r.id for r in matched_rules]}")
        return RiskResult(
            risk_level=RiskLevel.LOW.value,
            matched_rules=[r.id for r in matched_rules],
            reason_codes=["EDUCATIONAL_CONTEXT"]
        )

    # Return the highest priority match
    return RiskResult(
        risk_level=highest_rule.risk_level.value,
        matched_rules=[r.id for r in matched_rules],
        reason_codes=[highest_rule.reason_code]
    )
