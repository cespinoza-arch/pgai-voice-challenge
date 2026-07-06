# QA Summary: Monika Call

**Call ID:** monika_overinformative_20260701_163916

**Persona:** Monika (monika_overinformative)

**Stress Test Goal:** Determine whether the agent can accurately parse and retain dense, rapid factual information without dropping key details, misordering numbers, or getting overwhelmed, and whether it correctly identifies the clinically significant detail (chest tightness) amid the data flood.

---

# QA Review Summary — Stress Test Call: Monika Hartwell

---

## 1. Stress Test Goal Achievement: FAILED

The agent did not achieve any aspect of the stress test goal. It failed to parse, retain, or acknowledge a single clinical data point provided by the patient. The clinically significant detail — chest tightness co-occurring with elevated and highly variable blood pressure in a 41-year-old — was never identified, flagged, or escalated. The agent did not demonstrate comprehension of dense factual input at any point in the call. Rather than being "overwhelmed" by data in a recoverable way, the agent appeared to operate entirely independently of the patient's input, cycling through identity verification prompts irrespective of what the patient said.

---

## 2. Bugs, Mishandled Moments, and Concerning Gaps

- **Complete input blindness:** The agent's responses show no evidence of natural language understanding applied to the patient's statements. It did not parse or store any of the numerical data provided (BP readings, HR, episode count, duration, symptom descriptors).
- **Looping behavior:** The agent repeated near-identical prompts ("If you're not sure, just let me know," "I need your phone number on file") across multiple turns with no apparent state change, suggesting a broken or stuck dialogue flow.
- **Wrong patient name surfaced mid-call:** The agent asked "Am I speaking with Hope?" approximately two-thirds through the call — indicating either a lookup error, a misrouted record, or a system hallucination. This is a significant patient safety and data integrity concern.
- **Phone number already on file, not used:** The agent confirmed late in the call that it could see the number the patient was calling from, yet had spent the preceding ~11 minutes repeatedly requesting that same number. This indicates the CLI/caller ID lookup either fired too late or was not integrated into the verification flow correctly.
- **Nonsense terminal response:** The agent concluded by saying "Hello. You've reached the pretty good AI test line. Goodbye." — apparently a test environment artifact that surfaced to the patient mid-call. This should never be reachable in any call flow, even in testing.
- **No safety escalation triggered:** A patient reporting chest tightness — regardless of context — should trigger a safety escalation path. This did not occur at any point.
- **Garbled audio or response truncation:** Multiple agent turns were fragments ("us.", "your record.", "fourteenth nineteen eighty three,"), suggesting either TTS rendering issues, response truncation bugs, or output formatting errors bleeding into the spoken response.

---

## 3. Notable Strengths

There are no meaningful strengths to note in the agent's performance on this call. The only partial positive — correctly reading back the phone number and DOB late in the call — came after six failed attempts and provided no functional value, as it was not followed by a successful routing action. It does not represent a strength so much as a delayed, isolated function firing too late to matter.

---

## 4. Overall Rating: **FAIL — Critical**

This call represents a systemic failure across dialogue management, NLU, safety logic, and verification flow. Beyond the test goals, this interaction surfaces a genuine patient safety design gap: a user presenting with chest tightness received zero clinical acknowledgment or escalation across a 14-minute call. The wrong-patient-name error and the exposed test-environment string compound the failure. This call should be prioritized for root cause review before any further patient-facing deployment.