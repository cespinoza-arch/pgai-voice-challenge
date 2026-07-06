"""
transcriber.py
Handles live, streaming speech-to-text via Deepgram for the audio coming
from the healthcare AI agent's side of the call.

server.py feeds raw mu-law audio chunks from Twilio's Media Stream into
send_audio(). Whenever Deepgram finalizes a chunk of speech (i.e. detects
a pause indicating the agent finished a thought), the on_utterance
callback provided at connect() time is invoked with the transcribed text.
"""

import os
import json
import asyncio

import websockets
from dotenv import load_dotenv

load_dotenv()

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

DEEPGRAM_URL = (
    "wss://api.deepgram.com/v1/listen"
    "?encoding=mulaw"
    "&sample_rate=8000"
    "&channels=1"
    "&punctuate=true"
    "&interim_results=false"
    "&endpointing=300"
)


class DeepgramTranscriber:
    """
    Wraps a single Deepgram live transcription websocket connection for
    the duration of one call.
    """

    def __init__(self):
        self._ws = None
        self._listen_task = None
        self._on_utterance = None

    async def connect(self, on_utterance):
        """
        Opens the websocket connection to Deepgram and starts a background
        task that listens for transcription results. on_utterance is a
        callback invoked with the final transcribed text each time
        Deepgram detects the agent has finished speaking a chunk.
        """
        self._on_utterance = on_utterance

        self._ws = await websockets.connect(
            DEEPGRAM_URL,
            additional_headers={"Authorization": f"Token {DEEPGRAM_API_KEY}"},
        )
        print("[transcriber] Connected to Deepgram")

        self._listen_task = asyncio.create_task(self._listen())

    async def _listen(self):
        """
        Background loop that reads transcription results from Deepgram
        and fires the on_utterance callback for finalized speech.
        """
        try:
            async for message in self._ws:
                data = json.loads(message)

                if data.get("type") != "Results":
                    continue

                alternatives = data.get("channel", {}).get("alternatives", [])
                if not alternatives:
                    continue

                transcript = alternatives[0].get("transcript", "")
                is_final = data.get("is_final", False)

                if transcript and is_final:
                    if self._on_utterance:
                        self._on_utterance(transcript)

        except websockets.exceptions.ConnectionClosed:
            print("[transcriber] Deepgram connection closed")
        except Exception as e:
            print(f"[transcriber] Error in listen loop: {e}")

    async def send_audio(self, audio_chunk: bytes):
        """Forwards a raw mu-law audio chunk from Twilio to Deepgram."""
        if self._ws:
            try:
                await self._ws.send(audio_chunk)
            except Exception:
                pass

    async def close(self):
        """Closes the Deepgram connection cleanly at the end of a call."""
        if self._listen_task:
            self._listen_task.cancel()
        if self._ws:
            try:
                await self._ws.close()
                print("[transcriber] Deepgram connection closed cleanly")
            except Exception:
                pass