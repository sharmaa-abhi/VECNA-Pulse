"""Deterministic text analysis: PII redaction, threat keywords, entities, scam stage."""

import re
from typing import Any, Dict, List, Optional, Tuple

from .config import INDICATIVE_DISCLAIMER, THREAT_KEYWORDS


# ---------------------------------------------------------------------------
# PII redaction
# ---------------------------------------------------------------------------

AADHAAR_PATTERN = r"\b\d{4}[-\s]?\d{4}[-\s]?\d{4}\b"
PHONE_PATTERN = r"\b(?:\+91[-\s]?)?[6-9]\d{9}\b"
OTP_KEYWORD_PATTERN = r"(?i)\b(otp|code|pin|verification\s*code)\s*(?:is|:)?\s*(\d{4,6})\b"
OTP_STANDALONE_PATTERN = r"(?i)\bOTP\s+(\d{4,6})\b"
ACCOUNT_PATTERN = (
    r"(?i)\b(?:account|acct|a/c)\s*(?:ending|no\.?|number)?\s*[:#-]?\s*(\d{4,18})\b"
)
LONG_DIGITS_PATTERN = r"\b\d{11,18}\b"


def redact_pii(text: str) -> Tuple[str, int]:
    """Mask phone numbers, Aadhaar numbers, OTPs, and bank account numbers.

    Returns (redacted_text, count_masked).
    """
    if not text:
        return text, 0

    count = 0
    masked_text = text

    for pattern, replacement in (
        (AADHAAR_PATTERN, "[REDACTED-Aadhaar]"),
        (PHONE_PATTERN, "[REDACTED-PHONE]"),
    ):
        matches = list(re.finditer(pattern, masked_text))
        if matches:
            count += len(matches)
            masked_text = re.sub(pattern, replacement, masked_text)

    def otp_repl(match: re.Match) -> str:
        nonlocal count
        count += 1
        return f"{match.group(1)} [REDACTED-OTP]"

    masked_text = re.sub(OTP_KEYWORD_PATTERN, otp_repl, masked_text)

    otp_matches = list(re.finditer(OTP_STANDALONE_PATTERN, masked_text))
    if otp_matches:
        count += len(otp_matches)
        masked_text = re.sub(OTP_STANDALONE_PATTERN, "OTP [REDACTED-OTP]", masked_text)

    def acct_repl(match: re.Match) -> str:
        nonlocal count
        count += 1
        return "account ending [REDACTED-ACCT]"

    masked_text = re.sub(ACCOUNT_PATTERN, acct_repl, masked_text)

    long_matches = list(re.finditer(LONG_DIGITS_PATTERN, masked_text))
    if long_matches:
        count += len(long_matches)
        masked_text = re.sub(LONG_DIGITS_PATTERN, "[REDACTED-ACCT]", masked_text)

    return masked_text, count


# ---------------------------------------------------------------------------
# Threat keyword detection
# ---------------------------------------------------------------------------

def detect_threat_keywords(text: str) -> List[str]:
    """Find cybercrime keywords present in the transcript."""
    if not text:
        return []

    lower_text = text.lower()
    return [kw for kw in THREAT_KEYWORDS if kw in lower_text]


# ---------------------------------------------------------------------------
# Cybercrime entity extraction
# ---------------------------------------------------------------------------

AMOUNT_PATTERNS = (
    r"(?i)(?:₹|rs\.?|inr)\s*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?|\d+(?:\.\d+)?)\s*(lakh|crore|thousand|k)?",
    r"(?i)(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?|\d+(?:\.\d+)?)\s*(lakh|crore|thousand|k)?\s*(?:rupees|inr|rs\.?)",
    r"(?i)(?:transfer(?:red)?|deducted|stolen|paid|demanding|extortion|loss|kat gaye|deduct ho gaye)\s*(?:of)?\s*(?:₹|rs\.?|inr)?\s*(\d{1,3}(?:,\d{2,3})*(?:\.\d{2})?|\d+)",
)

UPI_PATTERN = (
    r"(?i)\b([a-zA-Z0-9.\-_]{2,50}@(?!gmail|google|yahoo|outlook|hotmail|proton|icloud|gov\.in|nic\.in)"
    r"[a-zA-Z0-9_\-]+(?:\.[a-zA-Z0-9_\-]+)?)\b"
)
UTR_PREFIX_PATTERN = r"(?i)\bUTR[-\s:]*([A-Za-z0-9-]{10,24})\b"
UTR_REFERENCE_PATTERN = (
    r"(?i)(?:utr|reference|rrn|txn|transaction\s*(?:id|no|num|ref)?)[-:\s#]*(\d{12})\b"
)
REMOTE_TOOLS = (
    "AnyDesk", "TeamViewer", "RustDesk", "QuickSupport",
    "Zoho Assist", "ApowerMirror", "AirDroid",
)
AGENCY_PATTERNS = (
    (r"(?i)\b(CBI|Central Bureau of Investigation)\b", "CBI"),
    (r"(?i)\b(Mumbai Police)\b", "Mumbai Police"),
    (r"(?i)\b(Cyber\s*Crime\s*Branch|Cyber\s*Cell|Cyber\s*Police)\b", "Cyber Crime Branch"),
    (r"(?i)\b(TRAI|Telecom Regulatory Authority)\b", "TRAI"),
    (r"(?i)\b(Narcotics Control Bureau|NCB)\b", "Narcotics Control Bureau"),
    (r"(?i)\b(Customs(?:\s*Department)?)\b", "Customs"),
    (r"(?i)\b(FedEx(?:\s*Security|\s*Courier)?)\b", "FedEx"),
    (r"(?i)\b(Enforcement Directorate|ED)\b", "Enforcement Directorate"),
    (r"(?i)\b(Delhi Police)\b", "Delhi Police"),
    (r"(?i)\b(Police)\b", "Police"),
)


def _extract_amount(text: str) -> Optional[str]:
    for pattern in AMOUNT_PATTERNS[:2]:
        match = re.search(pattern, text)
        if match:
            value = match.group(1).strip()
            suffix = f" {match.group(2).strip()}" if match.group(2) else ""
            return f"₹{value}{suffix}"

    match = re.search(AMOUNT_PATTERNS[2], text)
    if match and len(match.group(1)) >= 3:
        return f"₹{match.group(1).strip()}"
    return None


def _extract_remote_tool(text: str) -> Optional[str]:
    for tool in REMOTE_TOOLS:
        if not re.search(rf"\b{tool}\b", text, re.I):
            continue

        session = re.search(
            rf"(?i){tool}[^.\n]*?(?:session|code|id)?\s*[:#-]?\s*"
            r"(\d{3}[\s-]\d{3}[\s-]\d{3}|\d{9,10})",
            text,
        )
        if session:
            return f"{tool} (Session: {session.group(1).strip()})"
        if re.search(r"(?i)quicksupport", text) and "quicksupport" not in tool.lower():
            return f"{tool} QuickSupport APK"
        if re.search(r"(?i)apk", text):
            return f"{tool} APK"
        return tool

    apk_match = re.search(r"(?i)([a-zA-Z0-9_\- ]{3,25}\s*APK)", text)
    if apk_match and "download" not in apk_match.group(1).lower():
        return apk_match.group(1).strip()
    return None


def _extract_phone(text: str) -> Optional[str]:
    if "[REDACTED-PHONE]" in text:
        return "[REDACTED-PHONE]"

    phone_match = re.search(
        r"(?:(?:\+91|91)[-\s]?)?[6-9]\d{4}[-\s]?\d{5}\b|(?:(?:\+91|91)[-\s]?)?[6-9]\d{9}\b",
        text,
    )
    return phone_match.group(0).strip() if phone_match else None


def extract_cyber_entities(text: str) -> Dict[str, Any]:
    """Extract amount, mule UPI, UTR, remote tool, agency, and caller phone."""
    if not text:
        return {
            "amount": None,
            "mule_upi": None,
            "utr_number": None,
            "remote_apk": None,
            "impersonated_agency": None,
            "caller_phone": None,
        }

    upi_match = re.search(UPI_PATTERN, text)
    utr_number = None
    utr_match = re.search(UTR_PREFIX_PATTERN, text)
    if utr_match:
        raw = utr_match.group(0).strip()
        utr_number = raw if raw.upper().startswith("UTR") else f"UTR-{utr_match.group(1).strip()}"
    else:
        ref_match = re.search(UTR_REFERENCE_PATTERN, text)
        if ref_match:
            utr_number = f"UTR-{ref_match.group(1).strip()}"

    impersonated_agency = None
    for pattern, name in AGENCY_PATTERNS:
        if re.search(pattern, text):
            impersonated_agency = name
            break

    return {
        "amount": _extract_amount(text),
        "mule_upi": upi_match.group(1).strip() if upi_match else None,
        "utr_number": utr_number,
        "remote_apk": _extract_remote_tool(text),
        "impersonated_agency": impersonated_agency,
        "caller_phone": _extract_phone(text),
    }


# ---------------------------------------------------------------------------
# Scam attack stage & crime category
# ---------------------------------------------------------------------------

def detect_scam_attack_stage(
    text: str = "",
    threat_keywords: Optional[List[str]] = None,
    extracted_entities: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Classify the scam attack stage from 1 (impersonation) to 4 (liquidation)."""
    lower = (text or "").lower()
    kw_list = [k.lower() for k in (threat_keywords or [])]
    entities = extracted_entities or {}

    has_remote_tool = bool(entities.get("remote_apk"))
    is_stage_4 = (
        bool(entities.get("utr_number"))
        or bool(entities.get("mule_upi"))
        or "otp bataya tha" in kw_list
        or "otp maang rahe hain" in kw_list
        or "paise kat gaye" in kw_list
        or "paise deduct ho gaye" in kw_list
        or "mule account" in kw_list
        or "cbi.officer.desk@sbi" in lower
        or "mule.fastpay@icici" in lower
        or ("otp" in kw_list and any(w in lower for w in ["demanding", "transfer", "deducted", "share"]))
        or (bool(entities.get("amount")) and any(w in lower for w in ["transfer", "demanding otp", "paid"]))
    )
    is_stage_3 = (
        has_remote_tool
        or "screen share karwaya" in kw_list
        or "app download karne ko bola" in kw_list
        or any(k in kw_list for k in ["anydesk", "teamviewer", "rustdesk", "quicksupport", "screen share", "apk"])
        or any(w in lower for w in ["anydesk", "quicksupport", "screen share"])
    )
    is_stage_2 = (
        "digital arrest bol rahe hain" in kw_list
        or "video call band mat karo" in kw_list
        or any(k in kw_list for k in ["digital arrest", "arrest warrant", "blackmail", "extortion", "webcam", "leak video", "kill myself", "suicide"])
        or any(w in lower for w in ["blackmail", "extortion", "morphed", "leak video", "digital arrest"])
    )
    is_stage_1 = (
        bool(entities.get("impersonated_agency"))
        or "police bol rahi hai" in kw_list
        or any(k in kw_list for k in ["cbi", "police", "customs", "trai", "narcotics", "fedex"])
        or any(w in lower for w in ["cbi", "police", "customs", "trai"])
    )

    stage_4 = {
        "stage_number": 4,
        "stage_name": "ASSET LIQUIDATION",
        "stage_desc": "Urgent fund transfer, OTP request, mule routing, or security verification deposit in progress.",
        "next_action": "Initiate immediate 1930 NCRP golden-hour freeze on beneficiary accounts and transaction UTR.",
    }
    stage_3 = {
        "stage_number": 3,
        "stage_name": "DEVICE INFILTRATION",
        "stage_desc": "Screen share, downloading malicious APK, or remote desktop tool (AnyDesk/TeamViewer) active.",
        "next_action": "Order caller to enable Airplane Mode, disconnect Wi-Fi, and uninstall remote access tools.",
    }
    stage_2 = {
        "stage_number": 2,
        "stage_name": "DIGITAL COERCION",
        "stage_desc": "Threatening arrest, illegal parcels, video call isolation, or blackmail intimidation.",
        "next_action": "Instruct caller to immediately disconnect scammer call and do not transfer compromise funds.",
    }
    stage_1 = {
        "stage_number": 1,
        "stage_name": "AUTHORITY IMPERSONATION",
        "stage_desc": "Claiming to be police, CBI, TRAI, customs, or official courier.",
        "next_action": "Advise caller law enforcement never conducts inquiries or arrests over phone/video calls.",
    }

    if is_stage_4 and not has_remote_tool:
        return dict(stage_4)
    if is_stage_3:
        return dict(stage_3)
    if is_stage_4:
        return dict(stage_4)
    if is_stage_2:
        return dict(stage_2)
    if is_stage_1:
        return dict(stage_1)
    return {
        "stage_number": 1,
        "stage_name": "AUTHORITY IMPERSONATION",
        "stage_desc": "Initial fraudulent contact or authority impersonation suspicion.",
        "next_action": "Verify caller credentials and log incoming telephone reference.",
    }


CATEGORY_RULES = (
    (
        "Digital Arrest Extortion / Impersonation of Law Enforcement",
        ["digital arrest", "arrest warrant", "cbi", "police", "customs", "narcotics",
         "digital arrest bol rahe hain", "police bol rahi hai", "trai",
         "mumbai police", "cyber crime branch", "fedex", "narcotics control bureau"],
    ),
    (
        "Sextortion / Cyber Blackmail & Intimidation",
        ["blackmail", "extortion", "webcam", "leak video", "suicide", "kill myself"],
    ),
    (
        "Remote Access Fraud / Device Takeover (AnyDesk/TeamViewer)",
        ["anydesk", "teamviewer", "rustdesk", "quicksupport", "screen share",
         "screen share karwaya", "app download karne ko bola"],
    ),
    (
        "Active UPI Fraud / Unauthorized Financial Drain",
        ["otp", "transfer", "money deducted", "upi", "unauthorized",
         "paise kat gaye", "paise deduct ho gaye", "otp bataya tha", "otp maang rahe hain"],
    ),
)


def classify_crime_category(text: str, keywords: List[str]) -> str:
    """Classify the crime category from detected threat keywords and context."""
    if "[Language not supported" in text:
        return "Non-English Audio / Language Not Supported"
    if "[No speech detected" in text:
        return "Unintelligible Audio / No Speech Detected"

    kw_set = {k.lower() for k in keywords}
    for category, triggers in CATEGORY_RULES:
        if any(t in kw_set for t in triggers):
            return category
    if "mule account" in kw_set:
        return "Cybercrime Syndicate / Money Mule Account Ring"
    return "General Cyber Incident / Financial Fraud Suspicion"


# ---------------------------------------------------------------------------
# Urgency score
# ---------------------------------------------------------------------------

def calculate_urgency(
    emotion_probs: Dict[str, float], keywords: List[str]
) -> Tuple[int, str]:
    """Combine vocal distress (60%) and threat keywords (40%) into urgency 0-100."""
    acoustic_score = (
        emotion_probs.get("fear", 0.0) * 100.0 * 1.0
        + emotion_probs.get("distress", 0.0) * 100.0 * 0.95
        + emotion_probs.get("nervousness", 0.0) * 100.0 * 0.70
        + emotion_probs.get("anger", 0.0) * 100.0 * 0.60
        + emotion_probs.get("neutral", 0.0) * 100.0 * 0.15
    )

    if keywords:
        keyword_score = max(THREAT_KEYWORDS.get(kw.lower(), 40) for kw in keywords)
        if len(keywords) > 2:
            keyword_score = min(100, keyword_score + 8)
    else:
        keyword_score = 25.0

    composite = int(round(0.60 * acoustic_score + 0.40 * keyword_score))
    urgency_score = max(5, min(100, composite))

    if urgency_score >= 80:
        urgency_level = "CRITICAL"
    elif urgency_score >= 60:
        urgency_level = "HIGH"
    elif urgency_score >= 40:
        urgency_level = "MEDIUM"
    else:
        urgency_level = "LOW"
    return urgency_score, urgency_level


# ---------------------------------------------------------------------------
# Offline decision-support playbook
# ---------------------------------------------------------------------------

DIGITAL_ARREST_ACTIONS = [
    "1. Instruct caller immediately to DISCONNECT the scammer's video call and NOT share any OTP or screen share.",
    "2. Reassure the victim that Indian Law Enforcement (CBI/ED/State Police) never conduct arrests or interrogations over Skype/WhatsApp video.",
    "3. Collect fraudulent bank accounts / UPI handles and log immediate 1930 NCRP financial freeze request.",
    "4. Verify caller physical safety and advise filing an official complaint on cybercrime.gov.in.",
]
SEXTORTION_ACTIONS = [
    "1. Advise caller to halt all communication and strictly DO NOT transfer any money or compromise payments.",
    "2. Direct victim to preserve all chat screenshots, suspect phone numbers, and social media profile URLs as evidence.",
    "3. Guide caller to report and block suspect profiles on social media and flag revenge porn to TakeItDown / cyber cell.",
    "4. Activate psychological support protocol and assure caller of complete investigative confidentiality.",
]
REMOTE_ACCESS_ACTIONS = [
    "1. Order victim to immediately turn on Airplane Mode or disconnect Wi-Fi/Mobile Data on the compromised device.",
    "2. Uninstall remote access applications (AnyDesk, TeamViewer, RustDesk, QuickSupport) and inspect accessibility permissions.",
    "3. Contact bank helpline to block net banking credentials, UPI access, and ATM cards immediately.",
    "4. Capture router IP logs and device transaction history for cyber forensics inspection.",
]
UPI_FRAUD_ACTIONS = [
    "1. Instruct caller to open their banking application and freeze UPI transactions / block debit cards immediately.",
    "2. Collect transaction UTR (Unique Transaction Reference) numbers and beneficiary UPI handles for golden-hour freeze.",
    "3. Initiate emergency 1930 NCRP cyber fraud ticket to freeze beneficiary bank accounts within the Golden Hour window.",
    "4. Advise caller to change UPI PINs and never authorize reverse-charge collect requests.",
]
UNSUPPORTED_LANGUAGE_ACTIONS = [
    "1. Language not supported: Re-route call to regional language translation officer.",
    "2. Determine caller language (Hindi, Tamil, Telugu, Mandarin, etc.) and confirm physical safety.",
    "3. Record incoming telephone number and transaction reference UTR.",
]
NO_SPEECH_ACTIONS = [
    "1. Verify caller line connection and audio input quality.",
    "2. Request complainant to state emergency details clearly.",
    "3. If silent call persists, initiate callback protocol.",
]
GENERAL_ACTIONS = [
    "1. Log caller statements and cross-reference suspect phone numbers and bank accounts against the NCRP mule database.",
    "2. Verify whether any financial loss has taken place or if this is a preventive cyber intel tip.",
    "3. Issue cyber advisories for caller and schedule follow-up verification with jurisdictional cyber unit.",
]


def build_offline_playbook(
    crime_category: str,
    urgency_score: int,
    biomarkers: Dict[str, Any],
    keywords: List[str],
) -> Dict[str, Any]:
    """Deterministic rule-based playbook and explainability generator."""
    pitch = biomarkers.get("pitch_hz", 180.0)
    jitter = biomarkers.get("jitter_tremor_pct", 1.5)
    sps = biomarkers.get("speech_rate_sps", 4.0)

    if "Language Not Supported" in crime_category:
        actions = UNSUPPORTED_LANGUAGE_ACTIONS
        explain = (
            "Voice audio contains speech in a non-English or unsupported language. "
            "Manual translation is required for transcript keyword screening."
        )
    elif "No Speech Detected" in crime_category:
        actions = NO_SPEECH_ACTIONS
        explain = "Audio signal contained no clear spoken words. Acoustic parameters logged."
    elif "Digital Arrest" in crime_category:
        actions = DIGITAL_ARREST_ACTIONS
        explain = (
            f"Urgency {urgency_score}/100 triggered by elevated vocal tremor ({jitter}% jitter), "
            f"speech rate ({sps} syl/sec), and active digital arrest impersonation threats."
        )
    elif "Sextortion" in crime_category:
        actions = SEXTORTION_ACTIONS
        explain = (
            f"Urgency {urgency_score}/100 triggered by high acoustic distress and cyber blackmail keywords."
        )
    elif "Remote Access" in crime_category or "AnyDesk" in crime_category:
        actions = REMOTE_ACCESS_ACTIONS
        explain = (
            f"Urgency {urgency_score}/100 triggered by remote access takeover indicators and heightened vocal agitation."
        )
    elif "Active UPI" in crime_category:
        actions = UPI_FRAUD_ACTIONS
        explain = (
            f"Urgency {urgency_score}/100 driven by active unauthorized financial drain keywords "
            f"({', '.join(keywords[:3])}) and elevated vocal pitch ({pitch} Hz)."
        )
    else:
        actions = GENERAL_ACTIONS
        explain = (
            f"Urgency {urgency_score}/100 reflects baseline caller concern with stable vocal biomarkers "
            f"({pitch} Hz, {jitter}% jitter)."
        )

    return {
        "crime_category": crime_category,
        "recommended_actions": list(actions),
        "explainability_summary": explain,
        "indicative_disclaimer": INDICATIVE_DISCLAIMER,
    }
