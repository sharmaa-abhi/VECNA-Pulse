"""Optional BYOK (bring your own key) cloud provider calls.

All functions return None on any error so callers fall back to offline mode.
"""

import json
import logging
from typing import Any, Dict, Optional

import httpx

from .config import INDICATIVE_DISCLAIMER

logger = logging.getLogger(__name__)

BYOK_LLM_PROMPT = """You are an elite cybercrime investigator AI triage assistant.
Caller Transcript: "{transcript}"
Detected Crime Category: {crime_category}
Urgency Score: {urgency_score}/100
Acoustic Biomarkers: Pitch={pitch}Hz, Jitter={jitter}%, Speech Rate={sps} sps

Provide structured JSON with:
1. "crime_category": Concise category title
2. "recommended_actions": List of 3-4 specific, prioritized, tactical steps for the 1930 / cyber police investigator.
3. "explainability_summary": 1-2 sentence concise explanation justifying why this call was scored at this urgency based on acoustic markers and threat keywords.

Respond ONLY with valid JSON in this exact shape:
{{
  "crime_category": "...",
  "recommended_actions": ["1. ...", "2. ...", "3. ..."],
  "explainability_summary": "..."
}}
"""

LLM_ENDPOINTS: Dict[str, Dict[str, str]] = {
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "model": "llama-3.3-70b-versatile",
    },
    "openrouter": {
        "url": "https://openrouter.ai/api/v1/chat/completions",
        "model": "meta-llama/llama-3.3-70b-instruct:free",
    },
    "siliconflow": {
        "url": "https://api.siliconflow.com/v1/chat/completions",
        "model": "Qwen/Qwen2.5-7B-Instruct",
    },
}


async def call_byok_llm(
    provider: str,
    api_key: str,
    transcript: str,
    crime_category: str,
    urgency_score: int,
    biomarkers: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Call Groq, OpenRouter, or SiliconFlow with the user's key."""
    provider_key = (provider or "").lower()
    if not api_key or provider_key in ("offline", "local", ""):
        return None

    config = LLM_ENDPOINTS.get(provider_key)
    if not config:
        return None

    prompt = BYOK_LLM_PROMPT.format(
        transcript=transcript,
        crime_category=crime_category,
        urgency_score=urgency_score,
        pitch=biomarkers.get("pitch_hz"),
        jitter=biomarkers.get("jitter_tremor_pct"),
        sps=biomarkers.get("speech_rate_sps"),
    )
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    payload: Dict[str, Any] = {
        "model": config["model"],
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    if provider_key == "groq":
        payload["response_format"] = {"type": "json_object"}

    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(config["url"], headers=headers, json=payload)
            if resp.status_code == 200:
                content = resp.json()["choices"][0]["message"]["content"]
                parsed = json.loads(content)
                if "recommended_actions" in parsed and "explainability_summary" in parsed:
                    parsed["indicative_disclaimer"] = INDICATIVE_DISCLAIMER
                    return parsed
    except Exception as e:
        logger.warning("BYOK LLM call to %s failed: %s. Falling back to offline playbook.", provider, e)

    return None


async def _transcribe(api_key: str, audio_bytes: bytes, url: str, model: str, label: str) -> Optional[str]:
    if not api_key:
        return None

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(
                url,
                headers={"Authorization": f"Bearer {api_key}"},
                files={"file": ("audio.wav", audio_bytes, "audio/wav")},
                data={"model": model},
            )
            if resp.status_code == 200:
                return resp.json().get("text")
    except Exception as e:
        logger.warning("%s transcription failed: %s", label, e)
    return None


async def call_groq_whisper(api_key: str, audio_bytes: bytes) -> Optional[str]:
    """Call Groq Whisper Large v3 Turbo if the user provided a Groq key."""
    return await _transcribe(
        api_key,
        audio_bytes,
        "https://api.groq.com/openai/v1/audio/transcriptions",
        "whisper-large-v3-turbo",
        "Groq Whisper",
    )


async def call_siliconflow_stt(api_key: str, audio_bytes: bytes) -> Optional[str]:
    """Call SiliconFlow FunAudioLLM/SenseVoiceSmall for cloud STT."""
    return await _transcribe(
        api_key,
        audio_bytes,
        "https://api.siliconflow.com/v1/audio/transcriptions",
        "FunAudioLLM/SenseVoiceSmall",
        "SiliconFlow SenseVoice STT",
    )


async def transcribe_with_provider(provider: str, api_key: str, audio_bytes: bytes) -> Optional[str]:
    """Pick the STT provider for the request. OpenRouter and unknown values return None."""
    provider_key = (provider or "").lower()
    if provider_key == "siliconflow":
        return await call_siliconflow_stt(api_key, audio_bytes)
    if provider_key == "groq":
        return await call_groq_whisper(api_key, audio_bytes)
    return None
