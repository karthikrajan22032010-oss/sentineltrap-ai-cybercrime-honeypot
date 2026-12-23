"""Automated legal mapping engine for BNS 2023, IT Act 2000 & legacy IPC notes."""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Any

from backend.config import settings


@lru_cache(maxsize=1)
def load_legal_rules() -> dict[str, Any]:
    """Load legal mapping rules from data/legal_rules.json."""
    with open(settings.LEGAL_RULES_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def get_all_available_sections() -> list[dict[str, Any]]:
    """Return the full catalog of supported legal sections for HITL editing."""
    return load_legal_rules().get("sections", [])


def map_legal_sections(
    scam_type: str,
    iocs: list[dict[str, Any]],
    transcript_text: str,
) -> list[dict[str, Any]]:
    """Map conversation intent and extracted IoCs to applicable statutory sections."""
    rules = load_legal_rules().get("sections", [])
    text_lower = transcript_text.lower()
    ioc_types = {str(item.get("ioc_type", "")).upper() for item in iocs}

    matched: list[dict[str, Any]] = []
    for rule in rules:
        reasons: list[str] = []

        if scam_type in rule.get("scam_types", []):
            reasons.append(f"Scam pattern matches '{scam_type}'")

        triggered_iocs = sorted(ioc_types.intersection(rule.get("ioc_triggers", [])))
        if triggered_iocs:
            reasons.append(f"IoCs detected: {', '.join(triggered_iocs)}")

        kw_hits = [
            kw for kw in rule.get("keyword_triggers", []) if kw.lower() in text_lower
        ]
        if kw_hits:
            sample_hits = ", ".join(kw_hits[:4])
            reasons.append(f"Keywords matched: {sample_hits}")

        # Strict threshold: match if scam_type + (ioc or keyword), or >=2 keywords, or high-signal IoC
        should_include = False
        if rule["section_code"] == "BNS 318(4)":
            should_include = bool(
                triggered_iocs or kw_hits or scam_type in ("part_time_job", "investment_scam")
            )
        elif rule["section_code"] == "BNS 319(2)":
            should_include = bool(
                scam_type in ("digital_arrest", "kyc_otp") or len(kw_hits) >= 1
            )
        elif rule["section_code"] == "IT Act 66D":
            should_include = bool(triggered_iocs or kw_hits or scam_type != "unknown")
        elif rule["section_code"] == "IT Act 66C":
            should_include = bool(scam_type == "kyc_otp" or any(k in text_lower for k in ("otp", "kyc", "password", "pin", "ஓடிபி", "கேஒய்சி")))
        elif rule["section_code"] == "BNS 308(2)":
            should_include = bool(scam_type == "digital_arrest" or len(kw_hits) >= 2)
        else:
            should_include = bool(reasons)

        if should_include and reasons:
            matched.append(
                {
                    "section_code": rule["section_code"],
                    "act": rule["act"],
                    "title": rule["title"],
                    "description": rule["description"],
                    "ipc_equivalent": rule["ipc_equivalent"],
                    "max_penalty": rule["max_penalty"],
                    "classification": rule["classification"],
                    "match_reasons": reasons,
                    "priority": rule.get("priority", 99),
                }
            )

    matched.sort(key=lambda s: s["priority"])
    return matched


def build_sections_by_codes(codes: list[str], custom_note: str = "") -> list[dict[str, Any]]:
    """Construct verified legal section entries from officer-selected section codes."""
    catalog = {sec["section_code"]: sec for sec in get_all_available_sections()}
    selected: list[dict[str, Any]] = []
    for code in codes:
        if code in catalog:
            sec = dict(catalog[code])
            sec["match_reasons"] = [
                custom_note.strip() if custom_note.strip() else "Verified & confirmed by HITL Officer"
            ]
            selected.append(sec)
        else:
            selected.append(
                {
                    "section_code": code,
                    "act": "Officer Custom Entry",
                    "title": "Manually Added Statutory Section",
                    "description": custom_note.strip() or "Added during Human-in-the-Loop review.",
                    "ipc_equivalent": "N/A",
                    "max_penalty": "As per statutory provisions",
                    "classification": "Review Required",
                    "match_reasons": ["Added manually by HITL Officer"],
                    "priority": 99,
                }
            )
    return selected
