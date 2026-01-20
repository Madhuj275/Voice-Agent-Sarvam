import asyncio
import io
import os
import wave

import numpy as np
import sounddevice as sd
from dotenv import load_dotenv
from loguru import logger

from orchestrator import AgentOrchestrator
from sarvam_ai import SarvamAI


SAMPLE_RATE = 16000
CHANNELS = 1
RECORD_SECONDS = 5.0


def record_wav_bytes(duration: float) -> bytes:
    frames = int(duration * SAMPLE_RATE)
    audio = sd.rec(frames, samplerate=SAMPLE_RATE, channels=CHANNELS, dtype="int16")
    sd.wait()
    wav_io = io.BytesIO()
    with wave.open(wav_io, "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio.tobytes())
    return wav_io.getvalue()


def play_wav_bytes(wav_bytes: bytes) -> None:
    wav_io = io.BytesIO(wav_bytes)
    with wave.open(wav_io, "rb") as wf:
        frames = wf.readframes(wf.getnframes())
        samplerate = wf.getframerate()
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
    if sample_width == 2:
        dtype = np.int16
    else:
        dtype = np.int16
    audio = np.frombuffer(frames, dtype=dtype)
    if channels > 1:
        audio = audio.reshape(-1, channels)
    sd.play(audio, samplerate)
    sd.wait()


async def run_agent() -> None:
    load_dotenv()
    sarvam = SarvamAI()
    orchestrator = AgentOrchestrator(sarvam, sarvam, sarvam, max_history=10)
    selected_language = os.getenv("VOICE_LANGUAGE", "en-IN")
    orchestrator.set_language(selected_language)
    system_prompt = (
        "You are a helpful AI voice assistant for general conversation. "
        "Keep responses short and speak naturally."
    )
    orchestrator.set_system_prompt(system_prompt)
    logger.info("Local Sarvam AI voice agent started")
    logger.info("Press Enter to talk, or type q then Enter to quit")
    try:
        while True:
            user_input = input("> ").strip().lower()
            if user_input == "q":
                break
            logger.info("Recording...")
            wav_bytes = record_wav_bytes(RECORD_SECONDS)
            logger.info("Processing...")
            result = await orchestrator.process_turn(
                wav_bytes,
                language=selected_language,
                system_prompt=system_prompt,
            )
            if not result:
                logger.warning("No response from orchestrator")
                continue
            text = result.get("text") or ""
            response = result.get("response") or ""
            audio_output = result.get("audio")
            if text:
                logger.info(f"User: {text}")
            if response:
                logger.info(f"Agent: {response}")
            if audio_output:
                play_wav_bytes(audio_output)
    finally:
        await sarvam.close()


def main() -> None:
    asyncio.run(run_agent())


if __name__ == "__main__":
    main()

