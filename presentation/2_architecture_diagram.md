# Lifeline AI — Final Architecture Diagram

```mermaid
flowchart TD
    User([User Query]) --> AngularUI[Angular UI]
    AngularUI --> ScopeClass[Scope Classifier]
    
    ScopeClass -- "Non-Medical" --> OOS[Out of Scope Reject]
    ScopeClass -- "Medical" --> Triage[Rule-Based Triage Engine]
    
    Triage -- "NORMAL" --> Retrieval
    Triage -- "CRITICAL" --> EmergencyPath[EMERGENCY OVERRIDE PATH]
    
    EmergencyPath --> EmergencyContacts[Lookup Local Emergency Numbers]
    EmergencyPath --> Retrieval
    
    Retrieval --> Qdrant[(Qdrant Vector DB)]
    Qdrant -- "BGE-small Embeddings" --> Retrieval
    
    Retrieval -- "Score < 0.35" --> Fallback[Guardrail 2: Insufficient Evidence Fallback]
    Retrieval -- "Score >= 0.35" --> LLMGen[Gemini LLM Generation]
    
    LLMGen --> Guardrail3[Guardrail 3: Unsupported Claim Detection]
    
    Guardrail3 -- "Unsupported Claims" --> RetryFilter[Regenerate / Filter]
    RetryFilter --> Guardrail3
    
    Guardrail3 -- "Validated Citations" --> ResponseBuilder[Assemble Final Response]
    
    ResponseBuilder --> Response[Generated Answer]
    ResponseBuilder --> Media[Trusted Media / Video Embeds]
    ResponseBuilder --> Hospitals[Top 3 Nearest Hospitals]
    
    EmergencyContacts --> ResponseBuilder
```

### Critical Emergency Path
When the Triage Engine detects a **CRITICAL** scenario (e.g. Unconscious, Severe Bleeding), it triggers the Emergency Override Path. This bypasses standard flow assumptions and instantly appends Emergency Contacts to the Response Builder while forcing a high-priority context constraint into the LLM Generation step, ensuring immediate actionable advice is prioritized over background information.
