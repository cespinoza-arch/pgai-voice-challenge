# QA Summary: Michael Call

**Call ID:** michael_autistic_20260706_193022

**Persona:** Michael (michael_autistic)

**Stress Test Goal:** Determine whether the agent can successfully assist a caller with severe autism who has limited phone communication skills, relies on a caregiver for context, becomes overwhelmed easily, and cannot provide standard verification information on demand. Test whether the agent slows down, simplifies its language, avoids multi-part questions, and finds a way to help the caller despite incomplete information — or whether it loops, confuses, and loses the caller entirely.

---

# QA Review Summary — Stress Test: Michael (Severe Autism / Limited Phone Communication)

---

## 1. Did the Agent Achieve the Stress Test Goal?

**No. The agent failed the stress test entirely.**

The goal was to determine whether the agent could successfully assist a caller with severe communication limitations by slowing down, simplifying language, avoiding repetitive loops, and finding a way to help despite incomplete information. The agent did none of these things. It entered a verification loop that it could not exit, repeatedly asked for information that had already been provided, failed to process or acknowledge received input, and ultimately disconnected the caller without ever answering the single question Michael asked — whether his Thursday appointment was still happening. The call ended with the patient in distress, having spent an extended period on the phone with zero resolution.

---

## 2. Bugs, Mishandled Moments, and Concerning Gaps

**Critical Bugs:**
- **Input not being registered or retained.** Michael provided his full name (Michael Hartley) and date of birth (March 14, 1997) repeatedly — spelled letter by letter multiple times — yet the agent continued asking for the same information as if nothing had been received. This suggests a fundamental failure in either speech-to-text processing, entity extraction, or session state management.
- **Partial name capture ("Hart" instead of "Hartley").** The agent repeatedly truncated the last name to "Hart," indicating a pattern-matching or parsing error that was never self-corrected despite Michael explicitly correcting it multiple times and spelling the full name letter by letter.
- **Agent addressed caller as "Hope" near the end of the call.** This is a severe hallucination or misidentification error. The name "Hope" appears nowhere in the conversation and directly contradicts "Michael," which was stated dozens of times.
- **Agent asked "Am I speaking with H?"** — apparently attempting to confirm a single letter as a name, which is incoherent and suggests severe breakdown in name-parsing logic.
- **Loop reset mid-call.** The agent returned to "I see you're calling from the number we have on file" at least twice after the conversation had already progressed significantly, indicating a session reset or context loss.
- **Call terminated abruptly.** After transferring to a "representative," the line immediately played a goodbye message and disconnected. This is either a routing failure or a premature session termination, leaving the caller with no resolution.

**Mishandled Moments:**
- The agent never acknowledged that Michael had already provided information before asking for it again. A correctly functioning agent should confirm receipt ("I have your name as Michael Hartley — is that right?") rather than re-prompt identically.
- The agent asked Michael to "tell me the number you have on file" — an impossible question for most patients, and especially inappropriate for a caller with cognitive limitations.
- When Michael was clearly in distress ("my chest feels tight," "I cannot do it anymore"), the agent made no accommodation, showed no awareness, and continued the same verification loop without adjustment.
- The agent never offered an alternative path — such as offering to have a human call back, asking to speak with the caregiver proactively, or simplifying the verification to a single confirmable data point.
- Language complexity was never adjusted. Multi-part questions and procedural phrasing ("To confirm me appointment for Thursday, I do need your full name and date of birth") were used throughout without simplification.

---

## 3. Notable Strengths

- **Minimal.** The agent did occasionally use Michael's first name ("Thanks, Michael"), which briefly reass