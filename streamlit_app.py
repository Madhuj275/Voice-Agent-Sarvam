import asyncio
import io
import os
import wave

import numpy as np
try:
    import sounddevice as sd
except Exception:
    sd = None
import streamlit as st
from dotenv import load_dotenv

from orchestrator import AgentOrchestrator
from sarvam_ai import SarvamAI


SAMPLE_RATE = 16000
CHANNELS = 1


def record_wav_bytes(duration: float) -> bytes:
    if sd is None:
        raise RuntimeError("Audio recording is not available in this environment.")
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
    st.write("Use your microphone locally or upload a WAV file in the browser.")
    sarvam, orchestrator, selected_language, system_prompt = get_agent()
    wav_bytes = None
    if sd is not None:
        duration = st.slider(
            "Recording duration (seconds)",
            min_value=1.0,
            max_value=10.0,
            value=5.0,
            step=0.5,
        )
        if st.button("Record and respond"):
            with st.spinner("Recording..."):
                wav_bytes = record_wav_bytes(duration)
    else:
        uploaded_file = st.file_uploader("Upload a WAV file", type=["wav"])
        if uploaded_file is not None:
            wav_bytes = uploaded_file.read()
    if wav_bytes:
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
