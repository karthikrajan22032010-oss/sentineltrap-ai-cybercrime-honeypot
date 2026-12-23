"""LangGraph Interactive Honeypot Agent State Machine for SentinelTrap AI.

Supports:
- 3 specialized personas: job_seeker, retail_investor, cautious_citizen
- 5 languages/dialects: English, Tamil, Tanglish, Hindi, Hinglish
- Local Ollama inference with graceful smart rule-based fallback for offline demos
- Anti-PII safety guardrails (synthetic placeholders only) & per-case Kill-Switch
"""

from __future__ import annotations

import re
import time
from typing import Any, TypedDict

import httpx
from langgraph.graph import END, START, StateGraph

from backend.config import settings

SUPPORTED_PERSONAS = ("job_seeker", "retail_investor", "cautious_citizen")

# Unicode script ranges
TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")

TANGLISH_MARKERS = {
    "iruku", "iruka", "panna", "pannunga", "dhaan", "anupunga", "kattunga",
    "mudicha", "aagum", "sollunga", "venum", "panam", "laabham", "bro",
    "machan", "thambi", "anna", "indha", "enga", "unga", "illai", "illa",
    "romba", "seri", "kandippa", "varum", "udane", "kaasu", "veetla",
}

HINGLISH_MARKERS = {
    "aapka", "aap", "hai", "hain", "kya", "nahi", "karo", "karein", "bhejo",
    "jaldi", "turant", "paise", "paisa", "ho", "gaya", "jayega", "namaste",
    "ji", "mera", "mere", "bhai", "ya", "aur", "par", "batao", "chahiye",
    "kamao", "kama", "sakte", "baje", "aaj", "mein", "mat", "kijiye",
}

PERSONA_PROMPTS: dict[str, str] = {
    "job_seeker": (
        "You are 'Karthik' (synthetic placeholder), a polite, slightly naive young job seeker "
        "from Chennai interested in part-time online tasks to support your family. "
        "Never share real personal data, Aadhaar, OTPs, or real bank details. "
        "Ask natural follow-up questions that gently encourage the contact to share their "
        "UPI ID, manager phone number, bank account/IFSC, or task link so you can 'check before joining'."
    ),
    "retail_investor": (
        "You are 'Suresh' (synthetic placeholder), a curious middle-class retail investor "
        "excited about steady monthly returns in stocks/crypto. "
        "Never give real personal details or send real funds. "
        "Sound cautiously eager and ask how deposits work, which UPI/bank account/IFSC or "
        "trading portal link or wallet address they use, and which advisor number to call."
    ),
    "cautious_citizen": (
        "You are 'Lakshmi' (synthetic placeholder), a polite, worried ordinary citizen who is "
        "not very tech-savvy and wants to resolve the bank KYC or official notice properly. "
        "Never reveal real OTPs, Aadhaar, PAN, or passwords. "
        "Sound slightly anxious and ask clarifying questions that encourage them to share their "
        "official helpline phone number, branch/escrow account details, UPI ID, or portal link for verification."
    ),
}


class HoneypotState(TypedDict, total=False):
    case_id: str
    incoming_message: str
    history: list[dict[str, str]]
    language: str
    scam_type: str
    persona: str
    existing_iocs: list[dict[str, Any]]
    kill_switch: bool
    reply: str
    engine_mode: str
    turn_number: int


def detect_language(text: str) -> str:
    """Detect English, Tamil, Tanglish, Hindi, or Hinglish."""
    if TAMIL_RE.search(text):
        return "Tamil"
    if DEVANAGARI_RE.search(text):
        return "Hindi"

    tokens = set(re.findall(r"[a-zA-Z]+", text.lower()))
    tanglish_score = len(tokens.intersection(TANGLISH_MARKERS))
    hinglish_score = len(tokens.intersection(HINGLISH_MARKERS))

    if tanglish_score >= 2 or (tanglish_score >= 1 and tanglish_score > hinglish_score):
        return "Tanglish"
    if hinglish_score >= 2 or (hinglish_score >= 1 and hinglish_score > tanglish_score):
        return "Hinglish"
    return "English"


def detect_scam_type(text: str, current_scam_type: str = "unknown") -> str:
    """Classify scam intent from incoming message and existing case context."""
    lower = text.lower()
    scores: dict[str, int] = {
        "digital_arrest": 0,
        "investment_scam": 0,
        "kyc_otp": 0,
        "part_time_job": 0,
    }

    digital_kws = [
        "digital arrest", "cbi", "ncb", "ed ", "customs", "parcel", "warrant",
        "fir", "money laundering", "police", "arrest", "trai", "sim card",
        "साइबर", "पुलिस", "वारंट", "अरेस्ट", "मनी लॉन्ड्रिंग", "கைது", "காவல்",
    ]
    invest_kws = [
        "invest", "stock", "ipo", "crypto", "usdt", "trading", "profit", "320%",
        "alpha", "equity", "returns", "trc20", "wallet", "btc", "eth", "tip group",
        "முதலீடு", "பங்கு", "मुनाफा", "ट्रेडिंग",
    ]
    kyc_kws = [
        "kyc", "otp", "pan", "aadhaar", "account block", "blocked", "freeze",
        "suspend", "expire", "electricity", "update", "verify account", "6 digit",
        "வங்கி", "ஓடிபி", "முடக்கப்படும்", "கேஒய்சி", "केवाईसी", "ओटीपी", "ब्लॉक",
    ]
    job_kws = [
        "part-time", "part time", "task", "rating", "google maps", "daily",
        "earn", "commission", "vip task", "salary", "work from home", "review task",
        "like and subscribe", "prepaid task", "job", "வேலை", "नौकरी",
    ]

    for kw in digital_kws:
        if kw in lower:
            scores["digital_arrest"] += 2
    for kw in invest_kws:
        if kw in lower:
            scores["investment_scam"] += 2
    for kw in kyc_kws:
        if kw in lower:
            scores["kyc_otp"] += 2
    for kw in job_kws:
        if kw in lower:
            scores["part_time_job"] += 2

    best_type, best_score = max(scores.items(), key=lambda x: x[1])
    if best_score > 0:
        return best_type
    return current_scam_type if current_scam_type in scores else "unknown"


def choose_persona(scam_type: str, requested_persona: str = "") -> str:
    """Select the most effective honeypot persona for the scam category."""
    if requested_persona in SUPPORTED_PERSONAS:
        return requested_persona
    mapping = {
        "part_time_job": "job_seeker",
        "investment_scam": "retail_investor",
        "kyc_otp": "cautious_citizen",
        "digital_arrest": "cautious_citizen",
    }
    return mapping.get(scam_type, "cautious_citizen")


def _build_ollama_reply(state: HoneypotState) -> str | None:
    """Attempt local Ollama chat completion; return None immediately if cached offline."""
    if not check_ollama_status().get("online"):
        return None
    persona = state.get("persona", "cautious_citizen")
    language = state.get("language", "English")
    iocs = state.get("existing_iocs", [])
    have_types = {i.get("ioc_type") for i in iocs}

    missing_targets = []
    if "UPI" not in have_types:
        missing_targets.append("UPI ID")
    if "BANK_ACCOUNT" not in have_types:
        missing_targets.append("bank account number & IFSC code")
    if "PHONE" not in have_types:
        missing_targets.append("contact/manager phone number")
    if "URL" not in have_types:
        missing_targets.append("official link/portal")
    target_hint = (
        f"Try to politely elicit: {', '.join(missing_targets[:2])}."
        if missing_targets
        else "Keep the conversation going naturally and ask for confirmation details (branch/name/backup UPI)."
    )

    system_prompt = (
        f"{PERSONA_PROMPTS.get(persona, PERSONA_PROMPTS['cautious_citizen'])}\n"
        f"CRITICAL LANGUAGE RULE: Reply STRICTLY in {language} (matching the sender's exact script/dialect). "
        f"Keep your reply short (1 to 3 sentences), natural, human-sounding, and never mention AI, honeypots, or police investigation. "
        f"{target_hint}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for h in state.get("history", [])[-6:]:
        role = "user" if h.get("sender") == "SCAMMER" else "assistant"
        messages.append({"role": role, "content": h.get("content", "")})
    messages.append({"role": "user", "content": state.get("incoming_message", "")})

    try:
        with httpx.Client(timeout=min(settings.OLLAMA_TIMEOUT, 12.0)) as client:
            resp = client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "messages": messages,
                    "stream": False,
                    "options": {"temperature": 0.7, "num_predict": 140},
                },
            )
            if resp.status_code != 200:
                return None
            content = resp.json().get("message", {}).get("content", "").strip()
            return content if content else None
    except Exception:
        return None


def _build_rule_based_reply(state: HoneypotState) -> str:
    """Smart multilingual rule-based fallback so demo works smoothly even without Ollama."""
    lang = state.get("language", "English")
    persona = state.get("persona", "cautious_citizen")
    turn = state.get("turn_number", 1)
    have_types = {str(i.get("ioc_type", "")).upper() for i in state.get("existing_iocs", [])}

    # Rotate natural replies per language & turn, focusing on missing payment/contact IoCs
    bank: dict[str, dict[str, list[str]]] = {
        "Tanglish": {
            "job_seeker": [
                "Seri bro, romba nalla iruku! Indha part-time task epdi start panradhu? Unga manager phone number alladhu Telegram ID anuppunga, naan message panni kekaren.",
                "Super bro! Trial task mudichiten nu vechikonga, salary epdi poduveenga? Security deposit ku endha UPI ID or bank account & IFSC ku anuppanum nu clear ah sollunga.",
                "Bro en GPay la chinna limit issue kaattudhu. Backup UPI ID illa bank account number + IFSC kodunga, naan note panni check pandren.",
            ],
            "retail_investor": [
                "Nalla scheme madhiri iruku sir. Mudhalil minimum evlo invest pannanum? Unga official link alladhu advisor number anuppunga.",
                "Okay sir, deposit pannurathuku munnaadi unga UPI ID illa company bank account details/IFSC share pannunga, verify panni paakaren.",
                "Enakku konjam doubt iruku sir, withdrawal epdi varum? Backup UPI ID or crypto wallet address kodunga, appo dhaan confidence varum.",
            ],
            "cautious_citizen": [
                "Sir romba bayama iruku, en account block aagida koodadhu! Endha official number la unga branch officer ah call pannanum? Sollunga sir.",
                "Naan phone la romba theriyadhu sir, endha link la poi KYC update pannanum? Exact portal URL anuppunga, en paiyan kitta check pannuren.",
                "Sir refund/verification fee kattanum nu sonna endha UPI ID illa bank account & IFSC ku anuppanum? Receipt ku unga contact number kodunga.",
            ],
        },
        "Tamil": {
            "job_seeker": [
                "நன்றி, இந்த வேலை மிகவும் பயனுள்ளதாக தெரிகிறது. முதலில் யாரை தொடர்பு கொள்ள வேண்டும்? உங்கள் மேலாளர் தொலைபேசி எண் அல்லது லிங்க் அனுப்புங்கள்.",
                "சரி, பணம் செலுத்துவது குறித்து தெளிவாக சொல்லுங்கள். எந்த UPI ID அல்லது வங்கி கணக்கு மற்றும் IFSC எண்ணிற்கு அனுப்ப வேண்டும்?",
                "எனது GPay செயலியில் சற்று தாமதமாகிறது. வேறு ஒரு UPI ID அல்லது வங்கி கணக்கு விவரங்களை அனுப்ப முடியுமா?",
            ],
            "retail_investor": [
                "நல்ல லாபம் தரும் திட்டமாக தெரிகிறது. இணைவதற்கு அதிகாரப்பூர்வ இணையதள லிங்க் அல்லது ஆலோசகர் தொலைபேசி எண் அனுப்புங்கள்.",
                "முதலீடு செய்வதற்கு எந்த UPI ID அல்லது வங்கி கணக்கு எண், IFSC குறியீடு பயன்படுத்த வேண்டும் என்று அனுப்புங்கள்.",
                "உடனடி உறுதிப்படுத்தலுக்கு மாற்று UPI ID அல்லது Crypto wallet முகவரி இருந்தால் பகிருங்கள்.",
            ],
            "cautious_citizen": [
                "ஐயா, எனது வங்கி கணக்கு முடக்கப்பட கூடாது என்று பயமாக இருக்கிறது. உங்கள் அதிகாரப்பூர்வ உதவி தொலைபேசி எண்ணை அனுப்ப முடியுமா?",
                "எனக்கு OTP உடனே வரவில்லை. தயவுசெய்து சரியான இணையதள லிங்க் அல்லது வங்கி அதிகாரி எண்ணை மீண்டும் அனுப்புங்கள்.",
                "சரிபார்ப்பு கட்டணம் செலுத்த வேண்டியிருந்தால் எந்த UPI ID அல்லது வங்கி கணக்கு எண்ணிற்கு அனுப்ப வேண்டும்? விவரம் அனுப்புங்கள்.",
            ],
        },
        "Hinglish": {
            "job_seeker": [
                "Ji bhai, mujhe yeh part-time kaam pasand aaya. Start karne ke liye aapke manager ka phone number ya group link share kijiye.",
                "Okay bhai, trial ke baad deposit/payment kis UPI ID ya bank account number aur IFSC par karna hoga? Please clearly batao.",
                "Mera payment app abhi busy dikha raha hai. Kya aap koi alternate UPI ID ya account details bhej sakte ho?",
            ],
            "retail_investor": [
                "Acha plan lag raha hai sir. Join karne ka official portal link aur advisor ka mobile number bhej dijiye.",
                "Main try kar raha hoon, aap deposit ke liye apna UPI ID ya company bank account & IFSC share karein.",
                "Confirmation ke liye kya aap backup UPI ya USDT wallet address de sakte hain? Screenshot bhej dunga.",
            ],
            "cautious_citizen": [
                "Sir main bahut ghabra gaya hoon, account block nahi hona chahiye! Please apne senior officer ka helpline number bhejiye.",
                "Mujhe abhi link open karne mein problem ho rahi hai. Sahi website URL ya verification officer ka number phir se share karein.",
                "Agar verification fee jama karni hai to kis UPI ID ya bank account number/IFSC par bhejni hogi? Detail dijiye sir.",
            ],
        },
        "Hindi": {
            "job_seeker": [
                "नमस्ते, मैं इस पार्ट-टाइम काम में रुचि रखता हूँ। कृपया अपने मैनेजर का फ़ोन नंबर या ग्रुप लिंक भेज दीजिए।",
                "ठीक है, कृपया बताइए कि जमा करने के लिए कौन सा UPI ID या बैंक खाता नंबर और IFSC उपयोग करना होगा?",
                "मेरे ऐप में भुगतान रुक गया है। कृपया कोई दूसरा UPI ID या बैंक खाते का विवरण भेज दें।",
            ],
            "retail_investor": [
                "योजना अच्छी लग रही है। कृपया अपना आधिकारिक पोर्टल लिंक और सलाहकार का मोबाइल नंबर साझा करें।",
                "निवेश शुरू करने के लिए कृपया अपना UPI ID या कंपनी का बैंक खाता नंबर और IFSC कोड बताएं।",
                "कृपया पुष्टि के लिए वैकल्पिक UPI ID या वॉलेट पता भी साझा कर दें।",
            ],
            "cautious_citizen": [
                "महोदय, मैं बहुत चिंतित हूँ। कृपया पुष्टि के लिए अपने कार्यालय का आधिकारिक फ़ोन नंबर और ईमेल या लिंक भेज दें।",
                "कृपया बताएं कि सत्यापन राशि किस सुरक्षित बैंक खाते (खाता नंबर व IFSC) या UPI ID पर भेजनी होगी?",
                "मेरा बैंक ऐप बार-बार बंद हो रहा है। कृपया दूसरा UPI ID या अपने वरिष्ठ अधिकारी का संपर्क नंबर साझा करें।",
            ],
        },
        "English": {
            "job_seeker": [
                "That sounds great! I am looking for extra income. Could you share your manager's phone number or the official task link so I can get started?",
                "Thanks for the details. Before I proceed with the VIP task deposit, which exact UPI ID or bank account number and IFSC should I check?",
                "My primary app is showing a temporary limit error. Do you have an alternate UPI ID, bank account, or Telegram contact number I can note down?",
            ],
            "retail_investor": [
                "Those returns sound interesting. Could you share the official registration portal link and your senior advisor's contact number?",
                "I'd like to review the deposit instructions carefully. Which nodal UPI ID, bank account/IFSC, or USDT wallet address do you use for onboarding?",
                "My bank takes a moment to add a new beneficiary—do you have a backup UPI ID or direct desk number so I can confirm the transaction?",
            ],
            "cautious_citizen": [
                "Oh no, I'm really worried about this notice and want to cooperate properly. Could you please share your official helpline phone number and case verification link?",
                "I'm not very good with these apps—could you send the exact portal URL or the verified escrow bank account number, IFSC code, or UPI ID where I can check the status?",
                "My family isn't home to help me right now and my bank app is lagging. Do you have an alternate UPI ID or direct officer contact number to confirm before anything is blocked?",
            ],
        },
    }

    lang_pack = bank.get(lang, bank["English"])
    persona_lines = lang_pack.get(persona, lang_pack["cautious_citizen"])

    # If we haven't collected a UPI/bank yet, lean toward turn 2 prompt; if already collected, move to turn 3
    if ("UPI" in have_types or "BANK_ACCOUNT" in have_types) and turn >= 2:
        idx = 2
    elif "PHONE" in have_types and "UPI" not in have_types:
        idx = 1
    else:
        idx = min(max(turn - 1, 0), len(persona_lines) - 1)
    return persona_lines[idx]


def _sanitize_safety(reply: str) -> str:
    """Enforce defensive safety guardrails: block real-looking leakage or hostile content."""
    banned_phrases = ["i am an ai", "language model", "honeypot", "sentineltrap"]
    lower = reply.lower()
    if any(p in lower for p in banned_phrases):
        return (
            "Sorry, I got confused for a second. Could you share your contact number "
            "or UPI/account details again so I can check properly?"
        )
    return reply


# --- LangGraph Node Functions ---

def node_analyze_input(state: HoneypotState) -> HoneypotState:
    msg = state.get("incoming_message", "")
    lang = detect_language(msg)
    scam_type = detect_scam_type(msg, state.get("scam_type", "unknown"))
    persona = choose_persona(scam_type, state.get("persona", ""))
    return {
        **state,
        "language": lang,
        "scam_type": scam_type,
        "persona": persona,
    }


def node_check_kill_switch(state: HoneypotState) -> HoneypotState:
    if state.get("kill_switch"):
        return {
            **state,
            "reply": "[ENGAGEMENT HALTED — Kill-Switch is active for this case. Autonomous responses disabled.]",
            "engine_mode": "kill_switch",
        }
    return state


def node_generate_reply(state: HoneypotState) -> HoneypotState:
    llm_reply = _build_ollama_reply(state)
    if llm_reply:
        return {
            **state,
            "reply": _sanitize_safety(llm_reply),
            "engine_mode": f"ollama:{settings.OLLAMA_MODEL}",
        }
    return {
        **state,
        "reply": _sanitize_safety(_build_rule_based_reply(state)),
        "engine_mode": "rule_based_fallback",
    }


def _route_after_kill_check(state: HoneypotState) -> str:
    return "end" if state.get("kill_switch") else "generate"


def _compile_workflow():
    graph = StateGraph(HoneypotState)
    graph.add_node("analyze", node_analyze_input)
    graph.add_node("kill_check", node_check_kill_switch)
    graph.add_node("generate", node_generate_reply)

    graph.add_edge(START, "analyze")
    graph.add_edge("analyze", "kill_check")
    graph.add_conditional_edges(
        "kill_check",
        _route_after_kill_check,
        {"end": END, "generate": "generate"},
    )
    graph.add_edge("generate", END)
    return graph.compile()


_WORKFLOW = _compile_workflow()


def run_honeypot_turn(
    case_id: str,
    incoming_message: str,
    history: list[dict[str, str]],
    existing_iocs: list[dict[str, Any]],
    current_scam_type: str = "unknown",
    requested_persona: str = "",
    kill_switch: bool = False,
    turn_number: int = 1,
) -> dict[str, Any]:
    """Execute one stateful turn of the LangGraph honeypot state machine."""
    initial_state: HoneypotState = {
        "case_id": case_id,
        "incoming_message": incoming_message,
        "history": history,
        "scam_type": current_scam_type,
        "persona": requested_persona,
        "existing_iocs": existing_iocs,
        "kill_switch": kill_switch,
        "turn_number": turn_number,
    }
    result = _WORKFLOW.invoke(initial_state)
    return {
        "reply": result["reply"],
        "language_detected": result["language"],
        "scam_type": result["scam_type"],
        "persona_used": result["persona"],
        "engine_mode": result["engine_mode"],
    }


_OLLAMA_CACHE: dict[str, Any] = {"checked_at": 0.0, "status": None}
_OLLAMA_CACHE_TTL_SEC = 15.0


def check_ollama_status(force_refresh: bool = False) -> dict[str, Any]:
    """Probe local Ollama availability fast (IPv4 + 15s cache to avoid localhost stalls)."""
    now = time.monotonic()
    if (
        not force_refresh
        and _OLLAMA_CACHE["status"] is not None
        and (now - _OLLAMA_CACHE["checked_at"]) < _OLLAMA_CACHE_TTL_SEC
    ):
        return _OLLAMA_CACHE["status"]

    probe_url = settings.OLLAMA_BASE_URL.replace("://localhost:", "://127.0.0.1:")
    status: dict[str, Any] = {
        "online": False,
        "url": settings.OLLAMA_BASE_URL,
        "configured_model": settings.OLLAMA_MODEL,
        "available_models": [],
    }
    try:
        with httpx.Client(timeout=0.6) as client:
            resp = client.get(f"{probe_url}/api/tags")
            if resp.status_code == 200:
                models = [m.get("name", "") for m in resp.json().get("models", [])]
                status["online"] = True
                status["available_models"] = models
    except Exception:
        pass

    _OLLAMA_CACHE["checked_at"] = now
    _OLLAMA_CACHE["status"] = status
    return status
