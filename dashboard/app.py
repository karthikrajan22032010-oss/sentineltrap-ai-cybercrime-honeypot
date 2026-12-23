"""SentinelTrap AI — TN Police Cyber Crime Wing Officer Command Dashboard.

5-Tab Streamlit Dashboard:
1. Command Triage View
2. Live Simulator (Demo Mode)
3. Syndicate Graph & Cross-Case Links
4. Case File & HITL Verification
5. API Explorer (Local REST)
"""

from __future__ import annotations

import html
import json
import os
import time
from datetime import datetime, timedelta, timezone
from typing import Any

import networkx as nx
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

load_dotenv()

try:
    from dashboard.auth import (
        CREDITS_HTML,
        LANGUAGE_OPTIONS,
        TN_CYBER_TOP_RIBBON_HTML,
        cyber_crest_svg,
        get_hero_image_base64,
        get_t,
        get_watermark_css,
        render_cookie_banner,
        render_login_page,
    )
except ImportError:
    from auth import (
        CREDITS_HTML,
        LANGUAGE_OPTIONS,
        TN_CYBER_TOP_RIBBON_HTML,
        cyber_crest_svg,
        get_hero_image_base64,
        get_t,
        get_watermark_css,
        render_cookie_banner,
        render_login_page,
    )

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
PUBLIC_BACKEND_URL = os.getenv("PUBLIC_BACKEND_URL", BACKEND_URL).rstrip("/")

st.set_page_config(
    page_title="SentinelTrap AI | TN Police Cyber Crime Wing",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Crisp Full White (Light) Tamil Nadu Cyber Security Command Center Theme ---
st.markdown(
    f"""
    <style>
        {get_watermark_css()}
        .stAppDeployButton, [data-testid="stAppDeployButton"], .stDeployButton,
        header [data-testid="stToolbarActions"] {{
            display: none !important;
            visibility: hidden !important;
        }}
        .stApp {{
            color: #0f172a;
        }}
        header[data-testid="stHeader"] {{
            background: #ffffff !important;
            border-bottom: 1px solid #e2e8f0 !important;
        }}
        section[data-testid="stSidebar"] {{
            background: #ffffff;
            border-right: 1px solid #cbd5e1;
        }}
        .cmd-header {{
            background: linear-gradient(95deg, #ffffff 0%, #f8fafc 65%, #eff6ff 100%);
            border: 1px solid #cbd5e1;
            border-left: 6px solid #1e40af;
            border-radius: 14px;
            padding: 18px 24px;
            margin-bottom: 18px;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.08);
        }}
        .cmd-header h1 {{
            margin: 0;
            font-size: 1.7rem;
            font-weight: 800;
            color: #0f172a;
            letter-spacing: 0.25px;
        }}
        .cmd-header p {{
            margin: 4px 0 0;
            color: #1e40af;
            font-size: 0.88rem;
            font-weight: 500;
        }}
        .kpi-card {{
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid #cbd5e1;
            border-top: 3px solid #1e40af;
            border-radius: 14px;
            padding: 15px 18px;
            text-align: left;
            margin-bottom: 10px;
            box-shadow: 0 6px 18px rgba(15, 23, 42, 0.06);
            transition: transform 0.22s ease, box-shadow 0.22s ease, border-color 0.22s ease;
        }}
        .kpi-card:hover {{
            transform: translateY(-4px);
            border-color: #2563eb;
            box-shadow: 0 14px 28px rgba(15, 23, 42, 0.12);
        }}
        .kpi-label {{
            font-size: 0.74rem;
            text-transform: uppercase;
            letter-spacing: 0.75px;
            color: #475569;
            font-weight: 600;
            margin-bottom: 5px;
        }}
        .kpi-value {{
            font-size: 1.95rem;
            font-weight: 800;
            color: #0f172a;
            line-height: 1.1;
        }}
        .kpi-sub {{
            font-size: 0.74rem;
            color: #1e40af;
            margin-top: 5px;
        }}
        .badge {{
            display: inline-block;
            padding: 2px 10px;
            border-radius: 999px;
            font-size: 0.71rem;
            font-weight: 700;
            letter-spacing: 0.5px;
        }}
        .badge-CRITICAL {{ background: #fee2e2; color: #991b1b; border: 1px solid #ef4444; }}
        .badge-HIGH {{ background: #ffedd5; color: #9a3412; border: 1px solid #f97316; }}
        .badge-MEDIUM {{ background: #fef3c7; color: #92400e; border: 1px solid #d97706; }}
        .badge-LOW {{ background: #d1fae5; color: #065f46; border: 1px solid #10b981; }}
        .badge-OK {{ background: #d1fae5; color: #065f46; border: 1px solid #10b981; }}
        .badge-KILL {{ background: #fee2e2; color: #7f1d1d; border: 1px solid #dc2626; }}
        .chat-bubble {{
            border-radius: 12px;
            padding: 12px 15px;
            margin-bottom: 10px;
            font-size: 0.92rem;
            line-height: 1.48;
            color: #0f172a;
            box-shadow: 0 3px 10px rgba(15, 23, 42, 0.05);
            transition: transform 0.2s ease;
        }}
        .chat-bubble:hover {{
            transform: translateX(3px);
        }}
        .chat-scammer {{
            background: #fef2f2;
            border: 1px solid #fecaca;
            border-left: 4px solid #dc2626;
        }}
        .chat-honeypot {{
            background: #eff6ff;
            border: 1px solid #bfdbfe;
            border-left: 4px solid #1d4ed8;
        }}
        .hash-line {{
            font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
            font-size: 0.71rem;
            color: #475569;
            margin-top: 6px;
            word-break: break-all;
        }}
        .panel-box {{
            background: rgba(255, 255, 255, 0.92);
            border: 1px solid #cbd5e1;
            border-radius: 12px;
            padding: 14px 16px;
            margin-bottom: 10px;
            color: #1e293b;
            box-shadow: 0 4px 14px rgba(15, 23, 42, 0.05);
        }}
        .stTabs [data-baseweb="tab-list"] {{
            gap: 8px;
        }}
        .stTabs [data-baseweb="tab"] {{
            background: #f1f5f9;
            border: 1px solid #cbd5e1;
            border-radius: 10px 10px 0 0;
            color: #334155;
            padding: 9px 17px;
            font-weight: 500;
            transition: all 0.2s ease;
        }}
        .stTabs [data-baseweb="tab"]:hover {{
            border-color: #1e40af;
            color: #0f172a;
            background: #e2e8f0;
        }}
        .stTabs [aria-selected="true"] {{
            background: #ffffff !important;
            border-color: #1e40af !important;
            border-bottom: 3px solid #d97706 !important;
            color: #1e3a8a !important;
            font-weight: 700;
            box-shadow: 0 -2px 10px rgba(15, 23, 42, 0.06);
        }}
    </style>
    """,
    unsafe_allow_html=True,
)


# --- API Helpers ---

def api_get(path: str, params: dict[str, Any] | None = None, timeout: float = 10.0) -> Any:
    resp = requests.get(f"{BACKEND_URL}{path}", params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def api_get_raw(path: str, params: dict[str, Any] | None = None) -> bytes:
    resp = requests.get(f"{BACKEND_URL}{path}", params=params, timeout=15.0)
    resp.raise_for_status()
    return resp.content


def api_post(path: str, payload: dict[str, Any] | None = None, params: dict[str, Any] | None = None, timeout: float = 35.0) -> Any:
    resp = requests.post(f"{BACKEND_URL}{path}", json=payload, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def kpi_card(label: str, value: str | int, sub: str = "", accent: str = "#0f172a") -> str:
    return (
        f"<div class='kpi-card'>"
        f"<div class='kpi-label'>{html.escape(label)}</div>"
        f"<div class='kpi-value' style='color:{accent};'>{html.escape(str(value))}</div>"
        f"<div class='kpi-sub'>{html.escape(sub)}</div>"
        f"</div>"
    )


def severity_badge(level: str) -> str:
    lvl = level.upper() if level else "LOW"
    return f"<span class='badge badge-{lvl}'>{lvl}</span>"


def build_plotly_graph(graph_data: dict[str, Any]) -> go.Figure:
    """Build an interactive dark-navy NetworkX + Plotly syndicate correlation graph."""
    nodes = graph_data.get("nodes", [])
    edges = graph_data.get("edges", [])

    if not nodes:
        fig = go.Figure()
        fig.update_layout(
            paper_bgcolor="#081426",
            plot_bgcolor="#081426",
            font=dict(color="#94a3b8"),
            annotations=[
                dict(
                    text="No cases or IoCs yet. Load demo cases or simulate a chat first.",
                    showarrow=False,
                    font=dict(size=15, color="#94a3b8"),
                )
            ],
            height=460,
        )
        return fig

    G = nx.Graph()
    for n in nodes:
        G.add_node(n["id"], **n)
    for e in edges:
        G.add_edge(e["source"], e["target"], **e)

    pos = nx.spring_layout(G, seed=42, k=0.9, iterations=80)

    # Separate normal edges vs shared syndicate connector edges
    normal_x, normal_y = [], []
    synd_x, synd_y = [], []
    for u, v, attrs in G.edges(data=True):
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        if attrs.get("is_syndicate_edge"):
            synd_x.extend([x0, x1, None])
            synd_y.extend([y0, y1, None])
        else:
            normal_x.extend([x0, x1, None])
            normal_y.extend([y0, y1, None])

    traces = [
        go.Scatter(
            x=normal_x,
            y=normal_y,
            mode="lines",
            line=dict(width=1.4, color="#335c85"),
            hoverinfo="none",
            name="Case-IoC Link",
        ),
        go.Scatter(
            x=synd_x,
            y=synd_y,
            mode="lines",
            line=dict(width=3.2, color="#f59e0b"),
            hoverinfo="none",
            name="Syndicate Overlap Link",
        ),
    ]

    # Case nodes
    case_color_map = {
        "CRITICAL": "#ef4444",
        "HIGH": "#f97316",
        "MEDIUM": "#eab308",
        "LOW": "#047857",
    }
    cx, cy, ctext, chover, ccolor, csize = [], [], [], [], [], []
    for nid, attrs in G.nodes(data=True):
        if attrs.get("node_type") != "CASE":
            continue
        x, y = pos[nid]
        cx.append(x)
        cy.append(y)
        lvl = attrs.get("risk_level", "LOW")
        ctext.append(f"{attrs.get('label')}<br>({lvl} {attrs.get('risk_score')})")
        chover.append(
            f"<b>CASE:</b> {nid[:13]}...<br>"
            f"<b>Platform:</b> {attrs.get('platform')}<br>"
            f"<b>Scam Type:</b> {attrs.get('scam_type')}<br>"
            f"<b>Language:</b> {attrs.get('language')}<br>"
            f"<b>Risk:</b> {attrs.get('risk_score')}/100 ({lvl})<br>"
            f"<b>Syndicate Linked:</b> {'YES' if attrs.get('is_syndicate_link') else 'No'}"
        )
        ccolor.append(case_color_map.get(lvl, "#60a5fa"))
        csize.append(28 + min(G.degree(nid) * 3, 18))

    if cx:
        traces.append(
            go.Scatter(
                x=cx,
                y=cy,
                mode="markers+text",
                text=ctext,
                textposition="top center",
                textfont=dict(size=10, color="#f8fafc"),
                hovertemplate="%{customdata}<extra></extra>",
                customdata=chover,
                marker=dict(
                    symbol="square",
                    size=csize,
                    color=ccolor,
                    line=dict(width=2, color="#f8fafc"),
                ),
                name="Case Node",
            )
        )

    # Regular IoC nodes & shared syndicate IoC nodes
    rx, ry, rtext, rhover = [], [], [], []
    sx, sy, stext, shover = [], [], [], []
    for nid, attrs in G.nodes(data=True):
        if attrs.get("node_type") != "IOC":
            continue
        x, y = pos[nid]
        short_val = str(attrs.get("value", ""))
        if len(short_val) > 22:
            short_val = short_val[:20] + "…"
        hover = (
            f"<b>{attrs.get('ioc_type')}</b><br>"
            f"Value: {attrs.get('value')}<br>"
            f"Linked Cases: {attrs.get('case_count', 1)}"
        )
        if attrs.get("is_syndicate_link"):
            sx.append(x)
            sy.append(y)
            stext.append(f"⚠ {attrs.get('ioc_type')}: {short_val}")
            shover.append("<b>★ SYNDICATE CONNECTOR ★</b><br>" + hover)
        else:
            rx.append(x)
            ry.append(y)
            rtext.append(f"{attrs.get('ioc_type')}: {short_val}")
            rhover.append(hover)

    if rx:
        traces.append(
            go.Scatter(
                x=rx,
                y=ry,
                mode="markers+text",
                text=rtext,
                textposition="bottom center",
                textfont=dict(size=9, color="#334155"),
                hovertemplate="%{customdata}<extra></extra>",
                customdata=rhover,
                marker=dict(
                    symbol="circle",
                    size=16,
                    color="#0284c7",
                    line=dict(width=1.5, color="#ffffff"),
                ),
                name="Extracted IoC",
            )
        )

    if sx:
        traces.append(
            go.Scatter(
                x=sx,
                y=sy,
                mode="markers+text",
                text=stext,
                textposition="bottom center",
                textfont=dict(size=10, color="#92400e"),
                hovertemplate="%{customdata}<extra></extra>",
                customdata=shover,
                marker=dict(
                    symbol="diamond",
                    size=28,
                    color="#f59e0b",
                    line=dict(width=2.5, color="#fef3c7"),
                ),
                name="Shared Syndicate IoC",
            )
        )

    fig = go.Figure(data=traces)
    fig.update_layout(
        paper_bgcolor="#ffffff",
        plot_bgcolor="#f8fafc",
        font=dict(color="#0f172a"),
        height=540,
        margin=dict(l=16, r=16, t=24, b=16),
        showlegend=True,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.01,
            xanchor="left",
            x=0,
            bgcolor="rgba(255,255,255,0.95)",
            bordercolor="#cbd5e1",
            borderwidth=1,
        ),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        hovermode="closest",
    )
    return fig


# --- Dual Login Gate (Chief: Full Access | Police: Case Details Only) ---
if not st.session_state.get("authenticated", False):
    render_login_page()
    st.stop()

auth_role = st.session_state.get("auth_role", "police")
is_chief = auth_role == "chief"
ui_lang = st.session_state.get("ui_language", "English")
t_ui = get_t(ui_lang)

# --- Sidebar: Authenticated Profile, Language & System Status ---
with st.sidebar:
    st.markdown(
        f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:4px;'>"
        f"{cyber_crest_svg(40)}"
        f"<div><div style='font-weight:800;font-size:1.05rem;color:#0f172a;line-height:1.1;'>SentinelTrap AI</div>"
        f"<div style='font-size:0.72rem;color:#1e40af;'>TN Cyber Crime Wing · 2027</div></div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.divider()

    role_badge_html = (
        f"<span class='badge badge-MEDIUM'>{html.escape(t_ui['chief_badge'])}</span>"
        if is_chief
        else f"<span class='badge badge-LOW'>{html.escape(t_ui['police_badge'])}</span>"
    )
    officer_name = st.session_state.get(
        "auth_display_name", os.getenv("DEFAULT_OFFICER_NAME", "Inspector K. Aravind")
    )
    st.markdown(
        f"<div class='panel-box'>"
        f"<div style='font-size:0.75rem;color:#475569;'>{html.escape(t_ui['signed_in_as'])}</div>"
        f"<div style='font-weight:700;color:#0f172a;margin:2px 0 6px;'>{html.escape(officer_name)}</div>"
        f"{role_badge_html}"
        f"</div>",
        unsafe_allow_html=True,
    )

    lang_keys = list(LANGUAGE_OPTIONS.keys())
    side_lang = st.selectbox(
        "🌐 Language / மொழி / भाषा",
        options=lang_keys,
        format_func=lambda k: LANGUAGE_OPTIONS[k],
        index=lang_keys.index(ui_lang) if ui_lang in lang_keys else 0,
        key="sidebar_lang_select",
    )
    if side_lang != ui_lang:
        st.session_state["ui_language"] = side_lang
        st.rerun()

    if st.button("🏠 View Home / Features", use_container_width=True, key="sidebar_home_btn"):
        for k in ("authenticated", "auth_role", "auth_user", "auth_display_name"):
            st.session_state.pop(k, None)
        st.session_state["portal_view"] = "home"
        st.rerun()
    if st.button(f"🚪 {t_ui['logout_btn']}", use_container_width=True):
        for k in ("authenticated", "auth_role", "auth_user", "auth_display_name"):
            st.session_state.pop(k, None)
        st.session_state["portal_view"] = "home"
        st.rerun()

    can_write = is_chief

    st.divider()
    st.markdown("#### 🔒 Sovereign Local Status")
    backend_online = False
    health_data: dict[str, Any] = {}
    try:
        health_data = api_get("/api/health", timeout=8.0)
        backend_online = health_data.get("status") == "ok"
    except Exception:
        backend_online = False

    if backend_online:
        st.success("FastAPI Backend: **ONLINE**")
        st.caption(f"Linked API: `{BACKEND_URL}`")
        ollama_info = health_data.get("ollama", {})
        if ollama_info.get("online"):
            st.success(f"Ollama LLM: **LIVE** (`{ollama_info.get('configured_model')}`)")
        else:
            st.warning("Ollama LLM: **OFFLINE** (Smart Demo Fallback Active)")
        st.caption(f"Local Mode: **100% Air-Gapped**")
        try:
            arc_info = api_get("/api/archive/status", timeout=4.0)
            st.caption(
                f"Disk Archive: **{arc_info['archived_case_folders']}/{arc_info['total_cases']}** case folders synced"
            )
        except Exception:
            pass
    else:
        st.error(f"Backend Offline at `{BACKEND_URL}`")
        st.caption("Start with `run_all.bat` or `uvicorn backend.main:app --port 8000`")

    if is_chief:
        st.divider()
        st.markdown("#### ⚡ Demo Controls (Synthetic Data)")
        if backend_online:
            col_a, col_b = st.columns(2)
            if col_a.button("Seed Demo", use_container_width=True, help="Load synthetic multi-lingual cases"):
                res = api_post("/api/demo/seed", params={"reset": False})
                if res.get("skipped"):
                    st.info(f"Already has {res.get('existing_cases')} cases.")
                else:
                    st.success(f"Seeded {res.get('seeded')} cases!")
                    st.rerun()
            if col_b.button("Reset Demo", use_container_width=True, help="Clear and re-seed synthetic dataset"):
                res = api_post("/api/demo/seed", params={"reset": True})
                st.session_state["sim_case_id"] = None
                st.session_state["sim_script_idx"] = 0
                st.session_state["sim_history"] = []
                st.success(f"Reset! {res.get('seeded')} cases loaded.")
                st.rerun()

# --- Official-Style Prototype Classification & Helpline Ribbon ---
st.markdown(TN_CYBER_TOP_RIBBON_HTML, unsafe_allow_html=True)

# Fetch live KPIs early so the header alert status reflects real triage data
_header_kpis: dict[str, Any] = {}
if backend_online:
    try:
        _cases_preload = api_get("/api/cases", timeout=6.0)
        _header_kpis = _cases_preload.get("kpis", {})
    except Exception:
        _cases_preload = {"cases": [], "kpis": {}}
else:
    _cases_preload = {"cases": [], "kpis": {}}

_ist_now = datetime.now(timezone(timedelta(hours=5, minutes=30))).strftime("%d %b %Y · %H:%M IST")
_crit_n = int(_header_kpis.get("critical_threats", 0))
if _crit_n >= 2:
    _alert_txt, _alert_cls = "ALERT: CRITICAL", "badge-CRITICAL"
elif _crit_n == 1:
    _alert_txt, _alert_cls = "ALERT: ELEVATED", "badge-HIGH"
else:
    _alert_txt, _alert_cls = "ALERT: GUARDED", "badge-OK"

# --- Command Header Banner ---
st.markdown(
    f"""
    <div class="cmd-header" style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:14px;">
        <div style="display:flex;align-items:center;gap:16px;">
            {cyber_crest_svg(60)}
            <div>
                <h1>SentinelTrap AI — Tamil Nadu Cyber Security Command</h1>
                <p>Cyber Crime Wing Prototype &middot; Agentic Interactive Honeypot &middot; BNS 2023 &middot; BSA 2023 Sec. 63 &middot; IT Act 2000</p>
            </div>
        </div>
        <div style="text-align:right;">
            <span class="badge {_alert_cls}" style="font-size:0.75rem;padding:4px 12px;">{_alert_txt}</span>
            <div style="font-family:ui-monospace,Consolas,monospace;font-size:0.76rem;color:#334155;margin-top:6px;">{_ist_now}</div>
            <div style="font-size:0.7rem;color:#1e40af;font-weight:600;">100% Local Sovereign Mode</div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not backend_online:
    st.stop()

# Fetch live data for dashboard (Chief fetches full intel; Police fetches cases only)
cases_payload = _cases_preload
cases_list: list[dict[str, Any]] = cases_payload.get("cases", [])
kpis: dict[str, Any] = cases_payload.get("kpis", {})

if is_chief:
    scenarios_payload = api_get("/api/scenarios")
    scenarios: list[dict[str, Any]] = scenarios_payload.get("scenarios", [])
    graph_data = api_get("/api/graph")
    tab_triage, tab_sim, tab_graph, tab_case, tab_api, tab_bots = st.tabs(
        [
            "📊 Command Triage View",
            "💬 Live Simulator (Demo Mode)",
            "🕸️ Syndicate Graph & Cross-Case Links",
            "📁 Case File & HITL Verification",
            "🔌 API Explorer (Local REST)",
            "🤖 Social Media Bots",
        ]
    )
else:
    scenarios = []
    graph_data = {}
    st.info(f"👮 {t_ui['police_banner']}")
    tab_triage = tab_sim = tab_graph = tab_api = tab_bots = None
    tab_case = st.container()

# ==============================================================================
# TAB 1: COMMAND TRIAGE VIEW
# ==============================================================================
if is_chief:
    with tab_triage:
        k1, k2, k3, k4 = st.columns(4)
        k1.markdown(
            kpi_card("Active Cases", kpis.get("active_cases", 0), f"{kpis.get('total_cases', 0)} total tracked", "#0369a1"),
            unsafe_allow_html=True,
        )
        k2.markdown(
            kpi_card("Critical Threats", kpis.get("critical_threats", 0), "Risk Score 85–100", "#dc2626"),
            unsafe_allow_html=True,
        )
        k3.markdown(
            kpi_card("Total IoCs Extracted", kpis.get("total_iocs_extracted", 0), "UPI / Bank / Phone / URL / Crypto", "#047857"),
            unsafe_allow_html=True,
        )
        k4.markdown(
            kpi_card(
                "Repeat Syndicate Links",
                kpis.get("repeat_syndicate_links", 0),
                f"{kpis.get('syndicate_clusters', 0)} syndicate cluster(s)",
                "#b45309",
            ),
            unsafe_allow_html=True,
        )

        st.markdown("### Sorted Case Triage Queue (Risk Score DESC)")
        if not cases_list:
            st.info("No cases found yet. Click **Seed Demo** in the sidebar or launch a conversation in the **Live Simulator** tab.")
        else:
            table_rows = []
            for c in cases_list:
                legal_codes = ", ".join(s.get("section_code", "") for s in c.get("legal_sections", [])) or "—"
                table_rows.append(
                    {
                        "Case ID": c["case_id"][:8],
                        "Full ID": c["case_id"],
                        "Risk": c["risk_score"],
                        "Level": c["risk_level"],
                        "Platform": c["platform"],
                        "Language": c["language_detected"],
                        "Scam Type": c["scam_type"],
                        "Persona": c["persona_used"],
                        "IoCs": c.get("ioc_count", 0),
                        "Legal Sections": legal_codes,
                        "Status": c["status"],
                        "HITL Verified": "YES" if c["hitl_verified"] else "Pending",
                        "Kill-Switch": "HALTED" if c["kill_switch"] else "Armed",
                    }
                )
            df = pd.DataFrame(table_rows)
            st.dataframe(
                df.drop(columns=["Full ID"]),
                use_container_width=True,
                hide_index=True,
                column_config={
                    "Risk": st.column_config.ProgressColumn(
                        "Risk (1–100)",
                        min_value=0,
                        max_value=100,
                        format="%d",
                    )
                },
            )

            ch1, ch2 = st.columns(2)
            with ch1:
                lvl_counts = df["Level"].value_counts().reindex(["CRITICAL", "HIGH", "MEDIUM", "LOW"], fill_value=0).reset_index()
                lvl_counts.columns = ["Level", "Count"]
                fig_lvl = px.bar(
                    lvl_counts,
                    x="Level",
                    y="Count",
                    color="Level",
                    color_discrete_map={
                        "CRITICAL": "#ef4444",
                        "HIGH": "#f97316",
                        "MEDIUM": "#eab308",
                        "LOW": "#047857",
                    },
                    title="Cases by Triage Severity Tier",
                )
                fig_lvl.update_layout(
                    paper_bgcolor="#ffffff",
                    plot_bgcolor="#f8fafc",
                    font=dict(color="#0f172a"),
                    height=300,
                    showlegend=False,
                )
                st.plotly_chart(fig_lvl, use_container_width=True)

            with ch2:
                lang_counts = df["Language"].value_counts().reset_index()
                lang_counts.columns = ["Language", "Count"]
                fig_lang = px.pie(
                    lang_counts,
                    names="Language",
                    values="Count",
                    hole=0.45,
                    title="Multilingual Threat Distribution",
                    color_discrete_sequence=["#1e40af", "#d97706", "#059669", "#7c3aed", "#e11d48"],
                )
                fig_lang.update_layout(
                    paper_bgcolor="#ffffff",
                    font=dict(color="#0f172a"),
                    height=300,
                )
                st.plotly_chart(fig_lang, use_container_width=True)

            # TN Cyber Crime Wing SOP & Regional Reference Matrix
            st.divider()
            st.markdown("#### 🛡️ Tamil Nadu Cyber Security — Rapid Response SOP & Regional Units (Reference)")
            sop_cols = st.columns(4)
            sop_steps = [
                ("01 · PRESERVE", "SHA-256 hash & chain every message under BSA 2023 Sec. 63.", "#0284c7"),
                ("02 · FREEZE (1930)", "Escalate live UPI / Bank / IFSC IoCs to NCRP 1930 desk.", "#d97706"),
                ("03 · CORRELATE", "Link repeat mules across platforms via NetworkX graph.", "#7c3aed"),
                ("04 · CHARGE & FILE", "HITL officer approves BNS 318(4)/319(2)/IT 66D & exports PDF.", "#059669"),
            ]
            for col, (st_title, st_desc, st_color) in zip(sop_cols, sop_steps):
                col.markdown(
                    f"<div class='panel-box' style='border-top:3px solid {st_color};min-height:92px;'>"
                    f"<div style='font-size:0.74rem;font-weight:800;color:{st_color};letter-spacing:0.6px;'>{st_title}</div>"
                    f"<div style='font-size:0.8rem;color:#334155;margin-top:4px;'>{st_desc}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

            zone_cols = st.columns(3)
            tn_zones = [
                ("Chennai HQ (CCW)", "State Nodal Cyber Cell · Financial & Digital Arrest Desk", "Helpline: 1930"),
                ("Coimbatore Zone", "Western Region · Investment & Crypto Task Scams", "Helpline: 1930"),
                ("Madurai Zone", "Southern Region · Part-Time Job & UPI Mule Desk", "Helpline: 1930"),
                ("Tiruchirappalli Zone", "Central Region · KYC / OTP & Phishing Links", "Helpline: 1930"),
                ("Salem Zone", "North-West Region · WhatsApp / Telegram Impersonation", "Helpline: 1930"),
                ("Tirunelveli Zone", "Deep South Region · Cross-Border VoIP & SIM Fraud", "Helpline: 1930"),
            ]
            for zi, (z_name, z_focus, z_help) in enumerate(tn_zones):
                with zone_cols[zi % 3]:
                    st.markdown(
                        f"<div class='panel-box' style='border-left:3px solid #1e40af;padding:10px 13px;'>"
                        f"<strong style='color:#0f172a;font-size:0.86rem;'>{z_name}</strong><br/>"
                        f"<span style='font-size:0.76rem;color:#475569;'>{z_focus}</span><br/>"
                        f"<span style='font-size:0.72rem;color:#1e40af;font-weight:600;'>{z_help} &middot; Ref: cybercrime.gov.in</span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

# ==============================================================================
# TAB 2: LIVE SIMULATOR (DEMO MODE)
# ==============================================================================
if is_chief:
    with tab_sim:
        st.markdown("### Side-by-Side Interactive Honeypot Simulator")
        st.caption("Select a synthetic Tamil / Tanglish / Hinglish / Hindi / English scam script or send custom messages.")

        st.session_state.setdefault("sim_case_id", None)
        st.session_state.setdefault("sim_history", [])
        st.session_state.setdefault("sim_last_result", None)
        st.session_state.setdefault("sim_script_idx", 0)
        st.session_state.setdefault("sim_selected_id", scenarios[0]["id"] if scenarios else "")

        scenario_map = {s["id"]: s for s in scenarios}
        scenario_labels = {s["id"]: f"[{s['language']}] {s['title']} ({s['platform']})" for s in scenarios}

        ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([2.2, 1.0, 1.0, 0.9])
        chosen_id = ctrl1.selectbox(
            "Preset Synthetic Scam Script",
            options=list(scenario_map.keys()),
            format_func=lambda sid: scenario_labels.get(sid, sid),
            index=list(scenario_map.keys()).index(st.session_state["sim_selected_id"])
            if st.session_state["sim_selected_id"] in scenario_map
            else 0,
        )
        if chosen_id != st.session_state["sim_selected_id"]:
            st.session_state["sim_selected_id"] = chosen_id
            st.session_state["sim_script_idx"] = 0

        chosen_scenario = scenario_map.get(chosen_id, {})
        _all_platforms = [
            "Simulator",
            "Telegram",
            "WhatsApp",
            "Instagram",
            "Facebook Messenger",
            "Discord",
            "X (Twitter)",
            "SMS",
        ]
        _default_plat = chosen_scenario.get("platform", "Simulator")
        sim_platform = ctrl2.selectbox(
            "Platform",
            _all_platforms,
            index=_all_platforms.index(_default_plat) if _default_plat in _all_platforms else 0,
        )
        sim_persona = ctrl3.selectbox("Persona Mode", ["Auto", "job_seeker", "retail_investor", "cautious_citizen"], index=0)
        if ctrl4.button("🔄 New Case", use_container_width=True):
            st.session_state["sim_case_id"] = None
            st.session_state["sim_history"] = []
            st.session_state["sim_last_result"] = None
            st.session_state["sim_script_idx"] = 0
            st.rerun()

        if chosen_scenario:
            st.caption(f"Scenario note: {chosen_scenario.get('description', '')}")

        left_col, right_col = st.columns([1.25, 1.0])

        with left_col:
            st.markdown("#### Live Conversation Transcript")
            chat_box = st.container(height=360, border=True)
            with chat_box:
                if not st.session_state["sim_history"]:
                    st.info("Send a scammer message below or click **Send Next Script Turn** to watch SentinelTrap AI engage in real time.")
                else:
                    for entry in st.session_state["sim_history"]:
                        sender = entry["sender"]
                        css_cls = "chat-scammer" if sender == "SCAMMER" else "chat-honeypot"
                        label = "🚨 SCAMMER" if sender == "SCAMMER" else "🤖 SENTINELTRAP HONEYPOT"
                        st.markdown(
                            f"<div class='chat-bubble {css_cls}'>"
                            f"<strong>{label}</strong><br/>{html.escape(entry['content'])}"
                            f"<div class='hash-line'>SHA-256: {html.escape(entry.get('sha256_hash', 'N/A'))}</div>"
                            f"</div>",
                            unsafe_allow_html=True,
                        )

            script_msgs = chosen_scenario.get("messages", [])
            idx = st.session_state["sim_script_idx"]
            b1, b2 = st.columns(2)

            def _send_turn(msg_text: str) -> None:
                payload = {
                    "message": msg_text,
                    "case_id": st.session_state["sim_case_id"],
                    "platform": sim_platform,
                    "persona": "" if sim_persona == "Auto" else sim_persona,
                    "use_llm_fallback": True,
                }
                res = api_post("/api/chat/simulate", payload=payload)
                st.session_state["sim_case_id"] = res["case_id"]
                st.session_state["sim_last_result"] = res
                st.session_state["sim_history"].append(res["scammer_message"])
                if res.get("honeypot_message"):
                    st.session_state["sim_history"].append(res["honeypot_message"])

            if b1.button(
                f"▶ Send Next Script Turn ({min(idx + 1, len(script_msgs))}/{len(script_msgs)})",
                disabled=idx >= len(script_msgs),
                use_container_width=True,
                type="primary",
            ):
                _send_turn(script_msgs[idx])
                st.session_state["sim_script_idx"] = idx + 1
                st.rerun()

            if b2.button(
                "⏩ Run Full Script",
                disabled=idx >= len(script_msgs),
                use_container_width=True,
            ):
                for step_msg in script_msgs[idx:]:
                    _send_turn(step_msg)
                st.session_state["sim_script_idx"] = len(script_msgs)
                st.rerun()

            with st.form("custom_scammer_form", clear_on_submit=True):
                custom_msg = st.text_area(
                    "Or type a custom scammer message (English / Tamil / Tanglish / Hindi / Hinglish):",
                    height=80,
                    placeholder="e.g., Bro immediate 500rs deposit pannunga: fraud.demo@ybl illa https://bit.ly/demo-win",
                )
                send_custom = st.form_submit_button("Send Custom Scammer Message", use_container_width=True)
                if send_custom and custom_msg.strip():
                    _send_turn(custom_msg.strip())
                    st.rerun()

        with right_col:
            st.markdown("#### Real-Time Forensic & Intelligence Telemetry")
            last = st.session_state.get("sim_last_result")
            if not last:
                st.info("Telemetry will update automatically after the first message.")
            else:
                lvl = last.get("risk_level", "LOW")
                score = last.get("risk_score", 1)
                st.markdown(
                    f"<div class='panel-box'>"
                    f"<strong>Active Case:</strong> <code>{last['case_id'][:13]}...</code> &nbsp; {severity_badge(lvl)}<br/>"
                    f"<strong>Risk Score:</strong> <span style='font-size:1.35rem;font-weight:700;'>{score}/100</span> &nbsp;|&nbsp; "
                    f"<strong>Status:</strong> <code>{last['status']}</code><br/>"
                    f"<strong>Language:</strong> {html.escape(last['language_detected'])} &nbsp;|&nbsp; "
                    f"<strong>Scam Type:</strong> <code>{html.escape(last['scam_type'])}</code><br/>"
                    f"<strong>Persona:</strong> <code>{html.escape(last['persona_used'])}</code> &nbsp;|&nbsp; "
                    f"<strong>Engine:</strong> <code>{html.escape(last['engine_mode'])}</code>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

                breakdown = last.get("risk_breakdown", {})
                if breakdown.get("formula"):
                    st.caption(f"Score Formula: `{breakdown['formula']}`")

                if last.get("syndicate_links"):
                    vals = sorted({f"{l['ioc_type']}={l['value']}" for l in last["syndicate_links"]})
                    st.error(f"⚠ **SYNDICATE CORRELATION ALERT** (+20 pts): Shared IoC(s) across cases → {', '.join(vals)}")

                st.markdown("**Extracted IoCs (Live)**")
                iocs = last.get("all_iocs", [])
                if iocs:
                    st.dataframe(
                        pd.DataFrame(
                            [
                                {
                                    "Type": i["ioc_type"],
                                    "Value": i["value"],
                                    "Conf": f"{i['confidence']:.2f}",
                                }
                                for i in iocs
                            ]
                        ),
                        hide_index=True,
                        use_container_width=True,
                    )
                else:
                    st.caption("No IoCs extracted yet — honeypot is steering conversation to elicit payment/contact details.")

                st.markdown("**Auto-Mapped Legal Sections**")
                for sec in last.get("legal_sections", []):
                    st.markdown(
                        f"- **{sec['section_code']}** — {sec['title']} *(Legacy: {sec.get('ipc_equivalent', 'N/A')})*"
                    )

                if last.get("kill_switch"):
                    st.warning("🛑 Kill-Switch is ACTIVE for this case. Autonomous replies are halted.")

# ==============================================================================
# TAB 3: SYNDICATE GRAPH & CROSS-CASE LINKS
# ==============================================================================
if is_chief:
    with tab_graph:
        st.markdown("### Cross-Case Entity Correlation & Organized Syndicate Graph")
        st.caption("NetworkX graph linking Case nodes (squares) with extracted IoCs (circles). Amber diamonds highlight repeated money-mule UPIs, phone numbers, or phishing links across multiple cases.")

        summary = graph_data.get("summary", {})
        g1, g2, g3, g4 = st.columns(4)
        g1.markdown(kpi_card("Total Nodes", summary.get("total_nodes", 0), "Cases + IoCs"), unsafe_allow_html=True)
        g2.markdown(kpi_card("Total Links", summary.get("total_edges", 0), "Case↔IoC edges"), unsafe_allow_html=True)
        g3.markdown(kpi_card("Shared IoCs", summary.get("total_shared_iocs", 0), "Degree ≥ 2 connectors", "#b45309"), unsafe_allow_html=True)
        g4.markdown(kpi_card("Syndicate Clusters", summary.get("syndicate_clusters_count", 0), "Multi-case rings", "#dc2626"), unsafe_allow_html=True)

        fig_graph = build_plotly_graph(graph_data)
        st.plotly_chart(fig_graph, use_container_width=True)

        sc1, sc2 = st.columns(2)
        with sc1:
            st.markdown("#### Repeated Syndicate IoCs")
            shared_iocs = graph_data.get("shared_iocs", [])
            if shared_iocs:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "IoC Type": s["ioc_type"],
                                "Value": s["value"],
                                "Cases Linked": s["case_count"],
                                "Case IDs": ", ".join(cid[:8] for cid in s["linked_cases"]),
                            }
                            for s in shared_iocs
                        ]
                    ),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.info("No overlapping IoCs detected across multiple cases yet. Seed demo data or simulate two cases with the same UPI/phone.")

        with sc2:
            st.markdown("#### Detected Syndicate Clusters")
            clusters = graph_data.get("syndicate_clusters", [])
            if clusters:
                for cl in clusters:
                    st.markdown(
                        f"<div class='panel-box'>"
                        f"<strong>{cl['cluster_id']}</strong> &middot; {cl['case_count']} Linked Cases<br/>"
                        f"<strong>Cases:</strong> {', '.join(c[:8] for c in cl['case_ids'])}<br/>"
                        f"<strong>Shared IoCs:</strong> <code>{', '.join(cl['shared_iocs'])}</code>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )
            else:
                st.info("No multi-case syndicate clusters detected yet.")

# ==============================================================================
# TAB 4: CASE FILE & HITL VERIFICATION
# ==============================================================================
with tab_case:
    st.markdown("### Case File, Forensic Integrity & HITL Officer Review")
    if not cases_list:
        st.info("No cases available yet. Seed demo data or run the Live Simulator first.")
    else:
        case_options = {
            c["case_id"]: f"[{c['risk_level']} {c['risk_score']}] {c['case_id'][:8]} — {c['platform']} | {c['language_detected']} | {c['scam_type']} ({c['status']})"
            for c in cases_list
        }
        selected_cid = st.selectbox(
            "Select Investigation Case",
            options=list(case_options.keys()),
            format_func=lambda k: case_options[k],
        )

        detail = api_get(f"/api/cases/{selected_cid}")
        checks = detail.get("integrity_checks", {})
        msg_ok = checks.get("message_hashes", {}).get("valid", False)
        chain_ok = checks.get("audit_hash_chain", {}).get("valid", False)

        # Case Overview Header + Kill-Switch
        top_l, top_r = st.columns([2.2, 1.0])
        with top_l:
            ks_badge = "<span class='badge badge-KILL'>KILL-SWITCH ACTIVE</span>" if detail["kill_switch"] else "<span class='badge badge-OK'>AUTONOMOUS ARMED</span>"
            ver_badge = "<span class='badge badge-OK'>HITL VERIFIED</span>" if detail["hitl_verified"] else "<span class='badge badge-MEDIUM'>HITL PENDING</span>"
            st.markdown(
                f"<div class='panel-box'>"
                f"<strong>Case ID:</strong> <code>{detail['case_id']}</code> &nbsp; {severity_badge(detail['risk_level'])} &nbsp; {ks_badge} &nbsp; {ver_badge}<br/>"
                f"<strong>Platform:</strong> {detail['platform']} &nbsp;|&nbsp; <strong>Language:</strong> {detail['language_detected']} &nbsp;|&nbsp; "
                f"<strong>Persona:</strong> <code>{detail['persona_used']}</code> &nbsp;|&nbsp; <strong>Scam Type:</strong> <code>{detail['scam_type']}</code><br/>"
                f"<strong>Risk Score:</strong> <strong>{detail['risk_score']}/100</strong> &nbsp;|&nbsp; <strong>Status:</strong> <code>{detail['status']}</code><br/>"
                f"<strong>BSA 2023 Sec. 63 Integrity:</strong> Message Hashes: <code>{'PASS' if msg_ok else 'FAIL'}</code> &nbsp;|&nbsp; "
                f"Audit Hash Chain: <code>{'PASS' if chain_ok else 'FAIL'}</code>"
                f"</div>",
                unsafe_allow_html=True,
            )

        with top_r:
            st.markdown("##### Emergency Engagement Control")
            if detail["kill_switch"]:
                if st.button("▶ Resume Autonomous Agent", disabled=not can_write, use_container_width=True):
                    api_post(
                        f"/api/cases/{selected_cid}/kill",
                        payload={"officer_name": officer_name, "reason": "Officer resumed engagement", "active": False},
                    )
                    st.success("Kill-Switch released.")
                    st.rerun()
            else:
                if st.button("🛑 TRIGGER KILL-SWITCH", disabled=not can_write, type="primary", use_container_width=True):
                    api_post(
                        f"/api/cases/{selected_cid}/kill",
                        payload={"officer_name": officer_name, "reason": "Immediate officer halt via Command Center", "active": True},
                    )
                    st.warning("Kill-Switch ACTIVATED. Autonomous replies halted.")
                    st.rerun()
            if not can_write:
                st.caption("Police view: Case Details only (Chief Officer login required for Kill-Switch & HITL edits).")

        # Transcript & IoCs
        f1, f2 = st.columns([1.3, 1.0])
        with f1:
            st.markdown("#### Verified Transcript (with SHA-256 Evidence Hashes)")
            for idx, m in enumerate(detail.get("messages", []), start=1):
                css_cls = "chat-scammer" if m["sender"] == "SCAMMER" else "chat-honeypot"
                st.markdown(
                    f"<div class='chat-bubble {css_cls}'>"
                    f"<strong>Turn {idx} &middot; {m['sender']}</strong> &nbsp;<span style='font-size:0.75rem;color:#475569;'>{m['timestamp']}</span><br/>"
                    f"{html.escape(m['content'])}"
                    f"<div class='hash-line'>SHA-256: {m['sha256_hash']}</div>"
                    f"</div>",
                    unsafe_allow_html=True,
                )

        with f2:
            st.markdown("#### Extracted IoCs")
            if detail.get("iocs"):
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Type": i["ioc_type"],
                                "Value": i["value"],
                                "Confidence": f"{i['confidence']:.2f}",
                            }
                            for i in detail["iocs"]
                        ]
                    ),
                    hide_index=True,
                    use_container_width=True,
                )
            else:
                st.caption("No IoCs extracted.")

            if detail.get("syndicate_links"):
                st.markdown("#### Cross-Case Syndicate Matches")
                for lk in detail["syndicate_links"]:
                    st.warning(
                        f"Shared **{lk['ioc_type']}** `{lk['value']}` ↔ Case `{lk['linked_case_id'][:8]}` ({lk['linked_platform']} / {lk['linked_risk_level']})"
                    )

            # HITL Legal Review Form
            st.markdown("#### Human-in-the-Loop Legal Section Review")
            catalog = api_get("/api/legal-catalog").get("sections", [])
            all_codes = [s["section_code"] for s in catalog]
            code_labels = {
                s["section_code"]: f"{s['section_code']} — {s['title']} (Legacy: {s.get('ipc_equivalent', 'N/A')})"
                for s in catalog
            }
            currently_selected = [
                s["section_code"] for s in detail.get("legal_sections", []) if s.get("section_code") in all_codes
            ]

            with st.form(f"hitl_form_{selected_cid}"):
                picked_codes = st.multiselect(
                    "Applicable BNS 2023 / IT Act Sections",
                    options=all_codes,
                    default=currently_selected,
                    format_func=lambda c: code_labels.get(c, c),
                    disabled=not can_write,
                )
                target_status = st.selectbox(
                    "Case Disposition Status",
                    ["REVIEWED", "ESCALATED", "FLAGGED"],
                    index=0 if detail["status"] not in ("ESCALATED", "FLAGGED") else ["REVIEWED", "ESCALATED", "FLAGGED"].index(detail["status"]),
                    disabled=not can_write,
                )
                notes = st.text_area(
                    "Investigating Officer Notes",
                    value=detail.get("officer_notes", ""),
                    placeholder="Record corroboration notes, bank freeze request reference (1930 / NCRP), etc.",
                    disabled=not can_write,
                )
                approve_btn = st.form_submit_button(
                    "✅ Approve & HITL Verify Case",
                    disabled=not can_write,
                    use_container_width=True,
                )
                if approve_btn:
                    api_post(
                        f"/api/cases/{selected_cid}/hitl-verify",
                        payload={
                            "officer_name": officer_name,
                            "legal_section_codes": picked_codes,
                            "officer_notes": notes,
                            "status": target_status,
                        },
                    )
                    st.success(f"Case verified by {officer_name} ({target_status}).")
                    st.rerun()

        # Court-Ready Separate Dossier Downloads (PDF / HTML / Markdown / JSON)
        st.divider()
        st.markdown("#### 📄 Download Selected Case File Separately (BSA 2023 Section 63)")
        short_id = selected_cid[:8]
        ver_tok = f"{detail.get('updated_at', '')}:{len(detail.get('audit_logs', []))}"

        @st.cache_data(show_spinner=False)
        def _fetch_case_export(cid: str, fmt: str, _version: str) -> bytes:
            return api_get_raw(f"/api/cases/{cid}/export", params={"format": fmt, "log_audit": "false"})

        ex_pdf, ex_html, ex_md, ex_json = st.columns(4)
        ex_pdf.download_button(
            "📕 Download PDF",
            data=_fetch_case_export(selected_cid, "pdf", ver_tok),
            file_name=f"sentineltrap_case_{short_id}.pdf",
            mime="application/pdf",
            type="primary",
            use_container_width=True,
            key=f"dl_sel_pdf_{selected_cid}",
        )
        ex_html.download_button(
            "🌐 Download HTML",
            data=_fetch_case_export(selected_cid, "html", ver_tok),
            file_name=f"sentineltrap_case_{short_id}.html",
            mime="text/html",
            use_container_width=True,
            key=f"dl_sel_html_{selected_cid}",
        )
        ex_md.download_button(
            "📝 Download Markdown",
            data=_fetch_case_export(selected_cid, "markdown", ver_tok),
            file_name=f"sentineltrap_case_{short_id}.md",
            mime="text/markdown",
            use_container_width=True,
            key=f"dl_sel_md_{selected_cid}",
        )
        ex_json.download_button(
            "📦 Download JSON",
            data=_fetch_case_export(selected_cid, "json", ver_tok),
            file_name=f"sentineltrap_case_{short_id}.json",
            mime="application/json",
            use_container_width=True,
            key=f"dl_sel_json_{selected_cid}",
        )

        if st.button(
            "🔐 Record Sealed PDF Export in Audit Chain",
            key=f"seal_log_{selected_cid}",
            use_container_width=True,
        ):
            api_get_raw(f"/api/cases/{selected_cid}/export", params={"format": "pdf", "log_audit": "true"})
            st.success(f"Case `{short_id}` PDF export sealed and logged in the tamper-evident audit chain.")
            st.rerun()

        # Separate Individual Read & Download for ALL Cases (One-Click per Case)
        with st.expander("📂 Read & Download All Cases Separately (Read File / PDF / HTML / JSON)", expanded=True):
            st.caption("Open any case file to read right here, or download it individually as a standalone court-ready PDF, HTML, or JSON dossier.")
            for c_item in cases_list:
                c_id = c_item["case_id"]
                c_short = c_id[:8]
                c_ver = f"{c_item.get('updated_at', '')}:{c_item.get('hitl_verified', False)}"
                dc_info, dc_read, dc_pdf, dc_html, dc_json = st.columns([2.8, 1.05, 0.9, 0.9, 0.9])
                dc_info.markdown(
                    f"**Case `{c_short}`** &nbsp; {severity_badge(c_item['risk_level'])} "
                    f"&nbsp; `{c_item['risk_score']}/100` &middot; {html.escape(c_item['platform'])} "
                    f"&middot; {html.escape(c_item['language_detected'])} &middot; `{html.escape(c_item['scam_type'])}`",
                    unsafe_allow_html=True,
                )
                is_reading_this = st.session_state.get("reader_case_id") == c_id
                if dc_read.button(
                    "📖 Reading..." if is_reading_this else "📖 Read File",
                    use_container_width=True,
                    type="primary" if is_reading_this else "secondary",
                    key=f"row_read_{c_id}",
                ):
                    st.session_state["reader_case_id"] = None if is_reading_this else c_id
                    st.rerun()
                dc_pdf.download_button(
                    "📕 PDF",
                    data=_fetch_case_export(c_id, "pdf", c_ver),
                    file_name=f"sentineltrap_case_{c_short}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key=f"row_pdf_{c_id}",
                )
                dc_html.download_button(
                    "🌐 HTML",
                    data=_fetch_case_export(c_id, "html", c_ver),
                    file_name=f"sentineltrap_case_{c_short}.html",
                    mime="text/html",
                    use_container_width=True,
                    key=f"row_html_{c_id}",
                )
                dc_json.download_button(
                    "📦 JSON",
                    data=_fetch_case_export(c_id, "json", c_ver),
                    file_name=f"sentineltrap_case_{c_short}.json",
                    mime="application/json",
                    use_container_width=True,
                    key=f"row_json_{c_id}",
                )

            # Inline Case File Reader panel
            reader_cid = st.session_state.get("reader_case_id")
            reader_item = next((c for c in cases_list if c["case_id"] == reader_cid), None)
            if reader_item:
                r_short = reader_item["case_id"][:8]
                r_ver = f"{reader_item.get('updated_at', '')}:{reader_item.get('hitl_verified', False)}"
                st.divider()
                rh1, rh2, rh3 = st.columns([2.6, 1.1, 0.9])
                rh1.markdown(f"#### 📖 Case File Reader — `{r_short}` ({reader_item['platform']} · {reader_item['language_detected']})")
                rh2.download_button(
                    "📕 Download This PDF",
                    data=_fetch_case_export(reader_item["case_id"], "pdf", r_ver),
                    file_name=f"sentineltrap_case_{r_short}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    key=f"reader_pdf_{reader_item['case_id']}",
                )
                if rh3.button("✖ Close", use_container_width=True, key="reader_close_btn"):
                    st.session_state["reader_case_id"] = None
                    st.rerun()

                read_mode = st.radio(
                    "Preview Format",
                    ["Formatted Dossier (HTML)", "Readable Report (Markdown)", "Structured Evidence (JSON)"],
                    horizontal=True,
                    key="reader_format_radio",
                )
                if read_mode == "Formatted Dossier (HTML)":
                    html_doc = _fetch_case_export(reader_item["case_id"], "html", r_ver).decode("utf-8")
                    components.html(html_doc, height=680, scrolling=True)
                elif read_mode == "Readable Report (Markdown)":
                    md_doc = _fetch_case_export(reader_item["case_id"], "markdown", r_ver).decode("utf-8")
                    with st.container(height=600, border=True):
                        st.markdown(md_doc)
                else:
                    json_doc = json.loads(_fetch_case_export(reader_item["case_id"], "json", r_ver).decode("utf-8"))
                    with st.container(height=600, border=True):
                        st.json(json_doc)

        with st.expander("🔐 Tamper-Evident Audit Log Hash Chain", expanded=False):
            audit_rows = [
                {
                    "Timestamp (UTC)": a["timestamp"],
                    "Actor": a["actor"],
                    "Action": a["action"],
                    "Prev Hash": f"{a['prev_hash'][:14]}…",
                    "Current Hash": f"{a['current_hash'][:14]}…",
                }
                for a in detail.get("audit_logs", [])
            ]
            st.dataframe(pd.DataFrame(audit_rows), hide_index=True, use_container_width=True)

        # Local Disk Auto-Archive Status Panel
        with st.expander("💾 Local Disk Case Archive (Auto-Synced on Every Web Change)", expanded=True):
            try:
                archive_stat = api_get("/api/archive/status", timeout=5.0)
                st.caption(
                    f"Archive Folder: `{archive_stat['exports_dir']}` &nbsp;|&nbsp; "
                    f"Synced Cases: **{archive_stat['archived_case_folders']}/{archive_stat['total_cases']}** &nbsp;|&nbsp; "
                    f"Files on Disk: **{archive_stat['total_files']}** ({archive_stat['total_bytes'] / 1024:.1f} KB)"
                )
                sel_arc = next(
                    (x for x in archive_stat.get("cases", []) if x["case_id"] == selected_cid),
                    None,
                )
                if sel_arc and sel_arc.get("files"):
                    st.markdown(f"**Selected Case Folder:** `{sel_arc['folder']}`")
                    st.dataframe(
                        pd.DataFrame(
                            [
                                {
                                    "File": f["name"],
                                    "Size (KB)": f"{f['size_bytes'] / 1024:.1f}",
                                    "Local Path": f["path"],
                                }
                                for f in sel_arc["files"]
                            ]
                        ),
                        hide_index=True,
                        use_container_width=True,
                    )
                if st.button("💾 Save / Sync All Cases to Local Disk Now", key="sync_disk_all_btn", use_container_width=True):
                    res = api_post("/api/archive/sync")
                    st.success(f"Synced **{res['synced_cases']}** case folder(s) (PDF, HTML, MD, JSON + INDEX.json) to `{res['exports_dir']}`!")
                    st.rerun()
            except Exception as exc:
                st.warning(f"Could not read local disk archive status: {exc}")

# ==============================================================================
# TAB 5: API EXPLORER (100% LOCAL FASTAPI REST ENDPOINTS)
# ==============================================================================
if is_chief:
    with tab_api:
        st.markdown("### 🔌 Sovereign Local API Explorer (FastAPI REST)")
        st.caption(
            "All endpoints run 100% locally on your machine with zero external cloud calls. "
            "Inspect schemas, run live requests, and copy ready-to-use `curl` / PowerShell commands."
        )

        # Quick Links Banner
        l1, l2, l3, l4 = st.columns(4)
        l1.markdown(
            kpi_card("Execution Mode", "LOCAL", "Zero external cloud APIs", "#047857"),
            unsafe_allow_html=True,
        )
        l2.markdown(
            f"<div class='kpi-card'><div class='kpi-label'>Swagger UI</div>"
            f"<div style='margin-top:8px;'><a href='{PUBLIC_BACKEND_URL}/docs' target='_blank' style='color:#0369a1;font-weight:700;text-decoration:none;'>Open /docs ↗</a></div>"
            f"<div class='kpi-sub'>Interactive OpenAPI tester</div></div>",
            unsafe_allow_html=True,
        )
        l3.markdown(
            f"<div class='kpi-card'><div class='kpi-label'>ReDoc Reference</div>"
            f"<div style='margin-top:8px;'><a href='{PUBLIC_BACKEND_URL}/redoc' target='_blank' style='color:#0369a1;font-weight:700;text-decoration:none;'>Open /redoc ↗</a></div>"
            f"<div class='kpi-sub'>Printable API documentation</div></div>",
            unsafe_allow_html=True,
        )
        l4.markdown(
            f"<div class='kpi-card'><div class='kpi-label'>OpenAPI Schema</div>"
            f"<div style='margin-top:8px;'><a href='{PUBLIC_BACKEND_URL}/openapi.json' target='_blank' style='color:#b45309;font-weight:700;text-decoration:none;'>Open /openapi.json ↗</a></div>"
            f"<div class='kpi-sub'>Machine-readable spec</div></div>",
            unsafe_allow_html=True,
        )

        try:
            openapi_spec = api_get("/openapi.json", timeout=5.0)
        except Exception as exc:
            st.error(f"Could not fetch OpenAPI schema from `{BACKEND_URL}/openapi.json`: {exc}")
            openapi_spec = {}

        endpoint_specs: list[dict[str, Any]] = []
        for path, path_item in sorted(openapi_spec.get("paths", {}).items()):
            for method, meta in path_item.items():
                if method.lower() not in ("get", "post", "put", "patch", "delete"):
                    continue
                endpoint_specs.append(
                    {
                        "method": method.upper(),
                        "path": path,
                        "summary": meta.get("summary") or meta.get("operationId", ""),
                        "description": (meta.get("description") or "").strip(),
                        "parameters": meta.get("parameters", []),
                        "has_body": "requestBody" in meta,
                    }
                )

        if endpoint_specs:
            st.markdown(f"#### All Registered Endpoints ({len(endpoint_specs)})")
            st.dataframe(
                pd.DataFrame(
                    [
                        {
                            "Method": e["method"],
                            "Endpoint": e["path"],
                            "Description": e["description"] or e["summary"],
                        }
                        for e in endpoint_specs
                    ]
                ),
                hide_index=True,
                use_container_width=True,
            )

            st.divider()
            st.markdown("#### Try It Out — Live Local Request Runner")

            ep_keys = [f"{e['method']} {e['path']}" for e in endpoint_specs]
            ep_map = {f"{e['method']} {e['path']}": e for e in endpoint_specs}
            chosen_ep_key = st.selectbox("Select API Endpoint", options=ep_keys, index=0)
            ep = ep_map[chosen_ep_key]

            default_cid = cases_list[0]["case_id"] if cases_list else "REPLACE_WITH_CASE_ID"
            resolved_path = ep["path"]
            req_col1, req_col2 = st.columns([1.2, 1.0])

            with req_col1:
                if "{case_id}" in resolved_path:
                    if cases_list:
                        cid_pick = st.selectbox(
                            "Path Parameter: `case_id`",
                            options=[c["case_id"] for c in cases_list],
                            format_func=lambda cid: f"{cid[:8]} ({next((c['risk_level'] for c in cases_list if c['case_id']==cid), '')})",
                            key=f"api_cid_{chosen_ep_key}",
                        )
                    else:
                        cid_pick = st.text_input("Path Parameter: `case_id`", value=default_cid, key=f"api_cid_txt_{chosen_ep_key}")
                    resolved_path = resolved_path.replace("{case_id}", cid_pick.strip())

                query_params: dict[str, Any] = {}
                for p in ep["parameters"]:
                    if p.get("in") != "query":
                        continue
                    pname = p["name"]
                    if pname == "format":
                        query_params[pname] = st.selectbox("Query: `format`", ["pdf", "json", "markdown", "html"], key=f"api_q_{chosen_ep_key}_{pname}")
                    elif pname == "log_audit":
                        query_params[pname] = str(st.checkbox("Query: `log_audit`", value=False, key=f"api_q_{chosen_ep_key}_{pname}")).lower()
                    elif pname == "reset":
                        query_params[pname] = str(st.checkbox("Query: `reset` (clears existing cases!)", value=False, key=f"api_q_{chosen_ep_key}_{pname}")).lower()
                    else:
                        qval = st.text_input(f"Query: `{pname}`", value="", key=f"api_q_{chosen_ep_key}_{pname}")
                        if qval:
                            query_params[pname] = qval

                sample_bodies: dict[str, dict[str, Any]] = {
                    "POST /api/chat/simulate": {
                        "message": "Hi bro, urgent task deposit 500rs to demo.taskpay@okaxis or call +919000011122",
                        "case_id": None,
                        "platform": "Simulator",
                        "persona": "",
                        "use_llm_fallback": False,
                    },
                    "POST /api/cases/{case_id}/hitl-verify": {
                        "officer_name": officer_name,
                        "legal_section_codes": ["BNS 318(4)", "IT Act 66D"],
                        "officer_notes": "Verified via API Explorer.",
                        "status": "REVIEWED",
                    },
                    "POST /api/cases/{case_id}/kill": {
                        "officer_name": officer_name,
                        "reason": "Manual test via API Explorer",
                        "active": True,
                    },
                }
                body_text = ""
                if ep["has_body"]:
                    default_body = sample_bodies.get(chosen_ep_key, {})
                    body_text = st.text_area(
                        "JSON Request Body",
                        value=json.dumps(default_body, indent=2, ensure_ascii=False),
                        height=180,
                        key=f"api_body_{chosen_ep_key}",
                    )

                full_url = f"{BACKEND_URL}{resolved_path}"
                public_full_url = f"{PUBLIC_BACKEND_URL}{resolved_path}"
                if query_params:
                    q_str = "&".join(f"{k}={v}" for k, v in query_params.items())
                    full_url_display = f"{public_full_url}?{q_str}"
                else:
                    full_url_display = public_full_url

                is_mutating = ep["method"] != "GET"
                blocked_by_rbac = is_mutating and not can_write
                if blocked_by_rbac:
                    st.caption("Chief Officer role required to execute POST requests.")

                send_api = st.button(
                    f"▶ Send {ep['method']} Request",
                    type="primary",
                    disabled=blocked_by_rbac,
                    use_container_width=True,
                    key=f"api_send_{chosen_ep_key}",
                )

            with req_col2:
                st.markdown("**Ready-to-Use Command Snippets**")
                if ep["method"] == "GET":
                    st.code(f'curl -s "{full_url_display}"', language="bash")
                    st.code(f'Invoke-RestMethod -Uri "{full_url_display}" -Method Get', language="powershell")
                else:
                    compact_body = body_text.replace("\n", " ").replace('"', '\\"') if body_text.strip() else "{}"
                    st.code(
                        f'curl -s -X {ep["method"]} "{full_url_display}" -H "Content-Type: application/json" -d "{compact_body}"',
                        language="bash",
                    )
                    st.code(
                        f'Invoke-RestMethod -Uri "{full_url_display}" -Method {ep["method"].title()} -ContentType "application/json" -Body \'{body_text or "{}"}\'',
                        language="powershell",
                    )

            if send_api:
                parsed_body = None
                body_ok = True
                if ep["has_body"] and body_text.strip():
                    try:
                        parsed_body = json.loads(body_text)
                    except json.JSONDecodeError as exc:
                        st.error(f"Invalid JSON body: {exc}")
                        body_ok = False
                if body_ok:
                    try:
                        t0 = time.perf_counter()
                        resp = requests.request(
                            method=ep["method"],
                            url=full_url,
                            params=query_params or None,
                            json=parsed_body,
                            timeout=30.0,
                        )
                        elapsed_ms = (time.perf_counter() - t0) * 1000
                        st.success(f"HTTP **{resp.status_code}** · `{elapsed_ms:.1f} ms` · `{full_url_display}`")
                        ctype = resp.headers.get("content-type", "")
                        if "application/pdf" in ctype:
                            st.download_button(
                                f"📕 Download PDF ({len(resp.content):,} bytes)",
                                data=resp.content,
                                file_name="sentineltrap_case_export.pdf",
                                mime="application/pdf",
                                key=f"api_pdf_dl_{chosen_ep_key}",
                            )
                        elif "application/json" in ctype:
                            st.json(resp.json())
                        elif "text/html" in ctype:
                            st.code(resp.text[:6000], language="html")
                        else:
                            st.code(resp.text[:6000], language="markdown")
                    except Exception as exc:
                        st.error(f"Request failed: {exc}")
        else:
            st.info("No endpoints returned from OpenAPI schema.")

# ==============================================================================
# TAB 6: SOCIAL MEDIA BOTS (SANDBOXED MULTI-PLATFORM ADAPTER HUB)
# ==============================================================================
if is_chief:
    with tab_bots:
        st.markdown("### 🤖 Multi-Platform Social Media Bot Hub (Sandboxed Local Mode)")
        st.caption(
            "Unified local webhook adapters for Telegram, WhatsApp, Instagram, Facebook Messenger, "
            "Discord, X (Twitter), and SMS. All adapters run safely in sandbox mode against the local "
            "SentinelTrap AI backend — zero unauthorized external targets."
        )

        try:
            bots_resp = api_get("/api/bots/status", timeout=5.0)
            bots_list: list[dict[str, Any]] = bots_resp.get("bots", [])
            active_sessions = bots_resp.get("active_sessions", 0)
        except Exception as exc:
            st.error(f"Could not load bot status from `{BACKEND_URL}/api/bots/status`: {exc}")
            bots_list = []
            active_sessions = 0

        if bots_list:
            configured_count = sum(1 for b in bots_list if b.get("token_configured"))
            bm1, bm2, bm3 = st.columns(3)
            bm1.markdown(
                kpi_card("Registered Bot Adapters", len(bots_list), "7 social/messaging channels", "#0369a1"),
                unsafe_allow_html=True,
            )
            bm2.markdown(
                kpi_card("Tokens Configured", configured_count, "Optional sandbox tokens in .env", "#047857"),
                unsafe_allow_html=True,
            )
            bm3.markdown(
                kpi_card("Active Bot Sessions", active_sessions, "Sender→Case webhook mappings", "#b45309"),
                unsafe_allow_html=True,
            )

            st.markdown("#### Adapter Registry Status")
            grid_cols = st.columns(3)
            for i, bot in enumerate(bots_list):
                badge_cls = "badge-OK" if bot["token_configured"] else "badge-MEDIUM"
                badge_txt = "TOKEN SET" if bot["token_configured"] else "SANDBOX READY"
                with grid_cols[i % 3]:
                    st.markdown(
                        f"<div class='panel-box'>"
                        f"<strong>{html.escape(bot['display_name'])}</strong> &nbsp; "
                        f"<span class='badge {badge_cls}'>{badge_txt}</span><br/>"
                        f"<span style='font-size:0.8rem;color:#475569;'>{html.escape(bot['protocol'])}</span><br/>"
                        f"<span style='font-size:0.76rem;'>Webhook: <code>{html.escape(bot['webhook_endpoint'])}</code></span><br/>"
                        f"<span style='font-size:0.75rem;color:#334155;'>Adapter: <code>{html.escape(bot['adapter_file'])}</code></span><br/>"
                        f"<span style='font-size:0.73rem;color:#475569;'>Env var: <code>{html.escape(bot['env_var'])}</code></span>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            st.divider()
            st.markdown("#### Simulate Incoming Bot Webhook (Offline Test)")
            bot_map = {b["platform_key"]: b for b in bots_list}
            pick_bot_key = st.selectbox(
                "Choose Social Media Platform Bot",
                options=list(bot_map.keys()),
                format_func=lambda k: f"{bot_map[k]['display_name']}  ({bot_map[k]['webhook_endpoint']})",
            )
            chosen_bot = bot_map[pick_bot_key]

            wc1, wc2 = st.columns([1.15, 1.0])
            with wc1:
                webhook_json = st.text_area(
                    f"Inbound Webhook Payload (`{chosen_bot['display_name']}` native format)",
                    value=json.dumps(chosen_bot.get("sample_payload", {}), indent=2, ensure_ascii=False),
                    height=220,
                    key=f"wh_payload_{pick_bot_key}",
                )
                reset_sess = st.checkbox(
                    "Reset sender session (create a brand-new case)",
                    value=False,
                    key=f"wh_reset_{pick_bot_key}",
                )
                send_wh = st.button(
                    f"🚀 Trigger {chosen_bot['display_name']} Webhook",
                    type="primary",
                    use_container_width=True,
                    key=f"wh_btn_{pick_bot_key}",
                )

            with wc2:
                st.markdown("**PowerShell / `curl` Webhook Test Command**")
                wh_url = f"{PUBLIC_BACKEND_URL}{chosen_bot['webhook_endpoint']}"
                st.code(f'POST {wh_url}', language="text")
                if send_wh:
                    try:
                        parsed_wh = json.loads(webhook_json)
                    except json.JSONDecodeError as exc:
                        st.error(f"Invalid webhook JSON: {exc}")
                        parsed_wh = None
                    if parsed_wh is not None:
                        try:
                            wh_res = api_post(
                                chosen_bot["webhook_endpoint"],
                                payload=parsed_wh,
                                params={"reset_session": str(reset_sess).lower()},
                            )
                            st.success(
                                f"Case `{wh_res['case_id'][:8]}` · **{wh_res['risk_level']} ({wh_res['risk_score']}/100)** · "
                                f"Lang: `{wh_res['language_detected']}` · Persona: `{wh_res['persona_used']}`"
                            )
                            st.markdown(
                                f"<div class='chat-bubble chat-honeypot'>"
                                f"<strong>🤖 {html.escape(wh_res['platform_display'])} Honeypot Reply</strong><br/>"
                                f"{html.escape(wh_res['honeypot_reply'])}"
                                f"</div>",
                                unsafe_allow_html=True,
                            )
                            if wh_res.get("newly_extracted_iocs"):
                                st.info(
                                    "Extracted IoCs: "
                                    + ", ".join(f"{i['ioc_type']}={i['value']}" for i in wh_res["newly_extracted_iocs"])
                                )
                            if wh_res.get("syndicate_links"):
                                st.error("⚠ Cross-case Syndicate Overlap detected!")
                            with st.expander("Formatted Outbound Platform Payload", expanded=False):
                                st.json(wh_res.get("outbound_webhook_payload", {}))
                        except Exception as exc:
                            st.error(f"Webhook call failed: {exc}")
        else:
            st.info("No social bot adapters loaded. Restart FastAPI backend if it was started before these files were added.")

# --- Project Credits Footer & Local Cookie Consent (Visible to both Chief & Police) ---
st.markdown(CREDITS_HTML, unsafe_allow_html=True)
render_cookie_banner("dash")
