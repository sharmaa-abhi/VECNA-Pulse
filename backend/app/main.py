"""FastAPI application for the VECNA-Pulse API."""

import os
import time
import uuid
from typing import Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse

from .acoustic import process_audio
from .config import (
    APP_DESCRIPTION,
    APP_TITLE,
    APP_VERSION,
    DEFAULT_SAMPLE_AUDIO,
    INDICATIVE_DISCLAIMER,
    NO_SPEECH_TRANSCRIPT,
    SAMPLE_AUDIO_FILES,
)
from .copilot import process_voice_copilot
from .hardware import collect_hardware_info
from .live import handle_live_call
from .providers import transcribe_with_provider
from .report import format_forensic_case_report
from .scenarios import get_mock_scenarios
from .schemas import ExportReportRequest, VoiceCopilotRequest
from .triage import build_triage_payload, generate_triage_insights

app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=APP_DESCRIPTION,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

HEALTH_FEATURES = [
    "Hardware Auto-Detector & Adaptive Model Tiering",
    "Acoustic Biomarkers (F0, Jitter/Tremor %, Syllables/Sec, RMS dB)",
    "Hybrid ONNX Integration (Sherpa-ONNX SenseVoice + Silero VAD)",
    "Voice Activity Ratio & Extraction Confidence Rating",
    "Regex PII Masking (Phone, Aadhaar, OTP, Acct)",
    "Hybrid Urgency Scoring (60% SER + 40% Threat Keywords)",
    "SiliconFlow, Groq & OpenRouter First-Class STT/LLM BYOK Connectors",
    "WebSocket Real-Time Stream (Mic, Escalation Sim, Multi-Call Surge)",
    "Wispr Voice Co-Pilot & 1930 NCRP Freeze Ticket Generator",
    "Forensic Case Report Evidence Export (.md & .json)",
]


@app.get("/api/health")
async def health_check():
    """System health check endpoint."""
    return {
        "status": "ok",
        "engine": "VECNA-Pulse SER v3.0 (Hardware-Adaptive + Hybrid ONNX)",
        "features": HEALTH_FEATURES,
        "disclaimer": INDICATIVE_DISCLAIMER,
    }


@app.get("/api/hardware-info")
async def hardware_info():
    """Host hardware profiler: CPU, RAM, GPU acceleration, and ONNX models."""
    return collect_hardware_info()


@app.get("/api/mock-scenarios")
async def mock_scenarios():
    """Return pre-computed cybercrime scenarios sorted by urgency_score."""
    return get_mock_scenarios()


@app.get("/api/sample-audio/{scenario}")
async def get_sample_audio(scenario: str):
    """Serve synthesized sample WAV audio for playable interactive scenarios."""
    samples_dir = os.path.join(os.path.dirname(__file__), "..", "samples")
    scenario_clean = scenario.lower().replace("-", "_")
    target_file = SAMPLE_AUDIO_FILES.get(scenario_clean, DEFAULT_SAMPLE_AUDIO)
    file_path = os.path.join(samples_dir, target_file)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail=f"Audio sample '{scenario}' not found")

    return FileResponse(file_path, media_type="audio/wav", filename=target_file)


@app.post("/api/analyze-audio")
async def analyze_audio(
    file: UploadFile = File(...),
    transcript_hint: Optional[str] = Form(None),
    x_provider: Optional[str] = Header(None, alias="X-Provider"),
    x_api_key: Optional[str] = Header(None, alias="X-Api-Key"),
):
    """Analyze a recorded call and return a complete TriagePayload."""
    audio_bytes = await file.read()
    if not audio_bytes:
        return JSONResponse(status_code=400, content={"error": "Empty audio file received"})

    ser_result = process_audio(audio_bytes)
    biomarkers = ser_result["acoustic_biomarkers"]
    emotion_probs = ser_result["emotion_probabilities"]
    dominant_emotion = ser_result["dominant_emotion"]

    provider = x_provider or "offline"
    api_key = x_api_key or ""
    transcript_text = transcript_hint or ser_result.get("onnx_transcript", "")

    if not transcript_text and api_key:
        cloud_text = await transcribe_with_provider(provider, api_key, audio_bytes)
        if cloud_text:
            transcript_text = cloud_text

    if not transcript_text:
        transcript_text = NO_SPEECH_TRANSCRIPT

    transcript_info, triage_insights, urgency_score, urgency_level = (
        await generate_triage_insights(
            raw_transcript=transcript_text,
            emotion_probs=emotion_probs,
            biomarkers=biomarkers,
            provider=provider,
            api_key=api_key,
        )
    )

    crime_category = triage_insights.get("crime_category", "Cyber Incident")
    return build_triage_payload(
        call_id=f"CALL-2026-{uuid.uuid4().hex[:4].upper()}",
        timestamp_ms=int(time.time() * 1000),
        caller_tag=f"{dominant_emotion.capitalize()} Vocal Pattern / {crime_category}",
        urgency_score=urgency_score,
        urgency_level=urgency_level,
        dominant_emotion=dominant_emotion,
        emotion_probabilities=emotion_probs,
        acoustic_biomarkers=biomarkers,
        transcript=transcript_info,
        triage_insights=triage_insights,
        timeline_segments=ser_result["timeline_segments"],
    )


@app.post("/api/voice-copilot")
async def voice_copilot(
    request: VoiceCopilotRequest,
    x_provider: Optional[str] = Header(None, alias="X-Provider"),
    x_api_key: Optional[str] = Header(None, alias="X-Api-Key"),
):
    """Process an officer's dictated note into a 1930 NCRP freeze ticket draft."""
    return await process_voice_copilot(
        call_id=request.call_id,
        officer_voice_note=request.officer_voice_note,
        current_payload=request.current_payload or {},
        provider=x_provider or "offline",
        api_key=x_api_key or "",
    )


@app.post("/api/export-report")
async def export_report(request: ExportReportRequest):
    """Return a formatted Markdown and JSON forensic triage dossier."""
    return format_forensic_case_report(
        triage_payload=request.triage_payload,
        officer_notes=request.officer_notes,
        copilot_data=request.copilot_data,
    )


@app.websocket("/ws/live-call")
async def websocket_live_call(websocket: WebSocket):
    """Real-time live call stream, simulated escalation, and surge simulation."""
    await handle_live_call(websocket)
