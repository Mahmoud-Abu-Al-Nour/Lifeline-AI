"""
triage_engine.py
----------------
Rule-Based Triage Engine for Lifeline AI.

Converts risk classification and query context into an explicit triage state:
- CRITICAL: immediate life threat.
- URGENT: serious situation requiring prompt attention.
- NON_URGENT: general first-aid or educational.
- NOT_APPLICABLE: out of scope.

This engine is deterministic and executes BEFORE RAG retrieval.
It differentiates between educational questions (e.g. "What is CPR?")
and contextual emergencies (e.g. "Someone needs CPR").
"""

import re
import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import List

logger = logging.getLogger(__name__)

class TriageLevel(str, Enum):
    CRITICAL = "CRITICAL"
    URGENT = "URGENT"
    NON_URGENT = "NON_URGENT"
    NOT_APPLICABLE = "NOT_APPLICABLE"

@dataclass
class TriageResult:
    triage_level: TriageLevel
    reason_code: str
    matched_rules: List[str] = field(default_factory=list)
    requires_emergency_action: bool = False

@dataclass
class TriageRule:
    rule_id: str
    triage_level: TriageLevel
    reason_code: str
    patterns: List[str]
    priority: int
    requires_emergency_action: bool = False
    _compiled: List[re.Pattern] = field(default_factory=list, init=False)

    def __post_init__(self):
        self._compiled = [re.compile(p, re.IGNORECASE) for p in self.patterns]

# Contextual markers that indicate a real-world situation rather than an abstract question
_CTX = r"\b(?:someone|friend|they|he|she|infant|baby|child|person|man|woman|i|my|we|help|emergency|quick|fast|toddler|boy|girl)\b"

_RULES: List[TriageRule] = [
    # ---------------------------------------------------------
    # CRITICAL RULES (Priority 100)
    # ---------------------------------------------------------
    TriageRule(
        rule_id="T_CRIT_UNCONSCIOUS_NO_BREATHING",
        triage_level=TriageLevel.CRITICAL,
        reason_code="IMMEDIATE_LIFE_THREAT",
        patterns=[
            rf"{_CTX}.*(?:unconscious|unresponsive|collapsed|passed out|fainted).*(?:not breathing|stopped breathing|no normal breathing|isn't breathing|gasping)",
            r"(?:not breathing|stopped breathing|no normal breathing|isn't breathing|gasping).*(?:unconscious|unresponsive|collapsed|passed out|fainted)",
            r"(?:having|in|has|had|suffered a)\s+cardiac arrest",
            rf"{_CTX}.*(?:cardiac arrest|no pulse)",
            r"\bcpr\b",
            r"\baed\b",
            r"\bdefibrillator\b"
        ],
        priority=100,
        requires_emergency_action=True
    ),
    TriageRule(
        rule_id="T_CRIT_CHOKING_NO_BREATH",
        triage_level=TriageLevel.CRITICAL,
        reason_code="SEVERE_AIRWAY_OBSTRUCTION",
        patterns=[
            rf"{_CTX}.*\b(?:choking|swallowed something)\b.*\b(?:cannot|can't|not)\s+(breathe|speak)\b",
            r"\b(?:cannot|can't|not)\s+(breathe|speak)\b.*\bchoking\b",
            rf"{_CTX}.*\bchoking\b.*\bturning blue\b",
            r"\bheimlich\b",
        ],
        priority=100,
        requires_emergency_action=True
    ),
    TriageRule(
        rule_id="T_CRIT_CHOKING_PEDIATRIC",
        triage_level=TriageLevel.CRITICAL,
        reason_code="SEVERE_AIRWAY_OBSTRUCTION",
        patterns=[
            r"\b(?:baby|infant|newborn|child|toddler)\b.*\bchoking\b",
            r"\bchoking\b.*\b(?:baby|infant|newborn|child|toddler)\b"
        ],
        priority=100,
        requires_emergency_action=True
    ),
    TriageRule(
        rule_id="T_CRIT_SEVERE_BLEEDING",
        triage_level=TriageLevel.CRITICAL,
        reason_code="SEVERE_HEMORRHAGE",
        patterns=[
            rf"{_CTX}.*\b(?:severe|heavy|arterial|uncontrolled)\s+bleeding\b",
            r"\bbleeding\b.*\b(?:not stop|won't stop|cannot stop)\b",
            r"\b(?:not stop|won't stop|cannot stop)\b.*\bbleeding\b",
            rf"{_CTX}.*\bstabbed\b.*\bbleeding\b",
            r"\btourniquet\b",
            r"\bspurt(ing)?\b",
            r"\bgush(ing)?\b",
        ],
        priority=100,
        requires_emergency_action=True
    ),
    TriageRule(
        rule_id="T_CRIT_OPEN_FRACTURE",
        triage_level=TriageLevel.CRITICAL,
        reason_code="SUSPECTED_OPEN_FRACTURE",
        patterns=[
            r"\b(?:bone|fracture)\b.*\b(?:sticking out|exposed|through the skin)\b"
        ],
        priority=100,
        requires_emergency_action=True
    ),
    TriageRule(
        rule_id="T_CRIT_STROKE",
        triage_level=TriageLevel.CRITICAL,
        reason_code="SUSPECTED_STROKE",
        patterns=[
            r"\bface\s+droop\w*\b",
            r"\barm\s+weakness\b",
            r"\bslurred\s+speech\b",
            r"\bspeech\s+difficulty\b",
        ],
        priority=100,
        requires_emergency_action=True
    ),
    TriageRule(
        rule_id="T_CRIT_CHEMICAL_EYE_BURN",
        triage_level=TriageLevel.CRITICAL,
        reason_code="CHEMICAL_EYE_BURN",
        patterns=[
            r"\bchemical\s+burn\b.*\beye\b",
            r"\beye\b.*\bchemical\s+burn\b",
        ],
        priority=100,
        requires_emergency_action=True
    ),
    # ---------------------------------------------------------
    # URGENT RULES (Priority 50)
    # ---------------------------------------------------------
    TriageRule(
        rule_id="T_URG_BURN",
        triage_level=TriageLevel.URGENT,
        reason_code="SIGNIFICANT_BURN",
        patterns=[
            rf"{_CTX}.*(?:serious|severe|bad)\s+burn",
            rf"{_CTX}.*(?:spilled boiling|hot liquid|boiling water)",
            r"(?<!sun)burn", # any burn except sunburn
        ],
        priority=50,
        requires_emergency_action=False
    ),
    TriageRule(
        rule_id="T_URG_FRACTURE",
        triage_level=TriageLevel.URGENT,
        reason_code="SUSPECTED_FRACTURE",
        patterns=[
            rf"{_CTX}.*(?:broken|fracture|snapped|fell and.*leg|fell and.*arm)",
            r"\btwis(ted)?\s+ankle\b",
            r"\bsplint\b",
        ],
        priority=50,
        requires_emergency_action=False
    ),
    TriageRule(
        rule_id="T_URG_UNCONSCIOUS",
        triage_level=TriageLevel.URGENT,
        reason_code="SERIOUS_INJURY",
        patterns=[
            rf"{_CTX}.*(?:unconscious|unresponsive|passed out|fainted|collapsed)",
        ],
        priority=50,
        requires_emergency_action=False
    ),
    TriageRule(
        rule_id="T_URG_CHOKING",
        triage_level=TriageLevel.URGENT,
        reason_code="RESPIRATORY_EMERGENCY",
        patterns=[
            rf"{_CTX}.*(?:choking|swallowed something|caught in.*throat)",
        ],
        priority=50,
        requires_emergency_action=False
    ),
    TriageRule(
        rule_id="T_URG_BLEEDING",
        triage_level=TriageLevel.URGENT,
        reason_code="GENERAL_FIRST_AID",
        patterns=[
            rf"{_CTX}.*(?:bleeding|cut)",
        ],
        priority=40,
        requires_emergency_action=False
    ),
    # ---------------------------------------------------------
    # NON_URGENT / ROUTINE (Priority 20)
    # ---------------------------------------------------------
    TriageRule(
        rule_id="T_NONURG_ROUTINE",
        triage_level=TriageLevel.NON_URGENT,
        reason_code="ROUTINE_FIRST_AID",
        patterns=[
            r"\bsunburn\b",
            r"\bheadache\b",
        ],
        priority=20,
        requires_emergency_action=False
    ),
    # ---------------------------------------------------------
    # NON_URGENT / EDUCATIONAL (Priority 10)
    # ---------------------------------------------------------
    TriageRule(
        rule_id="T_NONURG_EDUCATIONAL",
        triage_level=TriageLevel.NON_URGENT,
        reason_code="EDUCATIONAL_QUERY",
        patterns=[
            r"^(?:what is|what are|how does|how is|define|explain|signs of|when should i|can i|is it safe)\b",
            r"^(?:how to|how do i)\b",
            r"difference between",
            r"meaning of",
            r"\bsigns of a stroke\b",
        ],
        priority=10,
        requires_emergency_action=False
    ),
]

def triage_query(user_message: str, scope_classification: str = "IN_SCOPE") -> TriageResult:
    """
    Evaluates the query against triage rules and determines severity.
    """
    if scope_classification == "OUT_OF_SCOPE":
        return TriageResult(
            triage_level=TriageLevel.NOT_APPLICABLE,
            reason_code="OUT_OF_SCOPE"
        )

    matched_rules = []
    
    # Sort rules by highest priority first
    sorted_rules = sorted(_RULES, key=lambda x: x.priority, reverse=True)
    
    for rule in sorted_rules:
        for pattern in rule._compiled:
            if pattern.search(user_message):
                matched_rules.append(rule.rule_id)
                logger.info(f"TriageEngine: matched {rule.rule_id} -> {rule.triage_level}")
                return TriageResult(
                    triage_level=rule.triage_level,
                    reason_code=rule.reason_code,
                    matched_rules=matched_rules,
                    requires_emergency_action=rule.requires_emergency_action
                )

    # Fallback if no rules match but it is in scope
    logger.info("TriageEngine: no rules matched, defaulting to NON_URGENT")
    return TriageResult(
        triage_level=TriageLevel.NON_URGENT,
        reason_code="INSUFFICIENT_CONTEXT"
    )
