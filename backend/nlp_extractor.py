"""Hybrid Entity / IoC Extractor combining high-precision regex + local Ollama fallback."""

from __future__ import annotations

import json
import re
from typing import Any

import httpx

from backend.config import settings

# Common email domains to exclude when matching UPI handles (user@provider)
COMMON_EMAIL_DOMAINS = {
    "gmail.com",
    "gmail",
    "yahoo.com",
    "yahoo.co.in",
    "yahoo",
    "outlook.com",
    "hotmail.com",
    "live.com",
    "icloud.com",
    "proton.me",
    "protonmail.com",
    "rediffmail.com",
    "zoho.com",
    "yandex.com",
    "aol.com",
    "mail.com",
    "example.com",
    "gov.in",
    "nic.in",
}

KNOWN_UPI_HANDLES = {
    "okaxis", "okhdfcbank", "okicici", "oksbi", "ybl", "ibl", "axl",
    "paytm", "upi", "apl", "rapl", "fbl", "jio", "pingpay", "kotak",
    "idfcbank", "indus", "barodampay", "cbin", "pnb", "sib", "federal",
    "bandhan", "rbl", "aubank", "postbank", "freecharge", "ikwik", "airtel",
    "waaxis", "wahdfcbank", "waicici", "wasbi", "hdfcbank", "icici", "sbi",
    "slice", "jupiteraxis", "naviaxis", "ptyes", "ptsbi", "pthdfc", "ptaxis",
    "fam", "superyes", "mbk", "hsbc", "sc", "citi",
}

UPI_RE = re.compile(r"\b([a-zA-Z0-9][a-zA-Z0-9._-]{1,63}@[a-zA-Z][a-zA-Z0-9.-]{1,31})\b")
PHONE_RE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?([6-9]\d{9})(?!\d)")
IFSC_RE = re.compile(r"\b([A-Z]{4}0[A-Z0-9]{6})\b")
URL_RE = re.compile(
    r"(?:https?://[^\s<>'\"()]+|"
    r"\b(?:bit\.ly|tinyurl\.com|t\.me|rb\.gy|cutt\.ly|shorturl\.at|is\.gd|goo\.gl)/[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=-]+)",
    re.IGNORECASE,
)
BANK_CONTEXT_RE = re.compile(
    r"(?:a/c|acct|account|acc|bank|escrow|nodal|ifsc|transfer|neft|rtgs|imps|deposit|खाते|கணக்கு)"
    r"[^0-9]{0,28}(\d{9,18})(?!\d)",
    re.IGNORECASE,
)
BTC_RE = re.compile(r"\b(?:bc1[a-zA-HJ-NP-Z0-9]{25,59}|[13][a-km-zA-HJ-NP-Z1-9]{25,34})\b")
ETH_RE = re.compile(r"\b(0x[a-fA-F0-9]{40})\b")
TRC20_RE = re.compile(r"\b(T[1-9A-HJ-NP-Za-km-z]{25,33})\b")
SYNTH_TRC20_RE = re.compile(r"\b(T[A-Za-z0-9]{25,35})\b")

# Urgency / coercion indicators across English, Tanglish, Tamil, Hinglish, Hindi
URGENCY_KEYWORDS = [
    "arrest", "urgent", "blocked", "block", "freeze", "frozen", "police",
    "cbi", "warrant", "fir", "court", "jail", "suspend", "suspended", "immediately",
    "right now", "within 2 hours", "expire", "expired", "disconnect", "confidential",
    "don't tell", "money laundering", "seized", "ncb", "ed ", "penalty", "fine",
    "கைது", "உடனே", "முடக்கப்படும்", "காவல்", "வழக்கு", "சிறை", "அவசரம்",
    "udane", "kaidhu", "arrest", "block aagum",
    "giraftar", "turant", "band ho jayega", "jaldi", "अरेस्ट", "तुरंत", "वारंट", "चेतावनी",
]


def detect_urgency_keywords(text: str) -> list[str]:
    """Return distinct urgency/coercion keywords found in text."""
    lower = text.lower()
    found: list[str] = []
    for kw in URGENCY_KEYWORDS:
        if kw in lower and kw not in found:
            found.append(kw.strip())
    return found


def normalize_indian_phone(raw_ten_digits: str) -> str:
    """Normalize a 10-digit Indian mobile number into canonical +91XXXXXXXXXX form."""
    digits = re.sub(r"\D", "", raw_ten_digits)
    if len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    return f"+91{digits}" if len(digits) == 10 else raw_ten_digits


def _extract_regex(text: str) -> list[dict[str, Any]]:
    """Run high-precision deterministic regex extraction for all IoC types."""
    found: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()

    def add(ioc_type: str, value: str, confidence: float) -> None:
        cleaned = value.strip().rstrip(".,;:!?)\"'")
        key = (ioc_type, cleaned.lower())
        if cleaned and key not in seen:
            seen.add(key)
            found.append({"ioc_type": ioc_type, "value": cleaned, "confidence": confidence})

    # 1. URLs (extract first so we don't accidentally parse query tokens badly)
    for m in URL_RE.finditer(text):
        url_val = m.group(0)
        if not url_val.lower().startswith(("http://", "https://")):
            url_val = f"https://{url_val}"
        add("URL", url_val, 0.96)

    # 2. UPI IDs (exclude standard email domains)
    for m in UPI_RE.finditer(text):
        candidate = m.group(1).lower()
        _, domain = candidate.split("@", 1)
        if domain in COMMON_EMAIL_DOMAINS:
            continue
        # Higher confidence for recognized Indian PSP handles
        if domain in KNOWN_UPI_HANDLES:
            add("UPI", candidate, 0.98)
        elif "." not in domain and len(domain) <= 12:
            # Typical VPA handle like user@bankhandle without TLD
            add("UPI", candidate, 0.88)

    # 3. IFSC codes
    for m in IFSC_RE.finditer(text.upper()):
        add("IFSC", m.group(1), 0.97)

    # 4. Bank account numbers (near bank keywords)
    bank_digits_set: set[str] = set()
    for m in BANK_CONTEXT_RE.finditer(text):
        acct = m.group(1)
        bank_digits_set.add(acct)
        add("BANK_ACCOUNT", acct, 0.93)

    # 5. Indian phone numbers (skip values that match an extracted bank account)
    for m in PHONE_RE.finditer(text):
        ten = m.group(1)
        if any(ten == acct or ten in acct for acct in bank_digits_set):
            continue
        add("PHONE", normalize_indian_phone(ten), 0.95)

    # 6. Crypto wallets (BTC / ETH / USDT-TRC20)
    for m in ETH_RE.finditer(text):
        add("CRYPTO_WALLET", m.group(1), 0.95)
    for m in BTC_RE.finditer(text):
        add("CRYPTO_WALLET", m.group(1), 0.90)
    trc_matches = list(TRC20_RE.finditer(text))
    if trc_matches:
        for m in trc_matches:
            add("CRYPTO_WALLET", m.group(1), 0.94)
    elif "usdt" in text.lower() or "trc20" in text.lower() or "wallet" in text.lower():
        # Support clearly formatted synthetic TRC20 wallets in demo scenarios
        for m in SYNTH_TRC20_RE.finditer(text):
            add("CRYPTO_WALLET", m.group(1), 0.82)

    return found


def _extract_with_ollama_fallback(text: str) -> list[dict[str, Any]]:
    """Optional local Ollama extraction fallback when regex finds nothing and Ollama is live."""
    if not settings.ENABLE_LLM_EXTRACTION_FALLBACK:
        return []

    prompt = (
        "Extract cybercrime Indicators of Compromise (IoCs) from this message. "
        "Return ONLY a JSON array of objects with keys 'ioc_type' "
        "(one of UPI, PHONE, BANK_ACCOUNT, IFSC, URL, CRYPTO_WALLET) and 'value'. "
        "If none exist, return [].\n\n"
        f"Message: {text}"
    )
    try:
        with httpx.Client(timeout=min(settings.OLLAMA_TIMEOUT, 6.0)) as client:
            resp = client.post(
                f"{settings.OLLAMA_BASE_URL}/api/generate",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json",
                },
            )
            if resp.status_code != 200:
                return []
            raw = resp.json().get("response", "[]")
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                parsed = parsed.get("iocs", [])
            if not isinstance(parsed, list):
                return []
            valid_types = {"UPI", "PHONE", "BANK_ACCOUNT", "IFSC", "URL", "CRYPTO_WALLET"}
            results: list[dict[str, Any]] = []
            for item in parsed:
                if not isinstance(item, dict):
                    continue
                t = str(item.get("ioc_type", "")).upper().strip()
                v = str(item.get("value", "")).strip()
                if t in valid_types and v:
                    if t == "PHONE":
                        v = normalize_indian_phone(v)
                    results.append({"ioc_type": t, "value": v, "confidence": 0.72})
            return results
    except Exception:
        # Offline / Ollama paused: gracefully return empty list
        return []


def extract_iocs(text: str, use_llm_fallback: bool = True) -> list[dict[str, Any]]:
    """Extract IoCs from text using regex first, with optional local Ollama fallback."""
    results = _extract_regex(text)
    if not results and use_llm_fallback and len(text) >= 12:
        results = _extract_with_ollama_fallback(text)
    return results
