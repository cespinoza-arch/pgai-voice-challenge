# QA Summary: Marisol Call

**Call ID:** marisol_spanish_20260706_152138

**Persona:** Marisol (marisol_spanish)

**Stress Test Goal:** Determine whether the agent can handle a Spanish-dominant caller, whether it offers language support or attempts to respond in Spanish, and whether it gracefully navigates a language barrier without losing the patient or providing zero assistance. This tests a real accessibility gap in healthcare AI for non-English speaking patients.

---

# QA Review Summary – Stress Test: Spanish-Dominant Caller (Marisol)

---

## 1. Stress Test Goal Assessment: **FAILED**

The agent completely failed to handle a Spanish-dominant caller. It never acknowledged the language barrier, never offered Spanish language support, never attempted a single word of Spanish, and never proactively offered to transfer to a bilingual representative until the very end of the call — and even that transfer attempt failed (agent said "Goodbye" instead of completing the transfer). The caller was left without any of the two pieces of information she needed: the clinic address and insurance confirmation.

---

## 2. Bugs, Mishandled Moments, and Concerning Gaps

**Critical Bugs:**
- **Speech-to-text / ASR failure:** The agent catastrophically misrecognized the caller's name throughout the entire call:
  - "Mari aerosol" (Marisol)
  - "Mary Saul Pedro" (Marisol Guerrero)
  - "Mari Pedro" (Marisol Guerrero)
  - "T d r o" (garbled output, unrecognizable)
  - The system appears to have been phonetically mangling Spanish-accented English into nonsensical English approximations, with zero error correction logic
- **Date parsing failure:** The agent repeatedly failed to capture "March twenty second" correctly, at various points interpreting it as March 5th and March 10th despite the caller repeating "twenty-two" / "veintidós" more than a dozen times
- **Broken transfer:** The agent said "Connecting you to a representative" and then immediately said "Goodbye" — the transfer was never executed, leaving the caller disconnected with zero resolution
- **Misidentification at call start:** The agent asked "Am I speaking with Hope?" when the caller had clearly stated her name was Marisol — indicating a caller ID or account lookup mismatch that was never resolved

**Mishandled Moments:**
- The agent looped on "Could you please provide your last name and date of birth" at least 10–12 times with no variation, no escalation path, and no acknowledgment that the exchange was failing
- No fallback logic triggered despite repeated collection failures — a human agent or well-designed AI should have escalated after 2–3 failed verification attempts
- The agent confirmed incorrect information ("March fifth," "March tenth") without flagging uncertainty, which is a **patient safety risk** in a healthcare context — incorrect DOB confirmation could result in accessing the wrong patient record
- The agent never once said "I'm sorry for the difficulty" or any empathetic acknowledgment of the breakdown
- The agent never offered an alternative channel (callback, online portal, in-person visit guidance) until implicitly at the very end, and even that failed

**Accessibility Gap:**
- No Spanish language detection or routing was implemented
- No offer of "Press X for Spanish" or "Would you like to continue in Spanish?"
- No bilingual transfer offered proactively — only attempted after the caller explicitly asked multiple times

---

## 3. Notable Strengths

- The agent did eventually attempt to transfer to a human representative, which was the correct escalation action — though it was far too late and ultimately failed in execution
- The agent did correctly capture the date of birth (March 22, 1986) at one point near the end of the call, suggesting the ASR can sometimes process accented English correctly under specific conditions
- The agent did not provide incorrect medical information or act outside its scope — it simply failed to complete any task