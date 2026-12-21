"""Triage coordinator: combines text analysis, offline rules, and BYOK insights."""

from typing import Any, Dict, List, Tuple

from .providers import call_byok_llm
from .text_analysis import (
    build_offline_playbook,
    calculate_urgency,
    classify_crime_category,
    detect_scam_attack_stage,
    detect_threat_keywords,
    extract_cyber_entities,
    redact_pii,
)


async def generate_triage_insights(
    raw_transcript: str,
    emotion_probs: Dict[str, float],
    biomarkers: Dict[str, Any],
    provider: str = "offline",
    api_key: str = "",
) -> Tuple[Dict[str, Any], Dict[str, Any], int, str]:
    """Build transcript audit info and decision-support insights.

    Returns (transcript_info, insights, urgency_score, urgency_level).
    """
    redacted_text, pii_count = redact_pii(raw_transcript)
    keywords = detect_threat_keywords(raw_transcript)
    extracted_entities = extract_cyber_entities(raw_transcript)
    scam_stage = detect_scam_attack_stage(raw_transcript, keywords, extracted_entities)
    crime_category = classify_crime_category(raw_transcript, keywords)
    urgency_score, urgency_level = calculate_urgency(emotion_probs, keywords)

    insights = await call_byok_llm(
        provider=provider,
        api_key=api_key,
        transcript=redacted_text,
        crime_category=crime_category,
        urgency_score=urgency_score,
        biomarkers=biomarkers,
    )
    if not insights:
        insights = build_offline_playbook(
            crime_category=crime_category,
            urgency_score=urgency_score,
            biomarkers=biomarkers,
            keywords=keywords,
        )

    insights["extracted_entities"] = extracted_entities
    insights["scam_stage"] = scam_stage

    transcript_info = {
        "raw_redacted": redacted_text,
        "pii_masked_count": pii_count,
        "detected_keywords": keywords,
    }
    return transcript_info, insights, urgency_score, urgency_level


def build_triage_payload(
    *,
    call_id: str,
    timestamp_ms: int,
    caller_tag: str,
    urgency_score: int,
    urgency_level: str,
    dominant_emotion: str,
    emotion_probabilities: Dict[str, float],
    acoustic_biomarkers: Dict[str, Any],
    transcript: Dict[str, Any],
    triage_insights: Dict[str, Any],
    timeline_segments: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Return a complete TriagePayload with the response fields in API order."""
    return {
        "call_id": call_id,
        "timestamp_ms": timestamp_ms,
        "caller_tag": caller_tag,
        "urgency_score": urgency_score,
        "urgency_level": urgency_level,
        "dominant_emotion": dominant_emotion,
        "emotion_probabilities": emotion_probabilities,
        "acoustic_biomarkers": acoustic_biomarkers,
        "transcript": transcript,
        "extracted_entities": triage_insights.get("extracted_entities"),
        "scam_stage": triage_insights.get("scam_stage"),
        "triage_insights": triage_insights,
        "timeline_segments": timeline_segments,
    }
