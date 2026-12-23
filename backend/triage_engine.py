"""Composite Risk-Based Triage Engine (Score 1-100) for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from backend.nlp_extractor import detect_urgency_keywords

SCAM_TYPE_BASE_WEIGHTS: dict[str, int] = {
    "digital_arrest": 35,
    "investment_scam": 30,
    "kyc_otp": 25,
    "part_time_job": 20,
    "unknown": 10,
}


def score_to_level(score: int) -> str:
    """Map numeric risk score (1-100) to triage severity tier."""
    if score >= 85:
        return "CRITICAL"
    if score >= 65:
        return "HIGH"
    if score >= 40:
        return "MEDIUM"
    return "LOW"


def calculate_risk_score(
    scam_type: str,
    iocs: list[dict[str, Any]],
    transcript_text: str,
    has_syndicate_match: bool = False,
) -> dict[str, Any]:
    """Compute explainable composite risk score (1-100) and breakdown dictionary."""
    base_weight = SCAM_TYPE_BASE_WEIGHTS.get(scam_type, SCAM_TYPE_BASE_WEIGHTS["unknown"])
    ioc_types = {str(item.get("ioc_type", "")).upper() for item in iocs}

    financial_ioc_bonus = (
        15 if ioc_types.intersection({"UPI", "BANK_ACCOUNT", "IFSC", "CRYPTO_WALLET"}) else 0
    )
    phishing_url_bonus = 15 if "URL" in ioc_types else 0
    syndicate_bonus = 20 if has_syndicate_match else 0

    urgency_hits = detect_urgency_keywords(transcript_text)
    urgency_bonus = 10 if urgency_hits else 0

    # Minor additional intelligence bonus for multiple distinct IoC types (capped smoothly)
    raw_total = (
        base_weight
        + financial_ioc_bonus
        + phishing_url_bonus
        + syndicate_bonus
        + urgency_bonus
    )
    # Clamp strictly to [1, 100]
    score = max(1, min(100, raw_total))
    level = score_to_level(score)

    return {
        "risk_score": score,
        "risk_level": level,
        "breakdown": {
            "base_scam_weight": base_weight,
            "scam_type": scam_type,
            "financial_ioc_bonus": financial_ioc_bonus,
            "phishing_url_bonus": phishing_url_bonus,
            "syndicate_match_bonus": syndicate_bonus,
            "urgency_coercion_bonus": urgency_bonus,
            "urgency_keywords_found": urgency_hits[:8],
            "formula": (
                f"Base ({base_weight}) + Financial IoC ({financial_ioc_bonus}) + "
                f"Phishing URL ({phishing_url_bonus}) + Syndicate Link ({syndicate_bonus}) + "
                f"Urgency ({urgency_bonus}) = {score}"
            ),
        },
    }
