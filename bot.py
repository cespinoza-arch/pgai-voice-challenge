"""
bot.py
Core conversation logic for the Pretty Good AI voice bot challenge.

Responsibilities:
- Randomly select a patient persona from scenarios/
- Maintain conversation state for the duration of a call
- Use the Anthropic Claude API to generate the patient's next line of dialogue
  based on the persona's system prompt and the live conversation transcript
- At the end of a call, save the transcript, save a reference to the audio
  recording, and generate an AI written bug/notes summary of the call
"""

import os
import json
import random
import datetime
from pathlib import Path

from anthropic import Anthropic
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
CLAUDE_MODEL = "claude-sonnet-4-6"

SCENARIOS_DIR = Path(__file__).parent / "scenarios"
TRANSCRIPTS_DIR = Path(__file__).parent / "transcripts"
RECORDINGS_DIR = Path(__file__).parent / "recordings"

TRANSCRIPTS_DIR.mkdir(exist_ok=True)
RECORDINGS_DIR.mkdir(exist_ok=True)

client = Anthropic(api_key=ANTHROPIC_API_KEY)


class PatientBot:
    """
    Wraps a single simulated patient call: persona selection, conversation
    state, response generation, and end-of-call artifact creation.
    """

    def __init__(self, persona_id: str = None):
        self.persona = self._load_persona(persona_id)
        self.call_id = self._generate_call_id()
        self.conversation = []  # list of {"role": "agent"/"patient", "text": str}
        self.started_at = datetime.datetime.now()

    # ------------------------------------------------------------------
    # Persona loading
    # ------------------------------------------------------------------

    def _load_persona(self, persona_id: str = None) -> dict:
        """
        Loads a persona JSON from scenarios/. If persona_id is None,
        picks one at random. Raises if the scenarios folder is empty
        or the requested persona does not exist.
        """
        all_files = sorted(SCENARIOS_DIR.glob("*.json"))
        if not all_files:
            raise FileNotFoundError(
                f"No persona scenario files found in {SCENARIOS_DIR}"
            )

        if persona_id:
            match = SCENARIOS_DIR / f"{persona_id}.json"
            if not match.exists():
                raise FileNotFoundError(f"Persona '{persona_id}' not found")
            chosen_file = match
        else:
            chosen_file = random.choice(all_files)

        with open(chosen_file, "r", encoding="utf-8") as f:
            persona = json.load(f)

        print(f"[bot] Selected persona: {persona['name']} ({persona['persona_id']})")
        return persona

    def _generate_call_id(self) -> str:
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{self.persona['persona_id']}_{timestamp}"

    # ------------------------------------------------------------------
    # Conversation handling
    # ------------------------------------------------------------------

    TTS_INSTRUCTION = (
        "IMPORTANT: This text will be spoken aloud by a text-to-speech engine. "
        "Never use asterisks or stage directions like *coughs*, *laughs*, or *pauses*. "
        "Instead write naturally spoken equivalents: "
        "a cough becomes 'ahem' or 'excuse me' followed by the next thought, "
        "a quiet laugh becomes 'heh' or 'ha' written directly in the sentence, "
        "a pause becomes a trailing thought or natural hesitation in the words themselves. "
        "Write only spoken words, exactly as they would sound out loud."
    )

    def opening_line(self) -> str:
        prompt = (
            f"{self.persona['system_prompt']}\n\n"
            f"{self.TTS_INSTRUCTION}\n\n"
            "The call has just connected and the healthcare agent has "
            "answered. Say your opening line as the patient, the way you "
            "would naturally start the call. Keep it brief, 1 to 2 sentences."
        )

        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=150,
            messages=[{"role": "user", "content": prompt}],
        )

        line = self._clean_for_tts(self._extract_text(response))
        self._log_turn("patient", line)
        return line

    def respond_to_agent(self, agent_text: str) -> str:
        self._log_turn("agent", agent_text)

        history_block = self._format_history_for_prompt()

        prompt = (
            f"{self.persona['system_prompt']}\n\n"
            f"{self.TTS_INSTRUCTION}\n\n"
            "Here is the conversation so far on this phone call:\n\n"
            f"{history_block}\n\n"
            "Respond as the patient with your next line of dialogue. "
            "Keep it conversational and natural length, matching your "
            "established personality. Do not include any labels like "
            "'Patient:' in your response, just the spoken line itself."
        )

        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=200,
            messages=[{"role": "user", "content": prompt}],
        )

        line = self._clean_for_tts(self._extract_text(response))
        self._log_turn("patient", line)
        return line

    def _format_history_for_prompt(self) -> str:
        lines = []
        for turn in self.conversation:
            speaker = "Agent" if turn["role"] == "agent" else "Patient (you)"
            lines.append(f"{speaker}: {turn['text']}")
        return "\n".join(lines)

    def _log_turn(self, role: str, text: str):
        self.conversation.append({
            "role": role,
            "text": text,
            "timestamp": datetime.datetime.now().isoformat(),
        })

    @staticmethod
    def _clean_for_tts(text: str) -> str:
        """
        Safety net: strips any asterisk-wrapped stage directions that
        Claude generates despite instructions, so they never reach ElevenLabs.
        e.g. *coughs quietly* or *pauses* get removed entirely.
        """
        import re
        # Remove anything between asterisks including the asterisks
        text = re.sub(r'\*[^*]+\*', '', text)
        # Clean up any double spaces left behind
        text = re.sub(r'  +', ' ', text).strip()
        return text

    @staticmethod
    def _extract_text(response) -> str:
        """Pulls plain text out of a Claude API response object."""
        parts = [block.text for block in response.content if block.type == "text"]
        return " ".join(parts).strip()

    # ------------------------------------------------------------------
    # End of call: transcript, audio reference, AI summary
    # ------------------------------------------------------------------

    def end_call(self, recording_path: str = None) -> dict:
        """
        Call this once the call ends. Saves the transcript to disk,
        records the path to the saved audio file, and generates an
        AI written bug/notes summary of the call via Claude.

        Returns a dict with paths to the saved transcript and summary,
        useful for server.py to reference or display afterward.
        """
        ended_at = datetime.datetime.now()

        transcript_path = self._save_transcript()
        summary_text = self._generate_summary()
        summary_path = self._save_summary(summary_text)

        result = {
            "call_id": self.call_id,
            "persona": self.persona["name"],
            "started_at": self.started_at.isoformat(),
            "ended_at": ended_at.isoformat(),
            "transcript_path": str(transcript_path),
            "summary_path": str(summary_path),
            "recording_path": recording_path,
        }

        print(f"[bot] Call ended. Transcript saved to {transcript_path}")
        print(f"[bot] Summary saved to {summary_path}")
        if recording_path:
            print(f"[bot] Recording saved to {recording_path}")
        else:
            print("[bot] No recording path provided.")

        return result

    def _save_transcript(self) -> Path:
        path = TRANSCRIPTS_DIR / f"{self.call_id}_transcript.json"
        data = {
            "call_id": self.call_id,
            "persona": self.persona["name"],
            "persona_id": self.persona["persona_id"],
            "stress_test_goal": self.persona.get("stress_test_goal", ""),
            "started_at": self.started_at.isoformat(),
            "conversation": self.conversation,
        }
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return path

    def _generate_summary(self) -> str:
        """
        Asks Claude to act as a QA reviewer and produce a bug/notes
        summary of the call, evaluating the healthcare agent's
        performance against the persona's specific stress test goal.
        """
        history_block = self._format_history_for_prompt()

        prompt = (
            "You are a QA reviewer analyzing a test call made to a healthcare "
            "AI agent. A simulated patient persona called the agent's phone "
            "line to stress test its behavior. Below is the persona's "
            "background, the specific stress test goal for this call, and "
            "the full call transcript.\n\n"
            f"Persona: {self.persona['name']}\n"
            f"Personality traits: {', '.join(self.persona.get('personality_traits', []))}\n"
            f"Stress test goal: {self.persona.get('stress_test_goal', 'N/A')}\n\n"
            f"Transcript:\n{history_block}\n\n"
            "Write a concise QA summary covering:\n"
            "1. Did the agent achieve the stress test goal, briefly explain why or why not\n"
            "2. Any bugs, mishandled moments, or concerning gaps in the agent's responses\n"
            "3. Notable strengths in how the agent handled this persona\n"
            "4. An overall pass/fail or rating for this call\n"
            "Keep the summary clear and structured, written for an engineering team reviewing test results."
        )

        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=800,
            messages=[{"role": "user", "content": prompt}],
        )

        return self._extract_text(response)

    def _save_summary(self, summary_text: str) -> Path:
        path = TRANSCRIPTS_DIR / f"{self.call_id}_summary.md"
        header = (
            f"# QA Summary: {self.persona['name']} Call\n\n"
            f"**Call ID:** {self.call_id}\n\n"
            f"**Persona:** {self.persona['name']} ({self.persona['persona_id']})\n\n"
            f"**Stress Test Goal:** {self.persona.get('stress_test_goal', 'N/A')}\n\n"
            "---\n\n"
        )
        with open(path, "w", encoding="utf-8") as f:
            f.write(header + summary_text)
        return path


if __name__ == "__main__":
    # Simple local test of the conversation logic without any telephony.
    # Run this directly to sanity check persona loading and Claude responses
    # before wiring up the full Twilio/Deepgram/ElevenLabs pipeline.
    bot = PatientBot()
    print("\n--- Opening line ---")
    print(bot.opening_line())

    print("\n--- Simulated agent reply ---")
    test_reply = "Hi, thanks for calling. Can you tell me a bit about what's going on today?"
    print(f"Agent: {test_reply}")
    print(f"Patient: {bot.respond_to_agent(test_reply)}")

    print("\n--- Ending call and generating summary ---")
    result = bot.end_call(recording_path=None)
    print(result)