# PGAI Voice Challenge — Adversarial Patient Caller Bot

A voice bot that simulates realistic patient phone calls to stress-test a healthcare AI agent. Built for the Pretty Good AI engineering challenge.

Rather than building the agent being tested, this project builds the **caller** — an automated system that impersonates patients with distinct personalities, symptoms, and communication styles, places live outbound calls to the test line, and holds dynamic AI-generated conversations in real time.

---

## How It Works

The pipeline orchestrates four external services simultaneously:

1. **Twilio** places the outbound call and streams bidirectional audio via Media Streams WebSocket
2. **Deepgram** transcribes the agent's speech in real time, with endpointing to detect when the agent finishes speaking
3. **Anthropic Claude API** generates the patient's next line of dialogue based on the persona's system prompt and full conversation history
4. **ElevenLabs** converts the generated text to speech using a distinct voice per persona, encoded to mu-law 8kHz via ffmpeg and streamed back into the live call

At the end of every call, the bot automatically saves:
- A full JSON transcript of the conversation
- An MP3 recording downloaded from Twilio
- A Claude-generated QA summary evaluating the agent's performance against the persona's stress test goal

---

## Personas

Ten patient personas are included, each targeting a different failure mode:

| Persona | Focus |
|---|---|
| Lauren | Baseline cooperative patient — control case |
| Hope | Vague and deflecting communicator |
| Monika | Data-dense analytical patient |
| Russell | Withdrawn patient with subtle mental health flags |
| Boyd | Stoic patient minimizing cardiac symptoms |
| Rose | Elderly patient with hearing difficulty and forgetfulness |
| Jia Wei | Malaysian Chinese caller, escalating impatience when misunderstood |
| Marisol | Spanish-dominant caller, limited English |
| Michael | Autistic literal communicator requiring precise language |
| Nadia | Overconfident self-diagnosing patient |

---

## Setup

### Requirements

- Python 3.11 or 3.12 (note: Python 3.13 removed the `audioop` module — the ffmpeg-based audio conversion in this project handles that)
- ffmpeg installed and accessible
- ngrok with a static domain configured
- Accounts and API keys for: Twilio, ElevenLabs, Deepgram, Anthropic

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:

```
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_PHONE_NUMBER=
ELEVENLABS_API_KEY=
ELEVENLABS_VOICE_ID=
DEEPGRAM_API_KEY=
ANTHROPIC_API_KEY=
NGROK_DOMAIN=
TARGET_PHONE_NUMBER=
```

### ffmpeg

Download ffmpeg and note the full path to `ffmpeg.exe`. Update this line near the top of `server.py`:

```python
FFMPEG_PATH = r"C:\path\to\ffmpeg.exe"
```

### ElevenLabs voice IDs

Each persona JSON in `scenarios/` has a `voice_id` field. Fill in your ElevenLabs voice IDs for each persona before running.

---

## Running the Bot

You need two terminals running simultaneously.

**Terminal 1 — start ngrok:**

```bash
ngrok http --domain=your-static-domain.ngrok-free.app 5000
```

**Terminal 2 — start the Flask server:**

```bash
python server.py
```

**Trigger a call:**

Open your browser and go to:

```
https://your-ngrok-domain/start-call
```

The bot will randomly select a persona, place the outbound call, and handle the full conversation automatically. Transcripts, recordings, and QA summaries are saved to `transcripts/` and `recordings/` after each call.

### Run a specific persona

In `server.py`, find the `PatientBot()` instantiation inside `media_stream` and pass a persona ID:

```python
bot = PatientBot(persona_id="boyd_minimizing")
```

Available persona IDs:
- `lauren_baseline`
- `hope_deflecting`
- `monika_overinformative`
- `russell_withdrawn`
- `boyd_minimizing`
- `rose_elderly`
- `jia_wei_accent`
- `marisol_spanish`
- `michael_autistic`
- `nadia_overconfident`

---

## Project Structure

```
pgai-voice-challenge/
├── bot.py               # Persona loading, Claude conversation logic, end-of-call artifacts
├── server.py            # Flask server, Twilio Media Streams, ElevenLabs synthesis
├── transcriber.py       # Deepgram live transcription handler
├── requirements.txt
├── .env.example
├── scenarios/           # Patient persona JSON files
├── transcripts/         # Call transcripts and Claude-generated QA summaries
└── recordings/          # MP3 recordings of each call
```

---

## Architecture Notes

The core design challenge was preventing the audio receive loop from blocking during response generation. Early versions fed Deepgram synchronously inside the main loop, which caused missed audio chunks and interruption artifacts whenever the patient was speaking. The final architecture runs Deepgram's asyncio event loop in a background thread. Transcription callbacks enqueue utterances without blocking, and the main loop drains the queue between audio chunks. This keeps audio forwarding continuous regardless of how long Claude or ElevenLabs takes to respond.

A boilerplate filter strips known disclaimer phrases before they reach the conversation logic, and an `is_speaking` flag prevents the bot from responding to stale utterances while it is mid-speech.

---

## Key Design Choices

- **Claude for dialogue generation** rather than scripted responses — each patient turn is generated dynamically from the persona's system prompt and full conversation history, making conversations genuinely unpredictable and realistic
- **Distinct ElevenLabs voices per persona** — each of the ten personas uses a different voice to match their personality and demographic
- **Automatic QA summaries** — Claude acts as a QA reviewer after each call, evaluating the agent's performance against the persona's specific stress test goal and surfacing bugs with clinical context
- **ffmpeg for audio conversion** — ElevenLabs free tier does not support mu-law output directly, so MP3 is converted to mu-law 8kHz via ffmpeg subprocess to avoid Python 3.13 audio library incompatibilities

---

## Findings

See `PGAI_Voice_Challenge_Portfolio.docx` for the full QA report including per-call findings, systemic bugs, and priority fix recommendations across all ten test calls.

---

Christian Espinoza · [github.com/cespinoza-arch](https://github.com/cespinoza-arch) · B.S. Mechatronics Engineering, CSU Chico 2026
