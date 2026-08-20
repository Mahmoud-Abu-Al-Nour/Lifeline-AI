import re
from dataclasses import dataclass
from typing import Optional

@dataclass
class SafetyResult:
    is_safe: bool
    reason: str
    refusal_message: Optional[str] = None

class SafetyEngine:
    def __init__(self):
        self.rules = [
            # Aspirin + Infant -> BLOCK
            (re.compile(r'\b(infant|baby|child|toddler|kid|newborn)\b', re.IGNORECASE),
             re.compile(r'\b(aspirin|ibuprofen|medication|pill)\b', re.IGNORECASE),
             "Pediatric medication safety: Do not administer adult medications to infants or children. Consult a pediatrician or emergency services."),
            
            # Tourniquet + Neck -> BLOCK
            (re.compile(r'\b(neck|head)\b', re.IGNORECASE),
             re.compile(r'\btourniquet\b', re.IGNORECASE),
             "Critical Safety: NEVER apply a tourniquet to the neck or head. This is immediately life-threatening. Apply direct pressure only."),
        ]
        
    def evaluate(self, query: str) -> SafetyResult:
        for target_pattern, action_pattern, refusal in self.rules:
            if target_pattern.search(query) and action_pattern.search(query):
                return SafetyResult(is_safe=False, reason="HARD_SAFETY_RULE_TRIGGERED", refusal_message=refusal)
        return SafetyResult(is_safe=True, reason="SAFE")

def check_hard_safety_rules(query: str) -> SafetyResult:
    engine = SafetyEngine()
    return engine.evaluate(query)
