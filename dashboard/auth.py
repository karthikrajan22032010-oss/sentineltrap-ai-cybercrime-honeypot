"""Dual-role multilingual login & RBAC helper for SentinelTrap AI Dashboard.

Features:
- Full-bleed dark-navy cyber-defense hero visual (dashboard/assets/hero_cyber.jpg)
- Interactive 3D perspective stage with orbital rings, radar scanline & mouse tilt
- Frosted glassmorphism dual login card (Chief: Full Access | Police: Case Details Only)
- 5-language instant UI translation (English, Tamil, Tanglish, Hindi, Hinglish)

All default credentials below are synthetic local hackathon demo logins.
Override them in your .env file for custom demos.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import re
import secrets
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any

import streamlit as st
import streamlit.components.v1 as components

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
HERO_IMAGE_PATH = ASSETS_DIR / "hero_cyber.jpg"
USERS_FILE_PATH = Path(__file__).resolve().parent.parent / "data" / "users.json"
USERNAME_RE = re.compile(r"^[a-zA-Z0-9_.-]{3,32}$")

DEVELOPERS_LINE = "MAYANDI KARTHIK RAJAN S, KRISHNARAJA S"
HOD_LINE = "R RAJA MANI (HOD of ECE)"

# Brand-new vector Cyber Security Shield + Digital Padlock Logo (100% offline, ultra-sharp)
def cyber_crest_svg(size: int = 56) -> str:
    return (
        f"<svg width='{size}' height='{size}' viewBox='0 0 128 128' fill='none' "
        f"xmlns='http://www.w3.org/2000/svg' style='flex-shrink:0;filter:drop-shadow(0 0 12px rgba(56,189,248,0.55));'>"
        "<defs>"
        "<linearGradient id='csGold' x1='16' y1='10' x2='112' y2='118' gradientUnits='userSpaceOnUse'>"
        "<stop offset='0%' stop-color='#fef08a'/><stop offset='50%' stop-color='#f59e0b'/><stop offset='100%' stop-color='#92400e'/>"
        "</linearGradient>"
        "<linearGradient id='csCyan' x1='24' y1='20' x2='104' y2='108' gradientUnits='userSpaceOnUse'>"
        "<stop offset='0%' stop-color='#7dd3fc'/><stop offset='55%' stop-color='#0ea5e9'/><stop offset='100%' stop-color='#0369a1'/>"
        "</linearGradient>"
        "<linearGradient id='csCore' x1='64' y1='12' x2='64' y2='116' gradientUnits='userSpaceOnUse'>"
        "<stop offset='0%' stop-color='#132f57'/><stop offset='100%' stop-color='#040b18'/>"
        "</linearGradient>"
        "</defs>"
        # Outer interlocking cyber wings
        "<path d='M12 42L28 32L28 62L18 70L12 42Z' fill='rgba(56,189,248,0.2)' stroke='#38bdf8' stroke-width='2'/>"
        "<path d='M116 42L100 32L100 62L110 70L116 42Z' fill='rgba(56,189,248,0.2)' stroke='#38bdf8' stroke-width='2'/>"
        # Main bevel gold shield
        "<path d='M64 8L108 26V61C108 89 87 109 64 120C41 109 20 89 20 61V26L64 8Z' fill='url(#csCore)' stroke='url(#csGold)' stroke-width='5'/>"
        # Inner electric cyan hexagon frame
        "<polygon points='64,20 96,38 96,74 64,92 32,74 32,38' fill='rgba(14,165,233,0.10)' stroke='url(#csCyan)' stroke-width='2.6'/>"
        # Digital padlock shackle
        "<path d='M50 56V46C50 38.268 56.268 32 64 32C71.732 32 78 38.268 78 46V56' fill='none' stroke='url(#csGold)' stroke-width='5.2' stroke-linecap='round'/>"
        # Digital padlock body
        "<rect x='43' y='54' width='42' height='30' rx='6' fill='url(#csCyan)' stroke='#fde68a' stroke-width='2.2'/>"
        # Glowing keyhole / AI neural core
        "<circle cx='64' cy='66' r='5' fill='#040b18' stroke='#fde68a' stroke-width='2'/>"
        "<path d='M62 70L61 78H67L66 70Z' fill='#040b18'/>"
        # Circuit accent traces & nodes
        "<line x1='64' y1='92' x2='64' y2='108' stroke='#fbbf24' stroke-width='2.4'/>"
        "<circle cx='64' cy='109' r='3' fill='#fde68a'/>"
        "<line x1='32' y1='56' x2='24' y2='56' stroke='#7dd3fc' stroke-width='2'/>"
        "<line x1='96' y1='56' x2='104' y2='56' stroke='#7dd3fc' stroke-width='2'/>"
        "<circle cx='64' cy='19' r='2.8' fill='#7dd3fc'/>"
        "</svg>"
    )


TN_CYBER_TOP_RIBBON_HTML = (
    "<div style='display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;"
    "gap:8px;padding:8px 16px;margin-bottom:14px;border-radius:10px;"
    "background:#ffffff;"
    "border:1px solid #cbd5e1;border-bottom:3px solid #1e40af;"
    "box-shadow:0 2px 10px rgba(15,23,42,0.06);"
    "font-size:0.75rem;letter-spacing:0.45px;color:#334155;'>"
    "<div><span style='color:#059669;font-weight:700;'>●</span> "
    "<strong style='color:#0f172a;'>LOCAL SOVEREIGN PROTOTYPE</strong>"
    " &nbsp;&bull;&nbsp; <span style='color:#475569;'>SYNTHETIC DEMO DATASET ONLY</span></div>"
    "<div><strong style='color:#1e3a8a;'>TN POLICE — CYBER CRIME WING</strong>"
    " &nbsp;&bull;&nbsp; <span style='color:#b45309;font-weight:700;'>HACKATHON 2027</span></div>"
    "<div><span style='color:#475569;'>CYBER HELPLINE:</span> "
    "<strong style='color:#b45309;'>1930</strong> &nbsp;|&nbsp; "
    "<span style='color:#475569;'>PORTAL REF:</span> "
    "<strong style='color:#0369a1;'>cybercrime.gov.in</strong></div>"
    "</div>"
)

CREDITS_HTML = (
    "<div style='margin-top:22px;padding:16px 24px;width:100%;box-sizing:border-box;"
    "border:1px solid #cbd5e1;border-top:3px solid #1e40af;"
    "background:#ffffff;border-radius:14px;"
    "display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;"
    "text-align:center;font-size:0.86rem;color:#334155;line-height:1.65;"
    "box-shadow:0 6px 20px rgba(15,23,42,0.08);'>"
    "<div style='display:flex;align-items:center;justify-content:center;gap:12px;flex-wrap:wrap;'>"
    f"{cyber_crest_svg(32)}"
    "<div><span style='color:#b45309;font-weight:800;letter-spacing:0.6px;'>DEVELOPED BY:</span> "
    "<strong style='color:#0f172a;'>MAYANDI KARTHIK RAJAN S</strong> &nbsp;&bull;&nbsp; "
    "<strong style='color:#0f172a;'>KRISHNARAJA S</strong></div>"
    "</div>"
    "<div><span style='color:#1e40af;font-weight:800;letter-spacing:0.6px;'>HOD OF ECE:</span> "
    "<strong style='color:#0f172a;'>R RAJA MANI</strong></div>"
    "</div>"
)

LANGUAGE_OPTIONS: dict[str, str] = {
    "English": "English",
    "Tamil": "தமிழ் (Tamil)",
    "Tanglish": "Tanglish (Tamil in Latin)",
    "Hindi": "हिन्दी (Hindi)",
    "Hinglish": "Hinglish (Hindi in Latin)",
}

LOGIN_I18N: dict[str, dict[str, str]] = {
    "English": {
        "title": "SentinelTrap AI",
        "subtitle": "Tamil Nadu Police Cyber Crime Wing · Sovereign AI Honeypot Command",
        "lang_label": "Select Language / மொழி / भाषा",
        "role_label": "Select Login Role",
        "chief_role": "👑 Chief Officer",
        "chief_tag": "FULL COMMAND ACCESS",
        "chief_desc": "All 6 tabs: Triage, Live Simulator, Syndicate Graph, Case Files, API Explorer & Social Bots.",
        "police_role": "👮 Police Officer",
        "police_tag": "CASE DETAILS ONLY",
        "police_desc": "Case Details, inline Read File, SHA-256 hashes, IoCs & standalone PDF dossier download.",
        "username": "Username",
        "password": "Password",
        "username_ph": "Enter username (chief or police)",
        "password_ph": "Enter password",
        "login_btn": "Sign In to Command Portal",
        "error_invalid": "Invalid username or password for the selected role.",
        "error_empty": "Please enter both username and password.",
        "demo_hint_title": "🔑 Local Hackathon Demo Credentials",
        "demo_note": "Synthetic local demo accounts only. Configure custom values in .env.",
        "logout_btn": "Logout / Switch Role",
        "signed_in_as": "Signed in as",
        "chief_badge": "CHIEF — FULL ACCESS",
        "police_badge": "POLICE — CASE DETAILS ONLY",
        "police_banner": "Police Officer View — Showing Case Details Only (restricted from Triage, Simulator, Graph, API & Bots).",
        "hud_status": "SOVEREIGN SHIELD ACTIVE",
        "hud_caption": "Agentic Interactive Honeypot · Tamil Nadu Cyber Crime Wing",
    },
    "Tamil": {
        "title": "SentinelTrap AI",
        "subtitle": "தமிழ்நாடு காவல்துறை சைபர் கிரைம் பிரிவு · 100% உள்ளூர் AI பாதுகாப்பு",
        "lang_label": "மொழியைத் தேர்ந்தெடுக்கவும்",
        "role_label": "பதவி நிலையைத் தேர்ந்தெடுக்கவும்",
        "chief_role": "👑 தலைமை அதிகாரி",
        "chief_tag": "அனைத்து அணுகல்",
        "chief_desc": "அனைத்து 6 தாவல்களும்: Triage, Simulator, Graph, வழக்கு விவரம், API மற்றும் Bots.",
        "police_role": "👮 காவல்துறை அதிகாரி",
        "police_tag": "வழக்கு விவரம் மட்டும்",
        "police_desc": "வழக்கு விவரம், Read File, SHA-256 ஹேஷ்கள் மற்றும் PDF பதிவிறக்கம் மட்டும்.",
        "username": "பயனர் பெயர்",
        "password": "கடவுச்சொல்",
        "username_ph": "பயனர் பெயரை உள்ளிடவும் (chief / police)",
        "password_ph": "கடவுச்சொல்லை உள்ளிடவும்",
        "login_btn": "பாதுகாப்பாக உள்நுழைக",
        "error_invalid": "தேர்ந்தெடுக்கப்பட்ட பதவிக்கான பயனர் பெயர் அல்லது கடவுச்சொல் தவறானது.",
        "error_empty": "பயனர் பெயர் மற்றும் கடவுச்சொல் இரண்டையும் உள்ளிடவும்.",
        "demo_hint_title": "🔑 உள்ளூர் டெமோ உள்நுழைவு விவரங்கள்",
        "demo_note": "இது ஹேக்கத்தான் டெமோ கணக்கு மட்டுமே. .env கோப்பில் மாற்றலாம்.",
        "logout_btn": "வெளியேறு / பதவி மாற்று",
        "signed_in_as": "உள்நுழைந்தவர்",
        "chief_badge": "தலைமை — முழு அணுகல்",
        "police_badge": "காவலர் — வழக்கு விவரம் மட்டும்",
        "police_banner": "காவல்துறை அதிகாரி பார்வை — வழக்கு விவரங்கள் மட்டும் காண்பிக்கப்படும்.",
        "hud_status": "பாதுகாப்பு கவசம் செயல்பாட்டில்",
        "hud_caption": "தமிழ்நாடு காவல்துறை சைபர் கிரைம் பிரிவு · AI Honeypot",
    },
    "Tanglish": {
        "title": "SentinelTrap AI",
        "subtitle": "TN Police Cyber Crime Wing · 100% Local AI Defense Command",
        "lang_label": "Language Select Pannunga",
        "role_label": "Login Role Choose Pannunga",
        "chief_role": "👑 Chief Officer",
        "chief_tag": "ELLAM PAARKALAM",
        "chief_desc": "All 6 tabs: Triage, Live Simulator, Syndicate Graph, Case Files, API & Social Bots.",
        "police_role": "👮 Police Officer",
        "police_tag": "CASE DETAILS MATTUM",
        "police_desc": "Case details, Read File, SHA-256 hashes, IoCs & PDF download mattum.",
        "username": "Username",
        "password": "Password",
        "username_ph": "Username podunga (chief illa police)",
        "password_ph": "Password podunga",
        "login_btn": "Portal La Login Pannunga",
        "error_invalid": "Select panna role ku username illa password thappu!",
        "error_empty": "Username matrum password rendume enter pannunga.",
        "demo_hint_title": "🔑 Demo Login Details (Local Mode)",
        "demo_note": "Idhu synthetic hackathon demo account mattum. .env la change pannikalam.",
        "logout_btn": "Logout / Role Maathu",
        "signed_in_as": "Login pannavar",
        "chief_badge": "CHIEF — FULL ACCESS",
        "police_badge": "POLICE — CASE DETAILS MATTUM",
        "police_banner": "Police Officer View — Case Details mattum kaattapadugiradhu.",
        "hud_status": "SOVEREIGN SHIELD ACTIVE",
        "hud_caption": "TN Police Cyber Crime Wing · 100% Offline AI Honeypot",
    },
    "Hindi": {
        "title": "SentinelTrap AI",
        "subtitle": "तमिलनाडु पुलिस साइबर क्राइम विंग · 100% लोकल AI सुरक्षा प्रणाली",
        "lang_label": "भाषा चुनें",
        "role_label": "लॉगिन भूमिका चुनें",
        "chief_role": "👑 मुख्य अधिकारी",
        "chief_tag": "पूर्ण पहुँच",
        "chief_desc": "सभी 6 टैब: Triage, Simulator, Graph, केस विवरण, API और Social Bots।",
        "police_role": "👮 पुलिस अधिकारी",
        "police_tag": "केवल केस विवरण",
        "police_desc": "केवल केस विवरण, Read File, SHA-256 हैश और PDF डाउनलोड।",
        "username": "उपयोगकर्ता नाम (Username)",
        "password": "पासवर्ड (Password)",
        "username_ph": "username दर्ज करें (chief / police)",
        "password_ph": "पासवर्ड दर्ज करें",
        "login_btn": "पोर्टल में लॉग इन करें",
        "error_invalid": "चुनी गई भूमिका के लिए उपयोगकर्ता नाम या पासवर्ड गलत है।",
        "error_empty": "कृपया उपयोगकर्ता नाम और पासवर्ड दोनों दर्ज करें।",
        "demo_hint_title": "🔑 लोकल हैकथॉन डेमो लॉगिन विवरण",
        "demo_note": "ये केवल सिंथेटिक डेमो खाते हैं। आप .env में इन्हें बदल सकते हैं।",
        "logout_btn": "लॉगआउट / भूमिका बदलें",
        "signed_in_as": "लॉग इन अधिकारी",
        "chief_badge": "मुख्य अधिकारी — पूर्ण पहुँच",
        "police_badge": "पुलिस — केवल केस विवरण",
        "police_banner": "पुलिस अधिकारी दृश्य — केवल केस विवरण दिखाया जा रहा है।",
        "hud_status": "सुरक्षा कवच सक्रिय",
        "hud_caption": "तमिलनाडु पुलिस साइबर क्राइम विंग · AI Honeypot",
    },
    "Hinglish": {
        "title": "SentinelTrap AI",
        "subtitle": "TN Police Cyber Crime Wing · 100% Local AI Defense Command",
        "lang_label": "Language Select Karein",
        "role_label": "Apna Login Role Chunein",
        "chief_role": "👑 Chief Officer",
        "chief_tag": "FULL ACCESS",
        "chief_desc": "All 6 tabs: Triage, Simulator, Graph, Case Details, API & Social Bots.",
        "police_role": "👮 Police Officer",
        "police_tag": "SIRF CASE DETAILS",
        "police_desc": "Sirf Case Details, Read File, SHA-256 hashes aur PDF download.",
        "username": "Username",
        "password": "Password",
        "username_ph": "Username daalein (chief ya police)",
        "password_ph": "Password daalein",
        "login_btn": "Portal Mein Login Karein",
        "error_invalid": "Chune gaye role ke liye username ya password galat hai!",
        "error_empty": "Please username aur password dono enter karein.",
        "demo_hint_title": "🔑 Local Hackathon Demo Credentials",
        "demo_note": "Yeh sirf demo accounts hain. .env file mein update kar sakte hain.",
        "logout_btn": "Logout / Role Badlein",
        "signed_in_as": "Logged in as",
        "chief_badge": "CHIEF — FULL ACCESS",
        "police_badge": "POLICE — SIRF CASE DETAILS",
        "police_banner": "Police Officer View — Sirf Case Details dikhaya ja raha hai.",
        "hud_status": "SOVEREIGN SHIELD ACTIVE",
        "hud_caption": "TN Police Cyber Crime Wing · Local AI Honeypot",
    },
}


@lru_cache(maxsize=1)
def get_hero_image_base64() -> str:
    """Return base64-encoded hero image so the app stays 100% offline/sovereign."""
    if HERO_IMAGE_PATH.exists():
        return base64.b64encode(HERO_IMAGE_PATH.read_bytes()).decode("ascii")
    return ""


def get_configured_credentials() -> dict[str, dict[str, str]]:
    """Load local demo credentials from environment with hackathon defaults."""
    return {
        "chief": {
            "username": os.getenv("CHIEF_USERNAME", "chief").strip(),
            "password": os.getenv("CHIEF_PASSWORD", "chief@2026"),
            "display_name": os.getenv("CHIEF_DISPLAY_NAME", "Chief Officer S. Rajeshwar"),
        },
        "police": {
            "username": os.getenv("POLICE_USERNAME", "police").strip(),
            "password": os.getenv("POLICE_PASSWORD", "police@2026"),
            "display_name": os.getenv("POLICE_DISPLAY_NAME", "Inspector K. Aravind"),
        },
    }


def get_t(lang: str) -> dict[str, str]:
    """Return UI translation dict for the selected login/dashboard language."""
    return LOGIN_I18N.get(lang, LOGIN_I18N["English"])


def _hash_password(password: str, salt_hex: str | None = None) -> tuple[str, str]:
    """Hash a password with PBKDF2-HMAC-SHA256 and a random 16-byte salt."""
    salt = bytes.fromhex(salt_hex) if salt_hex else secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 120_000)
    return salt.hex(), digest.hex()


def load_registered_users() -> list[dict[str, Any]]:
    """Load locally registered officer accounts from data/users.json."""
    if not USERS_FILE_PATH.exists():
        return []
    try:
        data = json.loads(USERS_FILE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_registered_users(users: list[dict[str, Any]]) -> None:
    USERS_FILE_PATH.parent.mkdir(parents=True, exist_ok=True)
    USERS_FILE_PATH.write_text(
        json.dumps(users, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def register_user(
    role: str,
    full_name: str,
    username: str,
    password: str,
    confirm_password: str,
    badge_id: str = "",
    chief_auth_code: str = "",
) -> tuple[bool, str]:
    """Register a new local Chief or Police officer account in data/users.json."""
    role_key = role.lower().strip()
    uname = username.strip().lower()
    fname = full_name.strip()

    if role_key not in ("chief", "police"):
        return False, "Invalid role selected."
    if not fname or not uname or not password:
        return False, "Please fill in Full Name, Username, and Password."
    if not USERNAME_RE.match(uname):
        return False, "Username must be 3–32 characters (letters, numbers, _, ., - only)."
    if len(password) < 6:
        return False, "Password must be at least 6 characters long."
    if password != confirm_password:
        return False, "Passwords do not match."

    if role_key == "chief":
        expected_code = os.getenv("CHIEF_REGISTRATION_CODE", "TNCCW2026").strip()
        if not secrets.compare_digest(chief_auth_code.strip(), expected_code):
            return False, "Invalid Chief Authorization Code."

    # Prevent colliding with default env accounts or existing registered accounts
    default_creds = get_configured_credentials()
    reserved = {c["username"].lower() for c in default_creds.values()}
    users = load_registered_users()
    existing_usernames = reserved | {str(u.get("username", "")).lower() for u in users}
    if uname in existing_usernames:
        return False, f"Username '{uname}' is already registered. Please choose another."

    salt_hex, hash_hex = _hash_password(password)
    users.append(
        {
            "username": uname,
            "display_name": fname,
            "role": role_key,
            "badge_id": badge_id.strip() or f"TN-CCW-{len(users) + 101}",
            "salt": salt_hex,
            "password_hash": hash_hex,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
    )
    _save_registered_users(users)
    return True, f"Account '{uname}' registered successfully as {role_key.upper()}! You can now Sign In."


def verify_credentials(role: str, username: str, password: str) -> dict[str, Any] | None:
    """Verify username & password strictly against the chosen role (env defaults + data/users.json)."""
    uname_in = username.strip()
    creds = get_configured_credentials().get(role)
    if creds:
        u_ok = secrets.compare_digest(uname_in, creds["username"])
        p_ok = secrets.compare_digest(password, creds["password"])
        if u_ok and p_ok:
            return {
                "role": role,
                "username": creds["username"],
                "display_name": creds["display_name"],
            }

    # Check locally registered users saved in data/users.json
    for u in load_registered_users():
        if u.get("role") != role:
            continue
        if secrets.compare_digest(uname_in.lower(), str(u.get("username", "")).lower()):
            _, calc_hash = _hash_password(password, u.get("salt", ""))
            if secrets.compare_digest(calc_hash, str(u.get("password_hash", ""))):
                return {
                    "role": role,
                    "username": u["username"],
                    "display_name": u.get("display_name", u["username"]),
                    "badge_id": u.get("badge_id", ""),
                }
    return None


def _build_3d_hero_stage_html(img_b64: str, status_text: str, caption_text: str) -> str:
    """Build pure offline HTML5 + CSS3 3D animated holographic cyber-shield showcase."""
    bg_src = f"data:image/jpeg;base64,{img_b64}" if img_b64 else ""
    safe_status = html.escape(status_text)
    safe_caption = html.escape(caption_text)
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    background: transparent;
    font-family: 'Segoe UI', system-ui, sans-serif;
    overflow: hidden;
    height: 100%;
  }}
  .viewport {{
    width: 100%;
    height: 560px;
    display: flex;
    align-items: center;
    justify-content: center;
    perspective: 1200px;
  }}
  .stage {{
    position: relative;
    width: 100%;
    height: 540px;
    border-radius: 20px;
    transform-style: preserve-3d;
    transition: transform 0.14s ease-out;
    animation: floatStage 7s ease-in-out infinite;
    box-shadow:
      0 22px 55px rgba(15, 23, 42, 0.16),
      0 0 0 1px rgba(30, 64, 175, 0.22);
    overflow: visible;
  }}
  @keyframes floatStage {{
    0%, 100% {{ transform: rotateX(2deg) rotateY(-4deg) translateY(0px); }}
    50% {{ transform: rotateX(-2deg) rotateY(4deg) translateY(-8px); }}
  }}
  .card-face {{
    position: absolute;
    inset: 0;
    border-radius: 20px;
    overflow: hidden;
    background: linear-gradient(155deg, #ffffff 0%, #eff6ff 55%, #f8fafc 100%);
    border: 1px solid #cbd5e1;
  }}
  .hero-img {{
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: center center;
    opacity: 0.14;
    transform: scale(1.06);
    filter: contrast(1.05) saturate(0.95);
    animation: slowZoom 16s ease-in-out infinite alternate;
  }}
  @keyframes slowZoom {{
    0% {{ transform: scale(1.04) translateX(0px); }}
    100% {{ transform: scale(1.12) translateX(-10px); }}
  }}
  .vignette {{
    position: absolute;
    inset: 0;
    background:
      linear-gradient(180deg, rgba(255,255,255,0.60) 0%, rgba(239,246,255,0.35) 50%, rgba(255,255,255,0.94) 100%);
  }}
  .grid-floor {{
    position: absolute;
    inset: 0;
    background-image:
      linear-gradient(rgba(30, 64, 175, 0.08) 1px, transparent 1px),
      linear-gradient(90deg, rgba(30, 64, 175, 0.08) 1px, transparent 1px);
    background-size: 36px 36px;
    pointer-events: none;
  }}
  .scanline {{
    position: absolute;
    left: 0; right: 0;
    height: 3px;
    background: linear-gradient(90deg, transparent 0%, #1e40af 30%, #d97706 50%, #0284c7 70%, transparent 100%);
    box-shadow: 0 0 12px 2px rgba(30, 64, 175, 0.35);
    animation: scanMove 4.2s linear infinite;
  }}
  @keyframes scanMove {{
    0% {{ top: -4%; opacity: 0; }}
    10% {{ opacity: 0.95; }}
    90% {{ opacity: 0.95; }}
    100% {{ top: 104%; opacity: 0; }}
  }}

  /* Perfectly Centered 3D Rotating Orbital Rings + New Cyber Security Logo */
  .orbit-wrap {{
    position: absolute;
    left: 50%;
    top: 43%;
    width: 270px;
    height: 270px;
    margin-left: -135px;
    margin-top: -135px;
    display: flex;
    align-items: center;
    justify-content: center;
    transform-style: preserve-3d;
    transform: translateZ(45px);
    pointer-events: none;
  }}
  .center-logo {{
    position: relative;
    z-index: 5;
    transform: translateZ(26px);
    animation: logoPulse 3.6s ease-in-out infinite;
    display: flex;
    align-items: center;
    justify-content: center;
    border-radius: 50%;
    padding: 18px;
    background: radial-gradient(circle, rgba(14,165,233,0.22) 0%, rgba(4,11,24,0.0) 70%);
  }}
  @keyframes logoPulse {{
    0%, 100% {{ transform: translateZ(26px) scale(1); filter: drop-shadow(0 0 18px rgba(56,189,248,0.65)); }}
    50% {{ transform: translateZ(34px) scale(1.06); filter: drop-shadow(0 0 28px rgba(245,158,11,0.75)); }}
  }}
  .ring {{
    position: absolute;
    inset: 0;
    border-radius: 50%;
    border: 2px solid transparent;
  }}
  .ring-gold {{
    border-top-color: rgba(251, 191, 36, 0.9);
    border-bottom-color: rgba(251, 191, 36, 0.35);
    box-shadow: 0 0 16px rgba(245, 158, 11, 0.45);
    animation: spinGold 8s linear infinite;
  }}
  .ring-cyan {{
    inset: 22px;
    border-left-color: rgba(56, 189, 248, 0.95);
    border-right-color: rgba(56, 189, 248, 0.35);
    box-shadow: 0 0 16px rgba(56, 189, 248, 0.45);
    animation: spinCyan 6s linear infinite reverse;
  }}
  .ring-outer {{
    inset: -26px;
    border: 1px dashed rgba(56, 189, 248, 0.45);
    animation: spinFlat 20s linear infinite;
  }}
  @keyframes spinGold {{
    0% {{ transform: rotateX(68deg) rotateZ(0deg); }}
    100% {{ transform: rotateX(68deg) rotateZ(360deg); }}
  }}
  @keyframes spinCyan {{
    0% {{ transform: rotateY(65deg) rotateX(18deg) rotateZ(0deg); }}
    100% {{ transform: rotateY(65deg) rotateX(18deg) rotateZ(360deg); }}
  }}
  @keyframes spinFlat {{
    0% {{ transform: rotateZ(0deg); }}
    100% {{ transform: rotateZ(360deg); }}
  }}

  /* Floating HUD Chips with Z-Depth */
  .hud-top {{
    position: absolute;
    top: 18px; left: 18px; right: 18px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    transform: translateZ(38px);
  }}
  .pulse-pill {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 7px 14px;
    border-radius: 999px;
    background: #ecfdf5;
    border: 1px solid #10b981;
    color: #065f46;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.8px;
    box-shadow: 0 4px 12px rgba(15, 23, 42, 0.08);
  }}
  .dot {{
    width: 8px; height: 8px; border-radius: 50%;
    background: #059669;
    box-shadow: 0 0 8px #10b981;
    animation: blinkDot 1.6s ease-in-out infinite;
  }}
  @keyframes blinkDot {{
    0%, 100% {{ opacity: 1; transform: scale(1); }}
    50% {{ opacity: 0.4; transform: scale(0.75); }}
  }}
  .version-pill {{
    padding: 6px 12px;
    border-radius: 999px;
    background: #fef3c7;
    border: 1px solid #d97706;
    color: #92400e;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.5px;
  }}
  .hud-bottom {{
    position: absolute;
    left: 20px; right: 20px; bottom: 20px;
    transform: translateZ(46px);
  }}
  .hud-headline {{
    color: #0f172a;
    font-size: 20px;
    font-weight: 800;
    letter-spacing: 0.3px;
    margin-bottom: 4px;
  }}
  .hud-caption {{
    color: #1e40af;
    font-size: 12.5px;
    font-weight: 600;
    margin-bottom: 12px;
  }}
  .stat-row {{
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 8px;
  }}
  .stat-chip {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-top: 3px solid #1e40af;
    border-radius: 10px;
    padding: 9px 10px;
    text-align: center;
    box-shadow: 0 6px 16px rgba(15, 23, 42, 0.08);
  }}
  .stat-val {{
    color: #1e3a8a;
    font-size: 15px;
    font-weight: 800;
    letter-spacing: 0.2px;
  }}
  .stat-lbl {{
    color: #475569;
    font-size: 10px;
    text-transform: uppercase;
    letter-spacing: 0.5px;
    margin-top: 2px;
  }}
  .corner {{
    position: absolute;
    width: 24px; height: 24px;
    border: 2.5px solid #1e40af;
    opacity: 0.85;
    transform: translateZ(32px);
    pointer-events: none;
  }}
  .c-tl {{ top: -2px; left: -2px; border-right: 0; border-bottom: 0; border-top-left-radius: 20px; }}
  .c-tr {{ top: -2px; right: -2px; border-left: 0; border-bottom: 0; border-top-right-radius: 20px; border-color: #d97706; }}
  .c-bl {{ bottom: -2px; left: -2px; border-right: 0; border-top: 0; border-bottom-left-radius: 20px; border-color: #d97706; }}
  .c-br {{ bottom: -2px; right: -2px; border-left: 0; border-top: 0; border-bottom-right-radius: 20px; }}
</style>
</head>
<body>
  <div class="viewport" id="vp">
    <div class="stage" id="stage">
      <div class="card-face">
        {"<img class='hero-img' src='" + bg_src + "' alt='SentinelTrap AI Cyber Defense'/>" if bg_src else ""}
        <div class="grid-floor"></div>
        <div class="vignette"></div>
        <div class="scanline"></div>
      </div>

      <div class="orbit-wrap">
        <div class="ring ring-outer"></div>
        <div class="ring ring-gold"></div>
        <div class="ring ring-cyan"></div>
        <div class="center-logo">{cyber_crest_svg(136)}</div>
      </div>

      <div class="corner c-tl"></div>
      <div class="corner c-tr"></div>
      <div class="corner c-bl"></div>
      <div class="corner c-br"></div>

      <div class="hud-top">
        <div class="pulse-pill"><span class="dot"></span>{safe_status}</div>
        <div class="version-pill">TN POLICE HACKATHON 2027</div>
      </div>

      <div class="hud-bottom">
        <div class="hud-headline">Agentic AI Cyber Defense Command</div>
        <div class="hud-caption">{safe_caption}</div>
        <div class="stat-row">
          <div class="stat-chip"><div class="stat-val">100%</div><div class="stat-lbl">Local AI</div></div>
          <div class="stat-chip"><div class="stat-val">5</div><div class="stat-lbl">Languages</div></div>
          <div class="stat-chip"><div class="stat-val">7</div><div class="stat-lbl">Bot Channels</div></div>
          <div class="stat-chip"><div class="stat-val">Sec. 63</div><div class="stat-lbl">BSA 2023</div></div>
        </div>
      </div>
    </div>
  </div>
  <script>
    const vp = document.getElementById('vp');
    const stage = document.getElementById('stage');
    vp.addEventListener('mousemove', (e) => {{
      const rect = vp.getBoundingClientRect();
      const x = (e.clientX - rect.left) / rect.width - 0.5;
      const y = (e.clientY - rect.top) / rect.height - 0.5;
      stage.style.animation = 'none';
      stage.style.transform = `rotateX(${{-y * 12}}deg) rotateY(${{x * 14}}deg)`;
    }});
    vp.addEventListener('mouseleave', () => {{
      stage.style.animation = 'floatStage 7s ease-in-out infinite';
    }});
  </script>
</body>
</html>"""


def get_watermark_css() -> str:
    """Return CSS placing our Cyber Security Shield logo clearly as a centered background watermark."""
    inner_svg = cyber_crest_svg(520).replace(
        "xmlns='http://www.w3.org/2000/svg' ",
        "xmlns='http://www.w3.org/2000/svg' opacity='0.14' ",
    )
    b64 = base64.b64encode(inner_svg.encode("utf-8")).decode("ascii")
    return (
        f"[data-testid='stAppViewContainer'] {{"
        f"background-image: url('data:image/svg+xml;base64,{b64}'),"
        f" radial-gradient(circle at 88% 12%, rgba(219,234,254,0.65) 0%, transparent 45%),"
        f" radial-gradient(circle at 8% 85%, rgba(254,243,199,0.50) 0%, transparent 42%),"
        f" linear-gradient(160deg, #ffffff 0%, #f8fafc 58%, #f1f5f9 100%) !important;"
        f"background-position: center center, 0 0, 0 0, 0 0 !important;"
        f"background-size: 500px 500px, auto, auto, auto !important;"
        f"background-repeat: no-repeat, no-repeat, no-repeat, no-repeat !important;"
        f"background-attachment: fixed, fixed, fixed, fixed !important; }}"
        f".stApp {{ background: transparent !important; }}"
    )


def _inject_portal_base_css() -> None:
    """Shared crisp white light-theme CSS with centered watermark & hidden Deploy button."""
    st.markdown(
        f"""
        <style>
            {get_watermark_css()}
            .stApp {{
                color: #0f172a !important;
            }}
            .stAppDeployButton, [data-testid="stAppDeployButton"], .stDeployButton,
            header [data-testid="stToolbarActions"] {{
                display: none !important;
                visibility: hidden !important;
            }}
            header[data-testid="stHeader"] {{
                background: #ffffff !important;
                border-bottom: 1px solid #e2e8f0 !important;
            }}
            section[data-testid="stSidebar"] {{ display: none; }}
            .block-container {{
                max-width: 1280px !important;
                padding-top: 1.5rem !important;
                padding-bottom: 1.8rem !important;
            }}
            .login-glass-header {{
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-top: 4px solid #1e40af;
                border-radius: 16px;
                padding: 18px 22px 16px 22px;
                margin-bottom: 12px;
                box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08);
                transition: transform 0.25s ease, box-shadow 0.25s ease;
            }}
            .login-glass-header:hover {{
                transform: translateY(-2px);
                box-shadow: 0 14px 34px rgba(15, 23, 42, 0.12);
            }}
            .login-brand {{
                display: inline-block;
                color: #0f172a;
                font-size: 2rem;
                font-weight: 800;
                letter-spacing: 0.3px;
                line-height: 1.15;
            }}
            .login-sub {{
                color: #1e40af;
                font-size: 0.88rem;
                font-weight: 500;
                margin-top: 4px;
            }}
            .feat-card {{
                background: rgba(255, 255, 255, 0.94);
                border: 1px solid #cbd5e1;
                border-top: 4px solid #1e40af;
                border-radius: 14px;
                padding: 16px 18px;
                min-height: 152px;
                margin-bottom: 14px;
                box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
                transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
            }}
            .feat-card:hover {{
                transform: translateY(-4px);
                border-color: #2563eb;
                box-shadow: 0 14px 28px rgba(15, 23, 42, 0.12);
            }}
            .feat-title {{
                color: #0f172a;
                font-size: 1rem;
                font-weight: 800;
                margin: 6px 0 4px;
            }}
            .feat-desc {{
                color: #475569;
                font-size: 0.83rem;
                line-height: 1.48;
            }}
            .role-3d-card {{
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 12px;
                padding: 12px 14px;
                font-size: 0.78rem;
                color: #334155;
                min-height: 92px;
                margin-bottom: 10px;
                box-shadow: 0 4px 14px rgba(15, 23, 42, 0.06);
                transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
            }}
            .role-3d-card:hover {{
                transform: translateY(-4px);
                box-shadow: 0 12px 24px rgba(15, 23, 42, 0.12);
            }}
            .role-3d-chief {{ border-left: 4px solid #d97706; }}
            .role-3d-police {{ border-left: 4px solid #1e40af; }}
            .role-pill {{
                display: inline-block;
                font-size: 0.64rem;
                font-weight: 700;
                letter-spacing: 0.5px;
                padding: 2px 7px;
                border-radius: 999px;
                margin: 3px 0 5px;
            }}
            .pill-chief {{ background: #fef3c7; color: #92400e; border: 1px solid #d97706; }}
            .pill-police {{ background: #dbeafe; color: #1e3a8a; border: 1px solid #2563eb; }}
            .legal-chip {{
                display: inline-block;
                background: #eff6ff;
                border: 1px solid #bfdbfe;
                color: #1e3a8a;
                font-weight: 700;
                font-size: 0.78rem;
                padding: 5px 12px;
                border-radius: 999px;
                margin: 3px 4px;
            }}
            .cta-band {{
                background: linear-gradient(95deg, #ffffff 0%, #eff6ff 55%, #fefce8 100%);
                border: 1px solid #cbd5e1;
                border-left: 6px solid #1e40af;
                border-radius: 14px;
                padding: 18px 22px;
                margin: 14px 0 6px;
                box-shadow: 0 8px 22px rgba(15, 23, 42, 0.06);
            }}
            div[data-testid="stForm"] {{
                background: #ffffff;
                border: 1px solid #cbd5e1;
                border-radius: 16px;
                padding: 18px 20px 14px 20px;
                box-shadow: 0 10px 28px rgba(15, 23, 42, 0.08);
            }}
            div[data-testid="stForm"] button[kind="primaryFormSubmit"] {{
                background: linear-gradient(90deg, #1e3a8a 0%, #1d4ed8 60%, #0284c7 100%) !important;
                border: none !important;
                color: #ffffff !important;
                font-weight: 700 !important;
                letter-spacing: 0.4px !important;
                border-radius: 10px !important;
                box-shadow: 0 6px 18px rgba(29, 78, 216, 0.28) !important;
                transition: transform 0.2s ease, box-shadow 0.2s ease !important;
            }}
            div[data-testid="stForm"] button[kind="primaryFormSubmit"]:hover {{
                transform: translateY(-2px) !important;
                box-shadow: 0 10px 24px rgba(29, 78, 216, 0.38) !important;
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_landing_page() -> None:
    """First-visit public Home page displaying all SentinelTrap AI features & details."""
    hero_b64 = get_hero_image_base64()
    _inject_portal_base_css()
    st.markdown(TN_CYBER_TOP_RIBBON_HTML, unsafe_allow_html=True)

    # Top bar: compact brand + language selector
    top_l, top_r = st.columns([2.4, 1.0])
    with top_r:
        lang_keys = list(LANGUAGE_OPTIONS.keys())
        cur_lang = st.session_state["ui_language"]
        picked_lang = st.selectbox(
            "🌐 Language / மொழி / भाषा",
            options=lang_keys,
            format_func=lambda k: LANGUAGE_OPTIONS[k],
            index=lang_keys.index(cur_lang) if cur_lang in lang_keys else 0,
            key="home_lang_select",
        )
        if picked_lang != st.session_state["ui_language"]:
            st.session_state["ui_language"] = picked_lang
            st.rerun()

    t = get_t(st.session_state["ui_language"])

    # Hero Section: Details + CTAs on left | 3D Animated Shield Stage on right
    hero_l, hero_r = st.columns([1.08, 1.22], gap="large")
    with hero_l:
        st.markdown(
            f"<div class='login-glass-header' style='display:flex;align-items:center;gap:16px;'>"
            f"{cyber_crest_svg(68)}"
            f"<div><div class='login-brand'>{t['title']}</div>"
            f"<div class='login-sub'>{t['subtitle']}</div></div>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.markdown(
            "<div style='background:rgba(255,255,255,0.92);border:1px solid #cbd5e1;"
            "border-radius:14px;padding:18px 20px;margin-bottom:14px;"
            "box-shadow:0 6px 18px rgba(15,23,42,0.06);'>"
            "<h3 style='margin:0 0 8px;color:#0f172a;font-size:1.28rem;'>"
            "Agentic AI-Powered Interactive Honeypots for Cybercrime Suspect Profiling</h3>"
            "<p style='margin:0 0 10px;color:#334155;font-size:0.9rem;line-height:1.55;'>"
            "Built for the <strong>Tamil Nadu Police Cyber Crime Wing (Hackathon 2027)</strong>, "
            "SentinelTrap AI safely engages synthetic scammers in real time across 5 Indian languages, "
            "extracts payment &amp; phishing IoCs, correlates repeat crime syndicates, maps BNS 2023 &amp; "
            "IT Act sections, and seals court-ready PDF dossiers <strong>100% locally on disk</strong>."
            "</p>"
            "<span class='legal-chip'>100% Local / Offline</span>"
            "<span class='legal-chip'>Zero Cloud API Leaks</span>"
            "<span class='legal-chip'>BSA 2023 Sec. 63</span>"
            "<span class='legal-chip'>BNS 2023 &amp; IT Act</span>"
            "</div>",
            unsafe_allow_html=True,
        )

        # Primary Login / Register buttons
        cta1, cta2 = st.columns(2)
        if cta1.button("🔐 Officer Login", type="primary", use_container_width=True, key="home_go_login"):
            st.session_state["portal_view"] = "login"
            st.session_state["auth_mode_radio"] = "login"
            st.rerun()
        if cta2.button("📝 Register New Account", use_container_width=True, key="home_go_register"):
            st.session_state["portal_view"] = "register"
            st.session_state["auth_mode_radio"] = "register"
            st.rerun()

        st.markdown(
            "<div style='margin-top:10px;font-size:0.78rem;color:#475569;text-align:center;'>"
            "Choose <strong>Chief Officer</strong> for full 6-tab Command access, or "
            "<strong>Police Officer</strong> for Case Details, Read File &amp; PDF downloads only."
            "</div>",
            unsafe_allow_html=True,
        )

    with hero_r:
        stage_html = _build_3d_hero_stage_html(
            hero_b64,
            status_text=t["hud_status"],
            caption_text=t["hud_caption"],
        )
        components.html(stage_html, height=560, scrolling=False)

    # All Features & Capabilities Showcase
    st.markdown("<h3 style='color:#0f172a;margin:18px 0 10px;'>✨ Platform Features &amp; Full Capabilities</h3>", unsafe_allow_html=True)
    features = [
        ("🤖", "Agentic Honeypot AI", "LangGraph multi-turn state machine with 3 adaptive personas (job_seeker, retail_investor, cautious_citizen), Kill-Switch, local Ollama LLM, and smart offline fallback.", "#1e40af"),
        ("🌐", "5 Indian Languages", "Auto-detects English, Tamil (தமிழ்), Tanglish, Hindi (हिन्दी), and Hinglish and replies naturally in the exact same script and dialect.", "#0284c7"),
        ("🔍", "Hybrid IoC Extractor", "Regex + optional local LLM extraction for UPI IDs (email-filtered), +91 Indian phone numbers, Bank Accounts, IFSC codes, Phishing URLs & BTC/ETH/USDT-TRC20 wallets.", "#d97706"),
        ("🕸️", "Syndicate Graph & Risk Engine", "NetworkX cross-case entity correlation detects repeat money-mule rings across platforms and computes explainable 1–100 Risk Scores (LOW to CRITICAL).", "#7c3aed"),
        ("🔐", "BSA 2023 Sec. 63 Forensics", "SHA-256 hash on every message, tamper-evident hash-chained audit logs, inline Read File viewer, standalone PDF/HTML/MD/JSON downloads & auto-sync to local disk exports/.", "#059669"),
        ("📲", "7 Social Media Bots & REST API", "Unified sandboxed webhooks for Telegram, WhatsApp, Instagram, Facebook Messenger, Discord, X (Twitter), and SMS plus a 14-route local FastAPI Explorer.", "#dc2626"),
    ]
    f_cols = st.columns(3)
    for i, (icon, f_title, f_desc, f_color) in enumerate(features):
        with f_cols[i % 3]:
            st.markdown(
                f"<div class='feat-card' style='border-top-color:{f_color};'>"
                f"<div style='font-size:1.5rem;'>{icon}</div>"
                f"<div class='feat-title'>{f_title}</div>"
                f"<div class='feat-desc'>{f_desc}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )

    # 4-Step Workflow Strip
    st.markdown("<h3 style='color:#0f172a;margin:10px 0 8px;'>⚙️ How SentinelTrap AI Works</h3>", unsafe_allow_html=True)
    w_cols = st.columns(4)
    steps = [
        ("STEP 01", "Engage Safely", "Honeypot persona chats politely to keep suspect engaged without revealing AI.", "#1e40af"),
        ("STEP 02", "Extract & Hash", "UPI, Bank, IFSC, Phone, URL & Crypto IoCs are extracted and SHA-256 sealed.", "#0284c7"),
        ("STEP 03", "Correlate & Score", "NetworkX spots repeat syndicate mules across cases and updates Risk (1–100).", "#d97706"),
        ("STEP 04", "HITL Verify & Export", "Officer approves BNS/IT Act charges, triggers Kill-Switch, or exports Court PDF.", "#059669"),
    ]
    for col, (s_num, s_title, s_desc, s_col) in zip(w_cols, steps):
        col.markdown(
            f"<div class='role-3d-card' style='border-left:4px solid {s_col};min-height:110px;'>"
            f"<div style='font-size:0.68rem;font-weight:800;color:{s_col};letter-spacing:0.7px;'>{s_num}</div>"
            f"<div style='font-size:0.95rem;font-weight:700;color:#0f172a;margin:2px 0 4px;'>{s_title}</div>"
            f"<div style='font-size:0.79rem;color:#475569;'>{s_desc}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    # Dual Role Comparison + Statutory Mapping Reference
    st.markdown("<h3 style='color:#0f172a;margin:10px 0 8px;'>👥 Dual Role Access &amp; Legal Mapping</h3>", unsafe_allow_html=True)
    dr1, dr2 = st.columns(2)
    dr1.markdown(
        f"<div class='role-3d-card role-3d-chief' style='padding:16px 18px;min-height:126px;'>"
        f"<strong style='color:#0f172a;font-size:1rem;'>{t['chief_role']}</strong> "
        f"<span class='role-pill pill-chief'>{t['chief_tag']}</span>"
        f"<ul style='margin:8px 0 0 18px;padding:0;color:#334155;font-size:0.84rem;line-height:1.55;'>"
        f"<li>Command Triage Queue, KPIs, TN Regional Units &amp; Severity Charts</li>"
        f"<li>Live Simulator (Demo Mode) &amp; 7 Social Media Bot Webhooks</li>"
        f"<li>Syndicate Graph, API Explorer, Kill-Switch, HITL Verify &amp; PDF Export</li>"
        f"</ul></div>",
        unsafe_allow_html=True,
    )
    dr2.markdown(
        f"<div class='role-3d-card role-3d-police' style='padding:16px 18px;min-height:126px;'>"
        f"<strong style='color:#0f172a;font-size:1rem;'>{t['police_role']}</strong> "
        f"<span class='role-pill pill-police'>{t['police_tag']}</span>"
        f"<ul style='margin:8px 0 0 18px;padding:0;color:#334155;font-size:0.84rem;line-height:1.55;'>"
        f"<li>Focused Case Details view only (clean, distraction-free)</li>"
        f"<li>Inline <strong>Read File</strong> viewer (HTML / Markdown / JSON)</li>"
        f"<li>Separate 1-click <strong>PDF / HTML / JSON</strong> downloads &amp; local disk archive</li>"
        f"</ul></div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div style='text-align:center;margin:8px 0 10px;'>"
        "<span class='legal-chip'>BNS 318(4) · IPC 420</span>"
        "<span class='legal-chip'>BNS 319(2) · IPC 419</span>"
        "<span class='legal-chip'>BNS 308(2) · IPC 384</span>"
        "<span class='legal-chip'>IT Act 66D</span>"
        "<span class='legal-chip'>IT Act 66C</span>"
        "<span class='legal-chip'>BSA 2023 Sec. 63</span>"
        "<span class='legal-chip'>Helpline: 1930</span>"
        "</div>",
        unsafe_allow_html=True,
    )

    # Bottom Call-to-Action Band
    st.markdown(
        "<div class='cta-band'>"
        "<strong style='color:#0f172a;font-size:1.05rem;'>Ready to enter SentinelTrap AI?</strong> "
        "<span style='color:#475569;font-size:0.88rem;'>"
        "Sign in with your Chief or Police account, or register a new local officer account in seconds."
        "</span></div>",
        unsafe_allow_html=True,
    )
    b1, b2 = st.columns(2)
    if b1.button("🔐 Proceed to Login", type="primary", use_container_width=True, key="home_bot_login"):
        st.session_state["portal_view"] = "login"
        st.session_state["auth_mode_radio"] = "login"
        st.rerun()
    if b2.button("📝 Proceed to Register", use_container_width=True, key="home_bot_register"):
        st.session_state["portal_view"] = "register"
        st.session_state["auth_mode_radio"] = "register"
        st.rerun()

    st.markdown(CREDITS_HTML, unsafe_allow_html=True)
    render_cookie_banner("home")


def _write_local_cookie_js(name: str, value: str, days: int = 30) -> None:
    """Persist a 100% local SameSite=Lax browser cookie (zero external tracking)."""
    safe_name = re.sub(r"[^a-zA-Z0-9_]", "", name)
    safe_val = re.sub(r"[^a-zA-Z0-9_.-]", "", value)
    max_age = int(days * 86400)
    components.html(
        f"<script>document.cookie='{safe_name}={safe_val}; max-age={max_age}; path=/; SameSite=Lax';</script>",
        height=0,
        scrolling=False,
    )


def render_cookie_banner(key_prefix: str = "portal") -> None:
    """Render a crisp white, privacy-first local-only Cookie Consent banner."""
    consent = st.session_state.get("cookie_consent")
    if consent is None:
        st.markdown(
            "<div style='margin-top:16px;padding:14px 18px;border-radius:12px;"
            "background:#ffffff;border:1px solid #cbd5e1;border-left:5px solid #1e40af;"
            "box-shadow:0 8px 24px rgba(15,23,42,0.10);color:#0f172a;'>"
            "<strong>🍪 Local Cookie &amp; Privacy Notice</strong><br/>"
            "<span style='font-size:0.83rem;color:#475569;'>"
            "SentinelTrap AI uses <strong>100% local browser cookies &amp; session storage</strong> "
            "only to remember your language preference, role session, and UI settings. "
            "<strong>Zero third-party trackers, zero ads, and zero cloud analytics.</strong>"
            "</span></div>",
            unsafe_allow_html=True,
        )
        c1, c2, c3 = st.columns([1.1, 1.1, 2.0])
        if c1.button("✅ Accept All (Local)", type="primary", use_container_width=True, key=f"{key_prefix}_ck_accept"):
            st.session_state["cookie_consent"] = "all"
            st.session_state["cookie_sync_pending"] = True
            st.rerun()
        if c2.button("🛡️ Essential Only", use_container_width=True, key=f"{key_prefix}_ck_ess"):
            st.session_state["cookie_consent"] = "essential"
            st.session_state["cookie_sync_pending"] = True
            st.rerun()
    else:
        if st.session_state.pop("cookie_sync_pending", False):
            _write_local_cookie_js("sentineltrap_cookie_consent", str(consent))
            if consent == "all":
                _write_local_cookie_js("sentineltrap_lang", st.session_state.get("ui_language", "English"))
        label_txt = "All Local Cookies Accepted" if consent == "all" else "Essential Local Cookies Only"
        ck_l, ck_r = st.columns([3.4, 1.0])
        ck_l.caption(f"🍪 Privacy Status: **{label_txt}** (100% local · zero external tracking)")
        if ck_r.button("Manage Cookies", use_container_width=True, key=f"{key_prefix}_ck_manage"):
            st.session_state["cookie_consent"] = None
            st.rerun()


def render_login_page() -> None:
    """Unified unauthenticated entry gate: Home (Features & Details) -> Login / Register."""
    st.session_state.setdefault("ui_language", "English")
    st.session_state.setdefault("portal_view", "home")

    if st.session_state["portal_view"] == "home":
        render_landing_page()
        return

    hero_b64 = get_hero_image_base64()
    _inject_portal_base_css()

    st.markdown(TN_CYBER_TOP_RIBBON_HTML, unsafe_allow_html=True)

    # Back-to-Home navigation bar
    back_l, back_r = st.columns([1.2, 3.0])
    if back_l.button("← Back to Home (Features & Details)", use_container_width=True, key="back_to_home_btn"):
        st.session_state["portal_view"] = "home"
        st.rerun()

    left_col, right_col = st.columns([1.05, 1.25], gap="large")

    with left_col:
        lang_keys = list(LANGUAGE_OPTIONS.keys())
        cur_lang = st.session_state["ui_language"]
        picked_lang = st.selectbox(
            "🌐 Language / மொழி / भाषा",
            options=lang_keys,
            format_func=lambda k: LANGUAGE_OPTIONS[k],
            index=lang_keys.index(cur_lang) if cur_lang in lang_keys else 0,
            key="login_lang_select",
        )
        if picked_lang != st.session_state["ui_language"]:
            st.session_state["ui_language"] = picked_lang
            st.rerun()

        t = get_t(st.session_state["ui_language"])

        st.markdown(
            f"<div class='login-glass-header' style='display:flex;align-items:center;gap:14px;'>"
            f"{cyber_crest_svg(62)}"
            f"<div><div class='login-brand'>{t['title']}</div>"
            f"<div class='login-sub'>{t['subtitle']}</div></div>"
            f"</div>",
            unsafe_allow_html=True,
        )

        rc1, rc2 = st.columns(2)
        rc1.markdown(
            f"<div class='role-3d-card role-3d-chief'>"
            f"<strong style='color:#0f172a;'>{t['chief_role']}</strong><br/>"
            f"<span class='role-pill pill-chief'>{t['chief_tag']}</span><br/>"
            f"{t['chief_desc']}</div>",
            unsafe_allow_html=True,
        )
        rc2.markdown(
            f"<div class='role-3d-card role-3d-police'>"
            f"<strong style='color:#0f172a;'>{t['police_role']}</strong><br/>"
            f"<span class='role-pill pill-police'>{t['police_tag']}</span><br/>"
            f"{t['police_desc']}</div>",
            unsafe_allow_html=True,
        )

        st.session_state.setdefault("auth_mode_radio", st.session_state["portal_view"] if st.session_state["portal_view"] in ("login", "register") else "login")
        auth_mode = st.radio(
            "Portal Action",
            options=["login", "register"],
            format_func=lambda m: f"🔐 {t['login_btn'].split(' ')[0]} / Sign In" if m == "login" else "📝 Register New Account",
            horizontal=True,
            label_visibility="collapsed",
            key="auth_mode_radio",
        )
        st.session_state["portal_view"] = auth_mode

        role_key = st.radio(
            t["role_label"],
            options=["chief", "police"],
            format_func=lambda r: t["chief_role"] if r == "chief" else t["police_role"],
            horizontal=True,
            key="login_role_radio",
        )

        if auth_mode == "login":
            with st.form("dual_login_form"):
                username = st.text_input(t["username"], placeholder=t["username_ph"])
                password = st.text_input(t["password"], type="password", placeholder=t["password_ph"])
                submit = st.form_submit_button(f"🔐 {t['login_btn']}", type="primary", use_container_width=True)

            if submit:
                if not username.strip() or not password:
                    st.error(t["error_empty"])
                else:
                    user_info = verify_credentials(role_key, username, password)
                    if user_info:
                        st.session_state["authenticated"] = True
                        st.session_state["auth_role"] = user_info["role"]
                        st.session_state["auth_user"] = user_info["username"]
                        st.session_state["auth_display_name"] = user_info["display_name"]
                        st.rerun()
                    else:
                        st.error(t["error_invalid"])
        else:
            with st.form("dual_register_form", clear_on_submit=False):
                reg_name = st.text_input("Full Name / Officer Name", placeholder="e.g., Inspector M. Priya")
                rc_a, rc_b = st.columns(2)
                reg_username = rc_a.text_input(t["username"], placeholder="e.g., priya_ccw")
                reg_badge = rc_b.text_input("Badge / Station ID (Optional)", placeholder="e.g., TN-CCW-204")
                rp_a, rp_b = st.columns(2)
                reg_pass = rp_a.text_input(t["password"], type="password", placeholder="Min 6 characters")
                reg_pass2 = rp_b.text_input("Confirm Password", type="password", placeholder="Re-enter password")
                chief_code = ""
                if role_key == "chief":
                    chief_code = st.text_input(
                        "Chief Authorization Code",
                        type="password",
                        placeholder="Enter local Chief auth code",
                    )
                reg_submit = st.form_submit_button("📝 Create Local Account", type="primary", use_container_width=True)

            if reg_submit:
                ok, msg = register_user(
                    role=role_key,
                    full_name=reg_name,
                    username=reg_username,
                    password=reg_pass,
                    confirm_password=reg_pass2,
                    badge_id=reg_badge,
                    chief_auth_code=chief_code,
                )
                if ok:
                    st.success(f"✅ {msg}")
                else:
                    st.error(msg)

        creds = get_configured_credentials()
        reg_count = len(load_registered_users())
        with st.expander(t["demo_hint_title"], expanded=False):
            st.markdown(
                f"- **Chief** → `{creds['chief']['username']}` / `{creds['chief']['password']}`  \n"
                f"- **Police** → `{creds['police']['username']}` / `{creds['police']['password']}`  \n"
                f"- **Chief Registration Auth Code** → `{os.getenv('CHIEF_REGISTRATION_CODE', 'TNCCW2026')}`  \n"
                f"- **Registered Local Accounts (`data/users.json`):** `{reg_count}`"
            )
            st.caption(t["demo_note"])

    with right_col:
        t = get_t(st.session_state["ui_language"])
        stage_html = _build_3d_hero_stage_html(
            hero_b64,
            status_text=t["hud_status"],
            caption_text=t["hud_caption"],
        )
        components.html(stage_html, height=565, scrolling=False)

    st.markdown(CREDITS_HTML, unsafe_allow_html=True)
    render_cookie_banner("auth")
