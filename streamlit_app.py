import asyncio
import io
import os
import wave

import numpy as np
import sounddevice as sd
import streamlit as st
from dotenv import load_dotenv

from orchestrator import AgentOrchestrator
from sarvam_ai import SarvamAI


SAMPLE_RATE = 16000
CHANNELS = 1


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


@st.cache_resource
def get_agent():
    load_dotenv()
    sarvam = SarvamAI()
    orchestrator = AgentOrchestrator(sarvam, sarvam, sarvam, max_history=10)
    selected_language = os.getenv("VOICE_LANGUAGE", "en-IN")
    orchestrator.set_language(selected_language)
    system_prompt = (
        "You are a helpful AI voice assistant. "
        "Keep responses short and conversational."
    )
    orchestrator.set_system_prompt(system_prompt)
    return sarvam, orchestrator, selected_language, system_prompt


def main():
    st.title("Sarvam AI Local Voice Agent")
    st.write("Click the button to record your voice and get a spoken reply.")
    sarvam, orchestrator, selected_language, system_prompt = get_agent()
    duration = st.slider(
        "Recording duration (seconds)", min_value=1.0, max_value=10.0, value=5.0, step=0.5
    )
    if st.button("Record and respond"):
        with st.spinner("Recording..."):
            wav_bytes = record_wav_bytes(duration)
        st.audio(wav_bytes, format="audio/wav")
        with st.spinner("Thinking with Sarvam AI..."):
            result = asyncio.run(
                orchestrator.process_turn(
                    wav_bytes,
                    language=selected_language,
                    system_prompt=system_prompt,
                )
            )
        if not result:
            st.error("No response from the agent. Please try again.")
            status = orchestrator.get_status()
            st.json(status)
            return
        text = result.get("text") or ""
        response = result.get("response") or ""
        audio_output = result.get("audio")
        if text:
            st.markdown(f"**You said:** {text}")
        if response:
            st.markdown(f"**Agent:** {response}")
        if audio_output:
            st.audio(audio_output, format="audio/wav")


if __name__ == "__main__":
    main()
