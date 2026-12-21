"""Shared configuration and constants for the VECNA-Pulse backend."""

APP_TITLE = "VECNA-Pulse Real-Time SER & Cybercrime Triage API"
APP_VERSION = "3.0.0"
APP_DESCRIPTION = (
    "Real-Time Speech Emotion Analysis, Hardware-Adaptive Engine & "
    "Cybercrime Investigation Console"
)

INDICATIVE_DISCLAIMER = (
    "INDICATIVE TRIAGE SIGNAL ONLY: Vocal emotion and urgency metrics assist call "
    "prioritization and are NOT definitive evidence of caller intent, honesty, or guilt."
)

EMOTION_CLASSES = ("fear", "distress", "nervousness", "anger", "neutral")

NO_SPEECH_TRANSCRIPT = (
    "[No speech detected in audio recording. Please verify audio clarity.]"
)
LIVE_CHUNK_TRANSCRIPT = (
    "Real-time speech chunk processed for acoustic biomarker surveillance."
)

# Keyword weights used for the 40% threat-keyword part of the urgency score.
# Dict order is kept stable because detected keywords are returned in this order.
THREAT_KEYWORDS = {
    "suicide": 98,
    "kill myself": 98,
    "digital arrest": 92,
    "arrest warrant": 90,
    "cbi": 85,
    "police": 75,
    "customs": 80,
    "narcotics": 82,
    "video call": 70,
    "otp": 88,
    "transfer": 78,
    "money deducted": 85,
    "upi": 80,
    "anydesk": 88,
    "teamviewer": 85,
    "rustdesk": 85,
    "quicksupport": 85,
    "screen share": 80,
    "blackmail": 90,
    "extortion": 90,
    "webcam": 85,
    "leak video": 92,
    "hacked": 80,
    "compromised": 75,
    "apk": 80,
    "unauthorized": 75,
    "mule account": 65,
    "freeze account": 80,
    # Hinglish & Indic cybercrime phrases:
    "paise kat gaye": 88,
    "paise deduct ho gaye": 88,
    "digital arrest bol rahe hain": 94,
    "police bol rahi hai": 80,
    "screen share karwaya": 85,
    "app download karne ko bola": 85,
    "otp bataya tha": 90,
    "otp maang rahe hain": 90,
    "video call band mat karo": 92,
    "trai": 80,
    "mumbai police": 85,
    "cyber crime branch": 85,
    "fedex": 75,
    "narcotics control bureau": 85,
}

# Sample WAV lookup for GET /api/sample-audio/{scenario}.
SAMPLE_AUDIO_FILES = {
    "digital_arrest": "panic_victim.wav",
    "panic_victim": "panic_victim.wav",
    "call_2026_0891": "panic_victim.wav",
    "upi_fraud": "nervous_caller.wav",
    "nervous_caller": "nervous_caller.wav",
    "call_2026_0892": "nervous_caller.wav",
    "distressed_victim": "angry_caller.wav",
    "sextortion": "angry_caller.wav",
    "angry_caller": "angry_caller.wav",
    "call_2026_0893": "angry_caller.wav",
    "informant": "nervous_caller.wav",
    "call_2026_0894": "nervous_caller.wav",
}
DEFAULT_SAMPLE_AUDIO = "panic_victim.wav"
