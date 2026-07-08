"""
server.py
Flask + WebSocket server for the Pretty Good AI voice bot challenge.

Responsibilities:
- Trigger an outbound call via Twilio to the target test line
- Serve the TwiML that opens a Media Stream back to this server
- Receive live audio from the call over a WebSocket (Twilio Media Streams)
- Pipe that audio to Deepgram for live transcription (via transcriber.py)
- Feed transcribed agent speech into bot.py to get the patient's next line
- Convert that line to speech with ElevenLabs and stream it back into the call
- Record the call (via Twilio's built in recording) and finalize everything
  through bot.end_call() once the call ends
"""

import os
import json
import base64
import asyncio
from pathlib import Path

from flask import Flask, request
from flask_sock import Sock
from twilio.rest import Client as TwilioClient
from twilio.twiml.voice_response import VoiceResponse, Connect, Stream
from dotenv import load_dotenv
import requests

from bot import PatientBot
from transcriber import DeepgramTranscriber

load_dotenv()

TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.getenv("TWILIO_PHONE_NUMBER")
TARGET_PHONE_NUMBER = os.getenv("TARGET_PHONE_NUMBER")
NGROK_DOMAIN = os.getenv("NGROK_DOMAIN")

FFMPEG_PATH = r"C:\Users\cesp6\pgai-voice-challenge\ffmpeg-8.1.2-essentials_build\ffmpeg-8.1.2-essentials_build\bin\ffmpeg.exe"

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")

RECORDINGS_DIR = Path(__file__).parent / "recordings"
RECORDINGS_DIR.mkdir(exist_ok=True)

app = Flask(__name__)
sock = Sock(app)

twilio_client = TwilioClient(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# Holds the active PatientBot instance for the current call.
active_calls = {}
# Tracks call_id by call_sid so recording can be saved even after bot cleanup
call_id_registry = {}


# ----------------------------------------------------------------------
# Outbound call trigger
# ----------------------------------------------------------------------

def place_call():
    """
    Initiates the outbound call to the target healthcare agent test line.
    Twilio will hit /voice once the call connects, which returns TwiML
    that opens the Media Stream back to this server.
    """
    call = twilio_client.calls.create(
        to=TARGET_PHONE_NUMBER,
        from_=TWILIO_PHONE_NUMBER,
        url=f"https://{NGROK_DOMAIN}/voice",
        record=True,
        status_callback=f"https://{NGROK_DOMAIN}/call-status",
        status_callback_event=["completed"],
    )
    print(f"[server] Outbound call placed. Call SID: {call.sid}")
    return call.sid


@app.route("/voice", methods=["POST"])
def voice():
    """
    Returns TwiML that opens a bidirectional Media Stream to this server's
    /media-stream websocket endpoint as soon as the call connects.
    """
    response = VoiceResponse()
    connect = Connect()
    stream = Stream(url=f"wss://{NGROK_DOMAIN}/media-stream")
    connect.append(stream)
    response.append(connect)
    return str(response), 200, {"Content-Type": "text/xml"}


@app.route("/call-status", methods=["POST"])
def call_status():
    call_sid = request.form.get("CallSid")
    recording_url = request.form.get("RecordingUrl")
    print(f"[server] Call {call_sid} completed. Recording URL: {recording_url}")

    # Bot may already be cleaned up by websocket close — use call_id tracker
    bot = active_calls.pop(call_sid, None)
    call_id = bot.call_id if bot else call_id_registry.get(call_sid)

    if recording_url and call_id:
        recording_path = _download_recording(recording_url, call_id)
        if bot:
            bot.end_call(recording_path=recording_path)
        print(f"[server] Recording saved to {recording_path}")
    elif bot:
        bot.end_call(recording_path=None)

    return ("", 204)


def _download_recording(recording_url: str, call_id: str) -> str:
    """Downloads the finished Twilio recording to recordings/."""
    import time
    try:
        # Wait for Twilio to finish processing the recording
        print("[server] Waiting 10s for Twilio to process recording...")
        time.sleep(10)
        audio_url = f"{recording_url}.mp3"
        resp = requests.get(audio_url, auth=(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN))
        resp.raise_for_status()
        path = RECORDINGS_DIR / f"{call_id}_recording.mp3"
        with open(path, "wb") as f:
            f.write(resp.content)
        print(f"[server] Recording downloaded to {path}")
        return str(path)
    except Exception as e:
        print(f"[server] Failed to download recording: {e}")
        return None


# ----------------------------------------------------------------------
# ElevenLabs text-to-speech
# ----------------------------------------------------------------------

def synthesize_speech(text: str, voice_id: str) -> bytes:
    """
    Calls ElevenLabs to convert text to speech as MP3, then uses
    ffmpeg directly to convert to mu-law 8kHz for Twilio Media Streams.
    Avoids pydub's internal audioop/pyaudioop dependency entirely.
    """
    import io
    import subprocess
    import tempfile
    import os

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json",
        "Accept": "audio/mpeg",
    }
    payload = {
        "text": text,
        "model_id": "eleven_turbo_v2_5",
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75},
    }

    resp = requests.post(url, headers=headers, json=payload)
    resp.raise_for_status()

    # Write MP3 to a temp file, convert to mulaw 8kHz wav via ffmpeg
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as mp3_file:
        mp3_file.write(resp.content)
        mp3_path = mp3_file.name

    mulaw_path = mp3_path.replace(".mp3", "_mulaw.wav")

    try:
        subprocess.run([
            FFMPEG_PATH, "-y",
            "-i", mp3_path,
            "-ar", "8000",
            "-ac", "1",
            "-acodec", "pcm_mulaw",
            mulaw_path
        ], check=True, capture_output=True)

        # Read the raw mulaw audio data, skip the 44-byte WAV header
        with open(mulaw_path, "rb") as f:
            wav_data = f.read()
        mulaw_bytes = wav_data[44:]
        return mulaw_bytes

    finally:
        os.unlink(mp3_path)
        if os.path.exists(mulaw_path):
            os.unlink(mulaw_path)


# ----------------------------------------------------------------------
# Media stream websocket handler
# ----------------------------------------------------------------------

# ----------------------------------------------------------------------
# Media stream websocket handler
# ----------------------------------------------------------------------

@sock.route("/media-stream")
def media_stream(ws):
    """
    Handles the live bidirectional audio websocket from Twilio.

    Architecture:
    - A background thread runs the asyncio event loop for Deepgram
    - Transcribed utterances are pushed onto a thread-safe queue
    - The main thread drains that queue and synthesizes/streams responses
    - Audio receive loop never blocks, so we never miss incoming chunks
    """
    import queue
    import threading
    import time
    
    # bot = PatientBot(persona_id="rose_elderly")
    # bot = PatientBot(persona_id="jia_wei_accent")
    # bot = PatientBot(persona_id="marisol_spanish")
    # bot = PatientBot(persona_id="michael_autistic")
    bot = PatientBot(persona_id="nadia_overconfident")
    # bot = PatientBot(persona_id="lauren_baseline")
    # bot = PatientBot(persona_id="hope_deflecting")
    # bot = PatientBot(persona_id="monika_overinformative")
    # bot = PatientBot(persona_id="russell_withdrawn")
    # bot = PatientBot(persona_id="boyd_minimizing")
    # bot = PatientBot()  # random
    stream_sid = None
    call_sid = None
    transcriber = DeepgramTranscriber()
    is_speaking = False
    response_queue = queue.Queue()

    BOILERPLATE_PHRASES = [
        "recorded for quality",
        "recorded for training",
        "quality and training",
        "may be recorded",
        "this call may",
        "pivot point",
        "thank you for calling",
    ]

    def is_boilerplate(text: str) -> bool:
        return any(phrase in text.lower() for phrase in BOILERPLATE_PHRASES)

    def handle_agent_utterance(agent_text: str):
        """Called from Deepgram listener thread — just enqueue, never block."""
        if not agent_text.strip():
            return
        if is_boilerplate(agent_text):
            print(f"[server] Skipping boilerplate: {agent_text}")
            return
        print(f"[server] Agent said: {agent_text}")
        response_queue.put(agent_text)

    # Run asyncio event loop for Deepgram in a background thread
    bg_loop = asyncio.new_event_loop()

    def run_bg_loop():
        asyncio.set_event_loop(bg_loop)
        bg_loop.run_forever()

    bg_thread = threading.Thread(target=run_bg_loop, daemon=True)
    bg_thread.start()

    # Connect Deepgram in the background loop
    future = asyncio.run_coroutine_threadsafe(
        transcriber.connect(on_utterance=handle_agent_utterance), bg_loop
    )
    future.result(timeout=10)

    def send_audio_bg(chunk):
        asyncio.run_coroutine_threadsafe(
            transcriber.send_audio(chunk), bg_loop
        )

    def close_bg():
        asyncio.run_coroutine_threadsafe(
            transcriber.close(), bg_loop
        ).result(timeout=5)
        bg_loop.call_soon_threadsafe(bg_loop.stop)

    def speak(text: str):
        nonlocal is_speaking
        is_speaking = True
        _speak_into_call(ws, stream_sid, bot.persona["voice_id"], text)
        is_speaking = False

    try:
        while True:
            try:
                raw = ws.receive(timeout=1)
            except Exception:
                raw = None

            if raw is not None:
                msg = json.loads(raw)
                event = msg.get("event")

                if event == "start":
                    stream_sid = msg["start"]["streamSid"]
                    call_sid = msg["start"]["callSid"]
                    active_calls[call_sid] = bot
                    call_id_registry[call_sid] = bot.call_id
                    print(f"[server] Stream started. Call SID: {call_sid}")

                    # Wait for disclaimer to finish, then patient speaks first
                    time.sleep(5)
                    opening = bot.opening_line()
                    print(f"[server] Patient opens: {opening}")
                    speak(opening)

                elif event == "media":
                    audio_chunk = base64.b64decode(msg["media"]["payload"])
                    send_audio_bg(audio_chunk)

                elif event == "stop":
                    print(f"[server] Stream stopped for call {call_sid}")
                    break

            # Process one queued response per loop iteration if not speaking
            if not is_speaking:
                try:
                    agent_text = response_queue.get_nowait()
                    # Natural pause before responding
                    time.sleep(1.2)
                    # Skip if more utterances piled up while we were waiting
                    # (drain queue, keep only the latest)
                    while not response_queue.empty():
                        agent_text = response_queue.get_nowait()
                        print(f"[server] Dropping stale utterance, using latest")
                    patient_text = bot.respond_to_agent(agent_text)
                    print(f"[server] Patient responds: {patient_text}")
                    speak(patient_text)
                except queue.Empty:
                    pass

    finally:
        close_bg()
        if call_sid and call_sid in active_calls:
            leftover_bot = active_calls.pop(call_sid)
            print(f"[server] Websocket closed — saving transcript for {call_sid}")
            leftover_bot.end_call(recording_path=None)




def _speak_into_call(ws, stream_sid: str, voice_id: str, text: str):
    """
    Synthesizes speech for the given text and streams it back into the
    Twilio call as a sequence of base64 encoded mu-law media events.
    """
    try:
        audio_bytes = synthesize_speech(text, voice_id)
    except Exception as e:
        print(f"[server] ElevenLabs synthesis failed: {e}")
        return

    chunk_size = 320  # 20ms of 8kHz mu-law audio per Twilio's expected pacing
    for i in range(0, len(audio_bytes), chunk_size):
        chunk = audio_bytes[i:i + chunk_size]
        payload = base64.b64encode(chunk).decode("utf-8")
        media_message = {
            "event": "media",
            "streamSid": stream_sid,
            "media": {"payload": payload},
        }
        ws.send(json.dumps(media_message))


if __name__ == "__main__":
    print("[server] Starting Flask server on port 5000...")
    print(f"[server] Ngrok domain configured as: {NGROK_DOMAIN}")
    print("[server] Visit /start-call to trigger the outbound test call once the server and ngrok tunnel are running.")

    @app.route("/start-call", methods=["GET", "POST"])
    def start_call():
        sid = place_call()
        return {"status": "call placed", "call_sid": sid}

    app.run(host="0.0.0.0", port=5000)