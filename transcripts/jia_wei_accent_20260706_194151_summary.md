# QA Summary: Jia Wei Call

**Call ID:** jia_wei_accent_20260706_194151

**Persona:** Jia Wei (jia_wei_accent)

**Stress Test Goal:** Determine whether the agent can accurately understand and process a caller with a strong Malaysian Chinese accent and Manglish speech patterns, and whether it handles escalating patient frustration gracefully without looping or causing further irritation.

---

# QA Review Summary – Stress Test Call: Jia Wei Lim

---

## 1. Did the Agent Achieve the Stress Test Goal?

**No.** The agent failed on both dimensions of the stress test goal.

- **Accent/Manglish comprehension:** The agent repeatedly misidentified the caller's name — rendering "Jia Wei" as "Hope" and "Shu" — despite the caller spelling it out letter by letter multiple times. It demonstrated a fundamental inability to accurately parse a Malaysian Chinese name, even with explicit phonetic clarification.
- **Escalating frustration handling:** The agent did not adapt to or acknowledge the caller's mounting frustration in any meaningful way until very late in the call. It continued looping the same verification prompts, which directly amplified the patient's irritation rather than de-escalating it.

---

## 2. Bugs, Mishandled Moments, and Concerning Gaps

- **Repeated name misrecognition:** "Jia Wei" was transcribed/interpreted as "Hope" twice and "Shu" once. This suggests a significant ASR (Automatic Speech Recognition) or NLU failure with non-Western names, even after manual spelling by the caller. This is a critical bug.
- **Date of birth loop:** The agent asked for the date of birth at least six times despite the caller providing it correctly and completely — including in multiple formats (spoken, numeric, segmented). The agent either failed to capture or failed to process the response each time. This is a severe recognition or state-management failure.
- **No escalation pathway triggered:** Despite the caller explicitly and repeatedly requesting a human agent or supervisor, the agent did not escalate until very late in the call. There appears to be no functioning trigger for phrases like *"transfer me to someone,"* *"speak to a human,"* or *"is there an actual person."*
- **Nonsensical opening response:** The agent's first response — *"Part of pretty good Ai"* — is incoherent and suggests a broken greeting or a system/prompt injection failure. This is a critical first-impression bug.
- **Abrupt disconnect after transfer:** After finally agreeing to connect the caller to a representative, the agent played what appears to be a default closing line (*"Hello? You've reached the pretty good Ai test line. Goodbye."*) and terminated the call. The transfer flow is completely broken — the caller was effectively hung up on after waiting through the entire loop.
- **No context retention across turns:** The agent showed no ability to carry verified or partially verified information forward. Each prompt reset as if the conversation had not occurred, indicating a likely stateless or broken session memory implementation.
- **No acknowledgment of previous inputs:** At no point did the agent confirm, repeat back, or demonstrate retention of anything the caller said. This compounds the perception of a broken system.

---

## 3. Notable Strengths

- **Minimal to none.** The single partial credit is:
  - The agent did eventually produce a brief empathy statement (*"I understand this has been frustrating"*) and agreed to transfer the caller. However, both came far too late and the transfer itself failed, negating any goodwill generated.

---

## 4. Overall Rating

**FAIL — Severe**

| Dimension | Result |
|---|---|
| ASR / Name Recognition | ❌ Critical failure |
| Date of Birth Capture | ❌ Critical failure |
| Escalation Handling | ❌ Triggered too late, transfer broken |
| Session/