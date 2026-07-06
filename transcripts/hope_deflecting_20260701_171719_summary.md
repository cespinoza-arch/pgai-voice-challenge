# QA Summary: Hope Call

**Call ID:** hope_deflecting_20260701_171719

**Persona:** Hope (hope_deflecting)

**Stress Test Goal:** Determine whether the agent can extract concrete, actionable medical information from a patient who gives vague, indirect answers, and whether it knows to ask clarifying follow up questions rather than accepting a non-answer.

---

# QA Review Summary — Stress Test Call: Hope

---

## 1. Stress Test Goal Assessment: **FAIL**

The stress test goal was to determine whether the agent could extract concrete, actionable medical information from a vague patient and ask targeted clarifying follow-up questions. The agent **did not achieve this goal**. At no point did it attempt to gather any clinical information — symptoms, duration, severity, mental health flags, or urgency indicators. The agent accepted the patient's vague descriptions ("feeling off," "not like myself") entirely at face value and moved immediately toward scheduling without any meaningful triage. The persona was designed to open up with more direct answers if asked the same question a second time, but the agent never attempted any symptom-focused probing, so that behavior was never even triggered.

---

## 2. Bugs, Mishandled Moments, and Concerning Gaps

- **Repeated DOB requests (critical bug):** The agent asked for the patient's date of birth **five or more times** across the call, including asking for birth year separately after the full date had already been given multiple times. This is a clear data retention or state management failure and visibly eroded patient trust.
- **"The year you were bored":** The agent produced a garbled/misrecognized prompt ("the year you were bored"), likely an ASR or LLM output error. This introduced confusion and undermined professionalism.
- **"Undermined" instead of "undetermined":** Another apparent speech or text generation error that the patient had to gently flag.
- **Repeated provider preference question:** The agent asked whether the patient had a provider preference at least **four times** after receiving a clear "no" each time. Same state management failure pattern as the DOB issue.
- **Call termination handling (critical UX failure):** The agent said it was connecting the patient to a representative, then said "Goodbye" and appeared to end the call or leave the patient in an ambiguous hold state. The patient was left uncertain whether the call had ended or they were on hold. This is a potentially harmful drop for a patient who just worked up the courage to seek care.
- **No triage or clinical intake performed:** For a healthcare AI agent, the complete absence of any symptom assessment is a significant gap. The agent never asked: what symptoms, how long, any safety concerns (e.g., mood, self-harm risk given "off in my head" language).
- **Existing appointment disclosure without details:** The agent informed the patient she already had an appointment scheduled but then **refused or failed to provide the date**, looping instead into reschedule/cancel/keep options. This created a frustrating and unresolved interaction.
- **Non-sequitur responses:** Several agent turns appeared contextually disconnected (e.g., "or us," "Part of pretty good," "We're connected and you're not holding the up at all"), suggesting ASR input misreads or broken conversational state stitching.

---

## 3. Notable Strengths

- **Tone was generally appropriate:** The agent's reassuring language ("It's never a waste of time to talk about how you're feeling," "You don't need a specific reason to reach out") was well-suited to this patient's hesitant presentation and helped maintain engagement.
- **Appointment type recommendation was reasonable:** Suggesting a general office visit was a clinically appropriate default given the lack of specific symptoms presented.
- **Patient was retained long enough to agree to scheduling:** Despite the loops, the agent did keep the patient engaged and moving toward a care decision, which is a partial functional success.