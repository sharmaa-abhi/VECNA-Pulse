"""Forensic case report export (Markdown + JSON packet)."""

import time
import uuid
from typing import Any, Dict, Optional

from .config import INDICATIVE_DISCLAIMER


def _build_markdown_report(
    *,
    call_id: str,
    time_str: str,
    urgency_score: Any,
    urgency_level: Any,
    dominant_emotion: str,
    caller_tag: str,
    biomarkers: Dict[str, Any],
    probs: Dict[str, Any],
    redacted_text: str,
    pii_count: int,
    keywords: list,
    category: str,
    actions: list,
    explainability: str,
    disclaimer: str,
    entities: Dict[str, Any],
    stage_info: Dict[str, Any],
    timeline: list,
    copilot_data: Optional[Dict[str, Any]],
    officer_notes: Optional[str],
) -> str:
    pitch = biomarkers.get("pitch_hz", 0)
    jitter = biomarkers.get("jitter_tremor_pct", 0)
    sps = biomarkers.get("speech_rate_sps", 0)
    energy = biomarkers.get("rms_energy_db", 0)
    anomaly = biomarkers.get("vocal_anomaly", "Normal")
    vad_ratio = biomarkers.get("voice_activity_ratio", 0.85)
    conf = biomarkers.get("confidence_score", 0.92)

    md_report = f"""# VECNA-Pulse Forensic Case Dossier & Triage Report
**Case Reference ID:** `{call_id}`  
**Incident Logged:** {time_str}  
**Classification:** `{urgency_level}` (Urgency Score: {urgency_score}/100)  
**Dominant Acoustic Emotion:** `{dominant_emotion.upper()}`  
**Caller Tag:** {caller_tag}  

---

## 1. Executive Summary & Crime Vector
- **Classified Vector:** {category}
- **Scam Attack Stage:** `Stage {stage_info.get('stage_number', 1)}: {stage_info.get('stage_name', 'AUTHORITY IMPERSONATION')}` ({stage_info.get('stage_desc', '')})
- **Immediate Triage Next Action:** {stage_info.get('next_action', 'N/A')}
- **Explainability Justification:** {explainability}
- **Detected Cyber Threat Keywords:** {", ".join([f"`{kw}`" for kw in keywords]) if keywords else "None"}
- **Extracted Financial & Digital Entities:** Amount: `{entities.get('amount') or 'None'}` | Mule UPI: `{entities.get('mule_upi') or 'None'}` | UTR: `{entities.get('utr_number') or 'None'}` | Remote Tool: `{entities.get('remote_apk') or 'None'}` | Impersonated Agency: `{entities.get('impersonated_agency') or 'None'}` | Caller Phone: `{entities.get('caller_phone') or 'None'}`

---

## 2. Acoustic SER Biomarkers & Forensic Telemetry
Extracted via DSP Acoustic Engine & ONNX Neural Biomarker Classifier:

| Biomarker | Metric | Clinical / Forensic Interpretation |
| :--- | :--- | :--- |
| **Fundamental Frequency (F0)** | `{pitch} Hz` | {"Acute pitch elevation" if pitch > 230 else "Baseline vocal frequency"} |
| **Vocal Jitter (Micro-Tremor)** | `{jitter}%` | {"High cycle-to-cycle tremor (vocal shaking)" if jitter > 3.0 else "Normal vocal stability"} |
| **Speech Cadence Rate** | `{sps} syl/sec` | {"Rapid pace / hyperventilation indicators" if sps > 5.5 else "Standard speech tempo"} |
| **Acoustic Loudness (RMS)** | `{energy} dB` | Energy envelope intensity |
| **Voice Activity Ratio** | `{vad_ratio * 100:.1f}%` | Active voiced speech frames |
| **Extraction Confidence** | `{conf * 100:.1f}%` | Forensic acoustic signal-to-noise rating |

**Acoustic Diagnostic Tag:** `{anomaly}`

### Emotion Class Probability Distribution
- **Fear:** `{probs.get('fear', 0.0) * 100:.1f}%`
- **Distress:** `{probs.get('distress', 0.0) * 100:.1f}%`
- **Nervousness:** `{probs.get('nervousness', 0.0) * 100:.1f}%`
- **Anger:** `{probs.get('anger', 0.0) * 100:.1f}%`
- **Neutral:** `{probs.get('neutral', 0.0) * 100:.1f}%`

---

## 3. Temporal Emotion Timeline (2.5-Second Slices)
| Window Interval | Dominant Segment Emotion | Urgency Metric |
| :--- | :--- | :--- |
"""
    for seg in timeline:
        md_report += f"| {seg.get('start_sec')}s – {seg.get('end_sec')}s | `{seg.get('emotion')}` | {seg.get('urgency')}/100 |\n"

    md_report += f"""
---

## 4. Redacted Transcript & PII Masking Audit
*(Automatically masked by Regex Security Filter. PII Tokens Masked: {pii_count})*

> "{redacted_text}"

---

## 5. Investigator Recommended Action Checklist
"""
    for act in actions:
        md_report += f"- [ ] {act}\n"

    if copilot_data and "ncrp_1930_ticket_draft" in copilot_data:
        ticket = copilot_data["ncrp_1930_ticket_draft"]
        md_report += f"""
---

## 6. NCRP 1930 Emergency Freeze Ticket Draft (Wispr Voice Co-Pilot)
- **Ticket ID:** `{ticket.get('ticket_id')}`
- **Amount Involved:** `{ticket.get('amount_involved')}`
- **Payment Channel:** `{ticket.get('payment_channel')}`
- **Freeze Priority:** `{ticket.get('priority')}`
- **Golden Hour Hold Window:** `{ticket.get('golden_hour_window_remaining', 'Active')}`
- **Officer Voice Directive:** *"{ticket.get('officer_dispatch_directive', 'N/A')}"*
"""

    if officer_notes:
        md_report += f"""
---

## 7. Officer Incident Dispatch Notes
> {officer_notes}
"""

    md_report += f"""
---

## 8. Responsible AI Mandate & Evidentiary Disclaimer
> **LEGAL NOTICE & STATUTORY GUARDRAIL:**  
> **{disclaimer}**  
> All acoustic speech biomarkers, vocal jitter measurements, and emotion affinity scores are designed strictly for investigative triage prioritization. They do not constitute judicial proof of honesty, deception, criminal intent, or guilt under the Indian Evidence Act / BNSS.

---
*Report auto-generated by VECNA-Pulse SER Cybercrime Triage System v1.0 on {time_str}*
"""
    return md_report.strip()


def format_forensic_case_report(
    triage_payload: Dict[str, Any],
    officer_notes: Optional[str] = None,
    copilot_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Export a forensic case report in Markdown and JSON formats."""
    call_id = triage_payload.get("call_id", f"CALL-{uuid.uuid4().hex[:4].upper()}")
    timestamp_ms = triage_payload.get("timestamp_ms", int(time.time() * 1000))
    time_str = time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime(timestamp_ms / 1000))

    urgency_score = triage_payload.get("urgency_score", 85)
    urgency_level = triage_payload.get("urgency_level", "CRITICAL")
    dominant_emotion = triage_payload.get("dominant_emotion", "fear")
    caller_tag = triage_payload.get("caller_tag", "Distressed Complainant")

    biomarkers = triage_payload.get("acoustic_biomarkers", {})
    probs = triage_payload.get("emotion_probabilities", {})
    transcript = triage_payload.get("transcript", {})
    redacted_text = transcript.get("raw_redacted", "N/A")
    pii_count = transcript.get("pii_masked_count", 0)
    keywords = transcript.get("detected_keywords", [])

    insights = triage_payload.get("triage_insights", {})
    category = insights.get("crime_category", "Cybercrime Incident")
    actions = insights.get("recommended_actions", [])
    explainability = insights.get("explainability_summary", "Acoustic and keyword metrics combined.")
    disclaimer = insights.get("indicative_disclaimer", INDICATIVE_DISCLAIMER)
    entities = triage_payload.get("extracted_entities") or insights.get("extracted_entities", {})
    stage_info = triage_payload.get("scam_stage") or insights.get("scam_stage", {})
    timeline = triage_payload.get("timeline_segments", [])

    md_report = _build_markdown_report(
        call_id=call_id,
        time_str=time_str,
        urgency_score=urgency_score,
        urgency_level=urgency_level,
        dominant_emotion=dominant_emotion,
        caller_tag=caller_tag,
        biomarkers=biomarkers,
        probs=probs,
        redacted_text=redacted_text,
        pii_count=pii_count,
        keywords=keywords,
        category=category,
        actions=actions,
        explainability=explainability,
        disclaimer=disclaimer,
        entities=entities,
        stage_info=stage_info,
        timeline=timeline,
        copilot_data=copilot_data,
        officer_notes=officer_notes,
    )

    json_packet = {
        "report_id": f"REP-{call_id}",
        "generated_at_utc": time_str,
        "triage_payload": triage_payload,
        "officer_notes": officer_notes,
        "copilot_data": copilot_data,
        "disclaimer": disclaimer,
    }

    return {
        "filename_base": f"VECNA-CASE-REPORT-{call_id}",
        "markdown_report": md_report,
        "json_packet": json_packet,
    }
