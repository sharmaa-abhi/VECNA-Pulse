"""WebSocket live-call stream: microphone chunks, simulated calls, and surges."""

import asyncio
import json
import time
import uuid
from typing import Any, Dict, List

from fastapi import WebSocket, WebSocketDisconnect

from .acoustic import process_audio
from .config import LIVE_CHUNK_TRANSCRIPT
from .scenarios import SCENARIOS, get_mock_scenarios
from .triage import build_triage_payload, generate_triage_insights

SIMULATED_CALL_STEPS = (
    {"emotion": "nervousness", "urgency": 62, "pitch_mod": -25.0, "jitter_mod": -1.2},
    {"emotion": "nervousness", "urgency": 74, "pitch_mod": -10.0, "jitter_mod": -0.5},
    {"emotion": "fear", "urgency": 86, "pitch_mod": 10.0, "jitter_mod": 0.6},
    {"emotion": "distress", "urgency": 92, "pitch_mod": 20.0, "jitter_mod": 1.1},
    {"emotion": "distress", "urgency": 96, "pitch_mod": 32.0, "jitter_mod": 1.6},
)

SURGE_SETTINGS = (
    {"index": 0, "offset_ms": -10000, "urgency": 96, "level": "CRITICAL"},
    {"index": 1, "offset_ms": -25000, "urgency": 93, "level": "CRITICAL"},
    {"index": 2, "offset_ms": -50000, "urgency": 88, "level": "CRITICAL"},
    {"index": 3, "offset_ms": -90000, "urgency": 62, "level": "HIGH"},
)

SIMULATED_CALL_SCENARIOS = {
    "upi_fraud": SCENARIOS[2],
    "distressed_victim": SCENARIOS[1],
    "sextortion": SCENARIOS[1],
    "informant": SCENARIOS[3],
}


async def _send_json(websocket: WebSocket, payload: Dict[str, Any]) -> None:
    await websocket.send_text(json.dumps(payload))


async def _handle_audio_chunk(websocket: WebSocket, audio_bytes: bytes) -> None:
    ser_result = process_audio(audio_bytes)
    transcript_text = ser_result.get("onnx_transcript") or LIVE_CHUNK_TRANSCRIPT
    transcript_info, triage_insights, urgency_score, urgency_level = (
        await generate_triage_insights(
            raw_transcript=transcript_text,
            emotion_probs=ser_result["emotion_probabilities"],
            biomarkers=ser_result["acoustic_biomarkers"],
            provider="offline",
        )
    )
    payload = build_triage_payload(
        call_id=f"LIVE-{uuid.uuid4().hex[:4].upper()}",
        timestamp_ms=int(time.time() * 1000),
        caller_tag="Live Mic Stream Streamed Chunk",
        urgency_score=urgency_score,
        urgency_level=urgency_level,
        dominant_emotion=ser_result["dominant_emotion"],
        emotion_probabilities=ser_result["emotion_probabilities"],
        acoustic_biomarkers=ser_result["acoustic_biomarkers"],
        transcript=transcript_info,
        triage_insights=triage_insights,
        timeline_segments=ser_result["timeline_segments"],
    )
    await _send_json(websocket, payload)


async def _send_surge(websocket: WebSocket) -> None:
    base_scenarios = get_mock_scenarios()
    now_ms = int(time.time() * 1000)
    surge_calls: List[Dict[str, Any]] = []

    for setting in SURGE_SETTINGS:
        call_item = dict(base_scenarios[setting["index"]])
        call_item["call_id"] = f"SURGE-{uuid.uuid4().hex[:4].upper()}"
        call_item["timestamp_ms"] = now_ms + setting["offset_ms"]
        call_item["urgency_score"] = setting["urgency"]
        call_item["urgency_level"] = setting["level"]
        surge_calls.append(call_item)

    for call_item in surge_calls:
        await _send_json(websocket, call_item)
        await asyncio.sleep(0.15)

    await _send_json(
        websocket,
        {
            "action": "surge_batch",
            "calls": sorted(surge_calls, key=lambda x: x["urgency_score"], reverse=True),
            "timestamp_ms": now_ms,
        },
    )


async def _stream_simulated_call(websocket: WebSocket, scenario_key: str) -> None:
    scenario_match = SIMULATED_CALL_SCENARIOS.get(scenario_key, SCENARIOS[0])
    call_id = f"LIVE-{uuid.uuid4().hex[:4].upper()}"
    base_time = int(time.time() * 1000)
    timeline_slices: List[Dict[str, Any]] = []

    for i, step in enumerate(SIMULATED_CALL_STEPS):
        timeline_slices.append(
            {
                "start_sec": round(i * 2.0, 1),
                "end_sec": round((i + 1) * 2.0, 1),
                "emotion": step["emotion"],
                "urgency": step["urgency"],
            }
        )

        frame_payload = dict(scenario_match)
        frame_payload["call_id"] = call_id
        frame_payload["timestamp_ms"] = base_time + i * 2000
        frame_payload["dominant_emotion"] = step["emotion"]
        frame_payload["urgency_score"] = step["urgency"]
        frame_payload["urgency_level"] = "CRITICAL" if step["urgency"] >= 80 else "HIGH"

        biomarkers = dict(frame_payload["acoustic_biomarkers"])
        biomarkers["pitch_hz"] = round(max(90.0, biomarkers["pitch_hz"] + step["pitch_mod"]), 1)
        biomarkers["jitter_tremor_pct"] = round(
            max(0.4, biomarkers["jitter_tremor_pct"] + step["jitter_mod"]), 1
        )
        biomarkers["voice_activity_ratio"] = round(min(0.98, 0.70 + (i * 0.06)), 2)
        biomarkers["confidence_score"] = round(min(0.96, 0.80 + (i * 0.03)), 2)
        frame_payload["acoustic_biomarkers"] = biomarkers
        frame_payload["timeline_segments"] = list(timeline_slices)

        await _send_json(websocket, frame_payload)
        await asyncio.sleep(0.7)


async def handle_live_call(websocket: WebSocket) -> None:
    """Accept one live-call WebSocket connection and handle its messages."""
    await websocket.accept()
    try:
        while True:
            message = await websocket.receive()

            if message.get("bytes"):
                await _handle_audio_chunk(websocket, message["bytes"])
                continue

            text = message.get("text")
            if not text:
                continue

            try:
                data = json.loads(text)
            except Exception:
                data = {}

            action = data.get("action")
            if action == "simulate_surge":
                await _send_surge(websocket)
            elif action == "simulate_call":
                scenario_key = data.get("scenario", "digital_arrest")
                await _stream_simulated_call(websocket, scenario_key)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        try:
            await websocket.send_text(json.dumps({"error": str(e)}))
        except Exception:
            pass
