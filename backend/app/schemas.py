"""Request models for the VECNA-Pulse API."""

from typing import Any, Dict, Optional

from pydantic import BaseModel


class VoiceCopilotRequest(BaseModel):
    call_id: str
    officer_voice_note: str
    current_payload: Optional[Dict[str, Any]] = None


class ExportReportRequest(BaseModel):
    triage_payload: Dict[str, Any]
    officer_notes: Optional[str] = None
    copilot_data: Optional[Dict[str, Any]] = None
