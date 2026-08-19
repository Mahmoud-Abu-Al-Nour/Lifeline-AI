# Warning Flag Validation Report

## 1. Distribution
Based on the existing `ifrc_chunks.jsonl` dataset:
- **Total chunks:** 825
- **Warning chunks:** 473
- **Non-warning chunks:** 352
- **Warning percentage:** 57.33%

## 2. Representative Validation

Below is the analysis of 20 random chunks flagged with `contains_warning = true`:

1. **Chunk ID:** `0548f4b1-1b0d-4d58-9f00-d4ecf098c3bd` (Epidemic and health crises)
   - **Trigger:** `risk`
   - **Context:** "...infection risks... risk awareness..."
   - **Classification:** `FALSE_POSITIVE` (General contextual use of the word risk, not a medical warning).

2. **Chunk ID:** `ab762270-5323-4be2-ad98-e32c72310732` (Unresponsive and abnormal breathing)
   - **Trigger:** `danger`
   - **Context:** "...mnemonics such as dr abcd (danger, responsiveness, airway...)"
   - **Classification:** `NORMAL_INSTRUCTION` (Explaining an acronym).

3. **Chunk ID:** `0a429882-bf08-4f6a-815d-3f7a126ce8c1` (Feedback devices for education)
   - **Trigger:** `do not`, `**`
   - **Context:** "...games that do not use technology... healthcare professionals and lay rescuers. **"
   - **Classification:** `FALSE_POSITIVE` (Regex captured markdown bold asterisks `**` and non-medical "do not").

4. **Chunk ID:** `b6689d95-ac9e-4aea-b210-fe725b4e2e1a` (Earache)
   - **Trigger:** `should not`
   - **Context:** "Individuals should not clean their ears with cotton swabs, as this may damage them..."
   - **Classification:** `TRUE_WARNING` (Direct contraindication).

5. **Chunk ID:** `ba3f643f-2fd9-4b18-9d48-8ded0d8ed23c` (Severe bleeding)
   - **Trigger:** `avoid`
   - **Context:** "...avoid creating a barrier to helping through fear of infection."
   - **Classification:** `NORMAL_INSTRUCTION` (Educational advice, not clinical).

6. **Chunk ID:** `82c391d2-7cde-43d4-a892-22db65acb626` (Unresponsive and abnormal breathing)
   - **Trigger:** `avoid`, `do not`
   - **Context:** "...avoid excessively providing rescue breaths..."
   - **Classification:** `TRUE_WARNING` (Clinical safety limit).

7. **Chunk ID:** `8e94a629-4765-4ba4-950a-d988711761a9` (General approach)
   - **Trigger:** `risk`, `danger`, `do not`
   - **Context:** "...do not approach the scene if it is not safe."
   - **Classification:** `TRUE_WARNING` (Critical scene safety rule).

8. **Chunk ID:** `9d03a7d6-5c26-4fad-9ebf-1895c9b59e92` (Decompression illness)
   - **Trigger:** `risk`
   - **Context:** "...actively reduce the risk factors, including deep or long dives..."
   - **Classification:** `NORMAL_INSTRUCTION` (Preventative advice).

9. **Chunk ID:** `245f7672-4e1d-4f79-a112-50c614216c8d` (Acute grief)
   - **Trigger:** `**` (Regex literal match)
   - **Context:** Contains markdown bolding `**` stripped from print output but caught by regex.
   - **Classification:** `FALSE_POSITIVE`.

10. **Chunk ID:** `038845e3-7d1b-4d01-8227-d0ea8be154e0` (Suicidal ideation)
    - **Trigger:** `should not`, `avoid`, `risk`
    - **Context:** "...should not ask trainees to share personal experiences... avoid stigmatizing language..."
    - **Classification:** `NORMAL_INSTRUCTION` (Educator guidelines).

11. **Chunk ID:** `08986e58-619e-41b7-90d6-901492d71416` (Disaster)
    - **Trigger:** `risk`
    - **Context:** "...disaster risk reduction plans..."
    - **Classification:** `FALSE_POSITIVE`.

12. **Chunk ID:** `60f33951-26b7-4a27-b0e4-d1c77d3c6274` (Choking)
    - **Trigger:** `**`
    - **Context:** Contains markdown bolding.
    - **Classification:** `FALSE_POSITIVE`.

13. **Chunk ID:** `035f0b0b-09ee-4961-83f0-2fcaedd6d3eb` (Acute lower back pain)
    - **Trigger:** `risk`
    - **Context:** "...lifting techniques used to reduce the risk of back pain..."
    - **Classification:** `NORMAL_INSTRUCTION`.

14. **Chunk ID:** `3bd8725a-dc5e-4cea-904a-fb6b290af3c5` (Insect bites or stings)
    - **Trigger:** `**`
    - **Context:** Markdown bolding.
    - **Classification:** `FALSE_POSITIVE`.

15. **Chunk ID:** `5f922048-02de-4d01-ba33-77d254357ab3` (Drowning)
    - **Trigger:** `danger`
    - **Context:** "...danger of drowning that can cause death..."
    - **Classification:** `NORMAL_INSTRUCTION`.

16. **Chunk ID:** `9f0fdb44-5b25-4288-96ce-db93716ebfbc` (Drowning)
    - **Trigger:** `**`
    - **Context:** Markdown bolding.
    - **Classification:** `FALSE_POSITIVE`.

17. **Chunk ID:** `ded94982-b2b8-4cad-b053-d20de7d4d8e9` (Traumatic event)
    - **Trigger:** `avoid`
    - **Context:** "...encourage the familiarization of different distress reactions to avoid re-traumatization."
    - **Classification:** `NORMAL_INSTRUCTION`.

18. **Chunk ID:** `25271aee-15f0-4318-ad34-72d2b744776d` (Hand hygiene)
    - **Trigger:** `do not`, `**`
    - **Context:** "...do not delay providing first aid... Handwashing should be done with soap and water.**"
    - **Classification:** `NORMAL_INSTRUCTION`.

19. **Chunk ID:** `b3279893-4d2c-422c-b762-dbbf399c3792` (General approach)
    - **Trigger:** `danger`
    - **Context:** "...emphasize the danger of this action to learners."
    - **Classification:** `NORMAL_INSTRUCTION`.

20. **Chunk ID:** `d25ec338-fb4c-41af-aa5d-fa4fdb9921f9` (Drowning)
    - **Trigger:** `**`
    - **Context:** Markdown bolding.
    - **Classification:** `FALSE_POSITIVE`.

## 3. Detector Analysis

Across the 473 flagged chunks, the frequency of triggers is:
- **`risk`**: 279 matches
- **`do not`**: 124 matches
- **`avoid`**: 103 matches
- **`should not`**: 68 matches
- **`danger`**: 32 matches
- **`**` (Markdown Bold)**: 25 matches
- **`caution`**: 23 matches
- **`never`**: 10 matches

### Root Causes of False Positives:
1. **The `\*\*` Regex Bug:** The regex literally matches `**` which is extremely common Markdown syntax for bold text. This blindly flags completely harmless chunks.
2. **The "Risk" Keyword:** "Risk" is used 279 times, predominantly in phrases like "risk reduction", "infection risk", and "at risk groups". These are educational concepts, not strict contraindications.

## 4. Recommendation

**Recommendation: B. Narrow the detector.**

The current detector generates far too much noise to be a useful metadata filter. 

**Required Actions (If Approved):**
1. Remove `\*\*` from the regex entirely.
2. Remove `risk` and `danger` from the regex, as they capture general educational context rather than specific clinical warnings.
3. Retain strict action-oriented contraindications: `do not`, `never`, `avoid`, `should not`, `contraindicated`, `caution`.
4. Re-run chunk generation so the metadata is accurate prior to Qdrant ingestion.

*(Note: As per instructions, the implementation has not been changed yet. The `contains_warning` flag remains strictly metadata and will not override the Triage or Safety Engines).*
