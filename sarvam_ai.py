"""
Sarvam AI integration for STT, LLM, and TTS
"""

import os
import io
import asyncio
import aiohttp
import base64
import inspect
from loguru import logger
from sarvamai import AsyncSarvamAI


class SarvamAI:
    """Sarvam AI client for speech and language processing"""
    
    def __init__(self):
        self.api_key = os.getenv("SARVAM_API_KEY")
        if not self.api_key:
            raise ValueError("SARVAM_API_KEY environment variable is required")
        
        self.stt_url = os.getenv("SARVAM_STT_URL", "https://api.sarvam.ai/speech-to-text")
        self.tts_url = os.getenv("SARVAM_TTS_URL", "https://api.sarvam.ai/text-to-speech")
        self.llm_url = os.getenv("SARVAM_LLM_URL", "https://api.sarvam.ai/v1/chat/completions")
        self.session = None
        self._session_lock = False
        self._session_loop = None
        self.stt_client = AsyncSarvamAI(api_subscription_key=self.api_key)
    
    async def get_session(self):
        """Get or create aiohttp session with proper error handling"""
        try:
            current_loop = asyncio.get_event_loop()
            if (
                self.session is None
                or self.session.closed
                or self._session_loop is not current_loop
            ):
                self.session = aiohttp.ClientSession(
                    headers={
                        "API-Subscription-Key": self.api_key
                    },
                    timeout=aiohttp.ClientTimeout(total=30)
                )
                self._session_loop = current_loop
            return self.session
        except Exception as e:
            logger.error(f"❌ Failed to create aiohttp session: {e}")
            raise
    
    async def _close_stt_client(self):
        try:
            if self.stt_client is None:
                return
            close_method = None
            if hasattr(self.stt_client, "aclose"):
                close_method = getattr(self.stt_client, "aclose")
            elif hasattr(self.stt_client, "close"):
                close_method = getattr(self.stt_client, "close")
            if close_method is None:
                return
            if inspect.iscoroutinefunction(close_method):
                await close_method()
            else:
                result = close_method()
                if inspect.iscoroutine(result):
                    await result
        except Exception as e:
            logger.warning(f"⚠️ Error closing STT client: {e}")

    async def _reset_stt_client(self):
        try:
            await self._close_stt_client()
        except Exception:
            pass
        self.stt_client = AsyncSarvamAI(api_subscription_key=self.api_key)

    async def speech_to_text(self, audio_bytes: bytes, language: str = None, retry_count: int = 2) -> tuple:
        for attempt in range(retry_count):
            try:
                logger.info(f"🎤 STT: Received {len(audio_bytes)} bytes of audio (attempt {attempt + 1}/{retry_count})")
                lang_code = language or "unknown"
                default_language = language or "te-IN"
                audio_file = io.BytesIO(audio_bytes)
                response = await self.stt_client.speech_to_text.transcribe(
                    file=audio_file,
                    model="saarika:v2.5",
                    language_code=lang_code,
                )
                text = getattr(response, "transcript", None)
                detected_lang = getattr(response, "language_code", None)
                if text is None and isinstance(response, dict):
                    text = response.get("transcript")
                    detected_lang = response.get("language_code")
                if text and len(text.strip()) > 0:
                    logger.info(f"✅ STT Final ({detected_lang or lang_code}): {text}")
                    return text, detected_lang or lang_code
                logger.warning("⚠️ STT: No speech detected or empty transcript")
                if attempt < retry_count - 1:
                    await asyncio.sleep(0.5)
                    continue
                return "", default_language
            except Exception as e:
                logger.error(f"❌ STT exception (attempt {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    await self._reset_stt_client()
                    await asyncio.sleep(0.5)
                    continue
                return "", language or "te-IN"
        return "", language or "te-IN"
    
    async def chat(self, messages: list, retry_count: int = 2) -> str:
        """Get LLM response with retry logic"""
        for attempt in range(retry_count):
            try:
                session = await self.get_session()
                
                payload = {
                    "model": "sarvam-m",  # Valid model: sarvam-m, gemma-4b, or gemma-12b
                    "messages": messages,
                    "temperature": 0.5,  # Lower temperature for more focused, consistent responses
                    "max_tokens": 100,  # Balanced length for voice calls (2-3 sentences)
                    "top_p": 0.85,  # Slightly lower for more deterministic responses
                    "frequency_penalty": 0.3,  # Reduce repetitive responses
                    "presence_penalty": 0.2  # Encourage diverse vocabulary
                }
                
                # Use Authorization header for LLM endpoint
                headers = {
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json"
                }
                
                async with session.post(self.llm_url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=15)) as response:
                    if response.status == 200:
                        result = await response.json()
                        text = result["choices"][0]["message"]["content"]
                        logger.info(f"LLM: {text}")
                        return text
                    else:
                        error_text = await response.text()
                        logger.error(f"LLM error {response.status}: {error_text}")
                        if attempt < retry_count - 1:
                            logger.info(f"🔄 Retrying LLM...")
                            await asyncio.sleep(0.5)
                            continue
                        return "I'm having trouble thinking right now."
            
            except asyncio.TimeoutError:
                logger.error(f"⏱️ LLM timeout (attempt {attempt + 1}/{retry_count})")
                if attempt < retry_count - 1:
                    await asyncio.sleep(0.5)
                    continue
                return "Sorry, I'm taking too long to respond."
            except Exception as e:
                logger.error(f"LLM exception (attempt {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    await asyncio.sleep(0.5)
                    continue
                return "Sorry, I encountered an error."
        
        return "Sorry, I encountered an error."
    

    async def text_to_speech(self, text: str, language: str = "hi-IN", retry_count: int = 2) -> bytes:
        """Convert text to speech with retry logic"""
        for attempt in range(retry_count):
            try:
                session = await self.get_session()
                
                payload = {
                    "inputs": [text],
                    "target_language_code": language,
                    "speaker": "anushka",  # Valid speaker from API
                    "pitch": 0,
                    "pace": 1.0,
                    "loudness": 1.5,
                    "speech_sample_rate": 8000,  # 8kHz for Twilio
                    "enable_preprocessing": True,
                    "model": "bulbul:v2"  # Valid model version
                }
                
                headers = {"Content-Type": "application/json"}
                
                async with session.post(self.tts_url, json=payload, headers=headers, timeout=aiohttp.ClientTimeout(total=20)) as response:
                    if response.status == 200:
                        result = await response.json()
                        audio_base64 = result["audios"][0]
                        audio_bytes = base64.b64decode(audio_base64)
                        logger.info(f"TTS: Generated {len(audio_bytes)} bytes")
                        return audio_bytes
                    else:
                        error_text = await response.text()
                        logger.error(f"TTS error {response.status}: {error_text}")
                        if attempt < retry_count - 1:
                            logger.info(f"🔄 Retrying TTS...")
                            await asyncio.sleep(0.5)
                            continue
                        return b""
            
            except asyncio.TimeoutError:
                logger.error(f"⏱️ TTS timeout (attempt {attempt + 1}/{retry_count})")
                if attempt < retry_count - 1:
                    await asyncio.sleep(0.5)
                    continue
                return b""
            except Exception as e:
                logger.error(f"TTS exception (attempt {attempt + 1}/{retry_count}): {e}")
                if attempt < retry_count - 1:
                    await asyncio.sleep(0.5)
                    continue
                return b""
        
        return b""
    
    async def close(self):
        try:
            await self._close_stt_client()
        except Exception as e:
            logger.warning(f"⚠️ Error closing STT client during shutdown: {e}")
        try:
            if self.session and not self.session.closed:
                await self.session.close()
                logger.info("✅ Sarvam AI session closed")
        except Exception as e:
            logger.warning(f"⚠️ Error closing session: {e}")
