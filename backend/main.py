"""FastAPI backend entrypoint & REST endpoints for SentinelTrap AI."""

from __future__ import annotations

import json
import os
from contextlib import asynccontextmanager
from typing import Any, Optional

from fastapi import Body, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, Response
from pydantic import BaseModel, Field

from backend import (
    agent_workflow,
    db,
    forensics,
    graph_engine,
    legal_mapper,
    local_archive,
    nlp_extractor,
    triage_engine,
)
from backend.config import settings
from social_bots.registry import ADAPTER_REGISTRY, get_bots_status

# In-memory session map: (platform_key, external_sender_id) -> case_id
WEBHOOK_SESSION_MAP: dict[tuple[str, str], str] = {}


def _load_sample_scams() -> dict[str, Any]:
    with open(settings.SAMPLE_SCAMS_PATH, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _refresh_case_metrics(case_id: str, preserve_verified_legal: bool = False) -> dict[str, Any]:
    """Recompute IoC-driven syndicate links, risk score, and legal mappings for a case."""
    case = db.get_case(case_id)
    if not case:
        raise ValueError(f"Case not found: {case_id}")

    messages = db.get_messages(case_id)
    scammer_text = "\n".join(m["content"] for m in messages if m["sender"] == "SCAMMER")
    iocs = db.get_iocs(case_id)
    syndicate_links = graph_engine.find_case_syndicate_links(case_id)
    has_syndicate = len(syndicate_links) > 0

    triage = triage_engine.calculate_risk_score(
        scam_type=case.get("scam_type", "unknown"),
        iocs=iocs,
        transcript_text=scammer_text,
        has_syndicate_match=has_syndicate,
    )

    update_fields: dict[str, Any] = {
        "risk_score": triage["risk_score"],
        "risk_level": triage["risk_level"],
        "risk_breakdown": triage["breakdown"],
    }

    if not (preserve_verified_legal and case.get("hitl_verified")):
        mapped = legal_mapper.map_legal_sections(
            scam_type=case.get("scam_type", "unknown"),
            iocs=iocs,
            transcript_text=scammer_text,
        )
        update_fields["legal_sections"] = mapped

    # Auto-escalate status indicator when high/critical & not already reviewed/escalated
    if case.get("status") == "ACTIVE" and triage["risk_level"] in ("HIGH", "CRITICAL"):
        update_fields["status"] = "FLAGGED"

    updated = db.update_case(case_id, **update_fields)
    return {
        "case": updated,
        "syndicate_links": syndicate_links,
        "triage": triage,
    }


def process_scammer_message(
    message: str,
    case_id: Optional[str] = None,
    platform: str = "Simulator",
    persona: str = "",
    use_llm_fallback: bool = True,
    sync_disk: bool = True,
) -> dict[str, Any]:
    """Core orchestration pipeline for processing an incoming scammer turn."""
    is_new_case = False
    if case_id:
        case = db.get_case(case_id)
        if not case:
            raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
    else:
        is_new_case = True
        init_lang = agent_workflow.detect_language(message)
        init_scam = agent_workflow.detect_scam_type(message)
        init_persona = agent_workflow.choose_persona(init_scam, persona)
        case = db.create_case(
            platform=platform,
            persona_used=init_persona,
            language_detected=init_lang,
            scam_type=init_scam,
        )
        forensics.append_audit_event(
            case["case_id"],
            "SYSTEM",
            f"Case created on {platform} | Persona: {init_persona} | Lang: {init_lang}",
        )

    cid = case["case_id"]
    existing_messages = db.get_messages(cid)
    scammer_turns = sum(1 for m in existing_messages if m["sender"] == "SCAMMER") + 1

    # 1. Hash & persist incoming scammer message
    scammer_ts = db.utc_now_iso()
    scammer_hash = forensics.hash_message(cid, "SCAMMER", message, scammer_ts)
    scammer_msg = db.add_message(cid, "SCAMMER", message, scammer_hash, timestamp=scammer_ts)
    forensics.append_audit_event(
        cid,
        "SYSTEM",
        f"Captured SCAMMER msg (turn {scammer_turns}) | SHA-256: {scammer_hash[:16]}...",
    )

    # 2. Extract IoCs (regex + optional Ollama fallback)
    raw_iocs = nlp_extractor.extract_iocs(message, use_llm_fallback=use_llm_fallback)
    newly_added_iocs = db.add_iocs(cid, raw_iocs)
    all_case_iocs = db.get_iocs(cid)
    if newly_added_iocs:
        summary_str = ", ".join(f"{i['ioc_type']}={i['value']}" for i in newly_added_iocs)
        forensics.append_audit_event(cid, "SYSTEM", f"Extracted IoCs: {summary_str}")

    # 3. Run LangGraph stateful honeypot agent (respects per-case Kill-Switch)
    requested_persona = persona if persona in agent_workflow.SUPPORTED_PERSONAS else case.get("persona_used", "")
    agent_out = agent_workflow.run_honeypot_turn(
        case_id=cid,
        incoming_message=message,
        history=existing_messages,
        existing_iocs=all_case_iocs,
        current_scam_type=case.get("scam_type", "unknown"),
        requested_persona=requested_persona,
        kill_switch=bool(case.get("kill_switch", False)),
        turn_number=scammer_turns,
    )

    db.update_case(
        cid,
        language_detected=agent_out["language_detected"],
        scam_type=agent_out["scam_type"],
        persona_used=agent_out["persona_used"],
    )

    # 4. Hash & persist honeypot reply (unless Kill-Switch blocked autonomous engagement)
    honeypot_msg = None
    if not case.get("kill_switch", False):
        hp_ts = db.utc_now_iso()
        hp_hash = forensics.hash_message(cid, "HONEYPOT", agent_out["reply"], hp_ts)
        hp_action = (
            f"Generated HONEYPOT reply via {agent_out['engine_mode']} "
            f"| SHA-256: {hp_hash[:16]}..."
        )
        honeypot_msg = db.add_message(cid, "HONEYPOT", agent_out["reply"], hp_hash, timestamp=hp_ts)
        forensics.append_audit_event(cid, "SYSTEM", hp_action)
    else:
        forensics.append_audit_event(
            cid, "SYSTEM", "Autonomous reply suppressed due to active Kill-Switch"
        )

    # 5. Recompute risk score, legal mapping & syndicate links for current case
    refreshed = _refresh_case_metrics(cid, preserve_verified_legal=True)
    updated_case = refreshed["case"]
    syndicate_links = refreshed["syndicate_links"]

    # Also update any newly linked syndicate peer cases so their risk scores reflect the cross-case link
    linked_peer_ids = {l["linked_case_id"] for l in syndicate_links}
    for peer_id in linked_peer_ids:
        _refresh_case_metrics(peer_id, preserve_verified_legal=True)

    if syndicate_links:
        shared_vals = sorted({l["value"] for l in syndicate_links})
        forensics.append_audit_event(
            cid,
            "SYSTEM",
            f"Syndicate correlation ALERT: shared IoC(s) {', '.join(shared_vals[:4])}",
        )

    # Auto-save updated case files (PDF/HTML/MD/JSON) to local disk on every web change
    local_archive_info = None
    if sync_disk:
        try:
            local_archive_info = local_archive.sync_case_to_disk(cid)
            for peer_id in linked_peer_ids:
                local_archive.sync_case_to_disk(peer_id, rebuild_index=False)
            if linked_peer_ids:
                local_archive._write_index()
        except Exception:
            local_archive_info = None

    return {
        "case_id": cid,
        "is_new_case": is_new_case,
        "platform": updated_case["platform"],
        "persona_used": updated_case["persona_used"],
        "language_detected": updated_case["language_detected"],
        "scam_type": updated_case["scam_type"],
        "scammer_message": scammer_msg,
        "honeypot_reply": agent_out["reply"],
        "honeypot_message": honeypot_msg,
        "engine_mode": agent_out["engine_mode"],
        "kill_switch": updated_case["kill_switch"],
        "newly_extracted_iocs": newly_added_iocs,
        "all_iocs": all_case_iocs,
        "risk_score": updated_case["risk_score"],
        "risk_level": updated_case["risk_level"],
        "risk_breakdown": updated_case["risk_breakdown"],
        "status": updated_case["status"],
        "legal_sections": updated_case["legal_sections"],
        "syndicate_links": syndicate_links,
        "local_archive": local_archive_info,
    }


def seed_synthetic_demo_cases(force_reset: bool = False) -> dict[str, Any]:
    """Load synthetic multi-lingual scenarios from data/sample_scams.json into SQLite."""
    existing = db.list_cases()
    if existing and not force_reset:
        return {"seeded": 0, "skipped": True, "existing_cases": len(existing)}

    if force_reset:
        for c in existing:
            db.delete_case(c["case_id"])

    payload = _load_sample_scams()
    created_ids: list[str] = []
    # Seed 5 diverse scenarios including shared syndicate IoCs
    for scenario in payload.get("scenarios", [])[:5]:
        cid: Optional[str] = None
        for msg in scenario.get("messages", []):
            res = process_scammer_message(
                message=msg,
                case_id=cid,
                platform=scenario.get("platform", "Simulator"),
                persona=scenario.get("recommended_persona", ""),
                use_llm_fallback=False,
                sync_disk=False,
            )
            cid = res["case_id"]
        if cid:
            created_ids.append(cid)

    archive_res = local_archive.sync_all_cases_to_disk(prune_stale=True)
    return {
        "seeded": len(created_ids),
        "skipped": False,
        "case_ids": created_ids,
        "exports_dir": archive_res["exports_dir"],
    }


@asynccontextmanager
async def lifespan(_app: FastAPI):
    db.init_db()
    if settings.AUTO_SEED_DEMO_DATA:
        seed_synthetic_demo_cases(force_reset=False)
    elif db.list_cases():
        try:
            local_archive.sync_all_cases_to_disk(prune_stale=True)
        except Exception:
            pass
    yield


app = FastAPI(
    title="SentinelTrap AI API",
    description=(
        "Local-first Agentic AI Interactive Honeypot Platform for the "
        "Tamil Nadu Police Cyber Crime Wing (TN Police Hackathon 2027)."
    ),
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request Models ---

class SimulateChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="Incoming scammer message text")
    case_id: Optional[str] = Field(default=None, description="Existing case UUID, or null to start new case")
    platform: str = Field(default="Simulator", description="Telegram / WhatsApp / Simulator")
    persona: str = Field(default="", description="Optional override: job_seeker / retail_investor / cautious_citizen")
    use_llm_fallback: bool = Field(default=True, description="Allow local Ollama fallback for IoC extraction")


class HITLVerifyRequest(BaseModel):
    officer_name: str = Field(default=settings.DEFAULT_OFFICER_NAME)
    legal_section_codes: Optional[list[str]] = Field(
        default=None,
        description="List of BNS/IT Act section codes approved by officer",
    )
    officer_notes: str = Field(default="")
    status: str = Field(default="REVIEWED", description="REVIEWED or ESCALATED")


class KillSwitchRequest(BaseModel):
    officer_name: str = Field(default=settings.DEFAULT_OFFICER_NAME)
    reason: str = Field(default="Manual officer intervention / Kill-Switch triggered")
    active: bool = Field(default=True, description="True to halt autonomous replies, False to resume")


# --- REST Endpoints ---

@app.get("/api/health")
def health_check() -> dict[str, Any]:
    """Check backend health and local Ollama inference availability."""
    return {
        "status": "ok",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "sovereign_local_mode": True,
        "db_path": str(settings.DB_PATH),
        "ollama": agent_workflow.check_ollama_status(),
    }


@app.get("/api/scenarios")
def list_scenarios() -> dict[str, Any]:
    """Return synthetic multi-lingual scam scripts for Simulator demos."""
    return _load_sample_scams()


@app.get("/api/legal-catalog")
def get_legal_catalog() -> dict[str, Any]:
    """Return all available statutory sections (BNS 2023 / IT Act / IPC cross-ref)."""
    return {
        "metadata": legal_mapper.load_legal_rules().get("metadata", {}),
        "sections": legal_mapper.get_all_available_sections(),
    }


@app.post("/api/demo/seed")
def seed_demo_data(reset: bool = Query(default=False)) -> dict[str, Any]:
    """Populate synthetic Tamil, Tanglish, Hinglish, and English demo cases."""
    return seed_synthetic_demo_cases(force_reset=reset)


@app.post("/api/chat/simulate")
def simulate_chat(payload: SimulateChatRequest) -> dict[str, Any]:
    """Send a scammer message into a new or existing honeypot case."""
    return process_scammer_message(
        message=payload.message,
        case_id=payload.case_id,
        platform=payload.platform,
        persona=payload.persona,
        use_llm_fallback=payload.use_llm_fallback,
    )


@app.get("/api/cases")
def get_cases() -> dict[str, Any]:
    """List all cases sorted by risk_score DESC along with summary KPIs."""
    cases = db.list_cases(sort_by_risk=True)
    graph_summary = graph_engine.get_graph_payload()["summary"]
    total_iocs = sum(int(c.get("ioc_count", 0)) for c in cases)
    critical_count = sum(1 for c in cases if c.get("risk_level") == "CRITICAL")
    active_count = sum(1 for c in cases if not c.get("kill_switch") and c.get("status") in ("ACTIVE", "FLAGGED"))
    return {
        "kpis": {
            "total_cases": len(cases),
            "active_cases": active_count,
            "critical_threats": critical_count,
            "total_iocs_extracted": total_iocs,
            "repeat_syndicate_links": graph_summary["total_shared_iocs"],
            "syndicate_clusters": graph_summary["syndicate_clusters_count"],
        },
        "cases": cases,
    }


@app.get("/api/cases/{case_id}")
def get_case_detail(case_id: str) -> dict[str, Any]:
    """Return full case transcript, IoCs, SHA-256 hashes, legal mappings, and audit trail."""
    detail = db.get_case_detail(case_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    detail["syndicate_links"] = graph_engine.find_case_syndicate_links(case_id)
    detail["integrity_checks"] = {
        "message_hashes": forensics.verify_message_hashes(case_id, detail["messages"]),
        "audit_hash_chain": forensics.verify_audit_chain(detail["audit_logs"]),
    }
    return detail


@app.post("/api/cases/{case_id}/hitl-verify")
def hitl_verify_case(case_id: str, payload: HITLVerifyRequest) -> dict[str, Any]:
    """Human-in-the-Loop officer review: approve/update legal sections and verify case."""
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    new_status = payload.status.upper() if payload.status.upper() in ("REVIEWED", "ESCALATED", "FLAGGED") else "REVIEWED"
    update_fields: dict[str, Any] = {
        "hitl_verified": True,
        "verified_by": payload.officer_name,
        "officer_notes": payload.officer_notes,
        "status": new_status,
    }
    if payload.legal_section_codes is not None:
        update_fields["legal_sections"] = legal_mapper.build_sections_by_codes(
            payload.legal_section_codes, custom_note=payload.officer_notes
        )

    updated = db.update_case(case_id, **update_fields)
    section_summary = ", ".join(s["section_code"] for s in (updated["legal_sections"] if updated else []))
    forensics.append_audit_event(
        case_id,
        "OFFICER",
        f"HITL Verified by {payload.officer_name} | Status: {new_status} | Sections: {section_summary or 'None'}",
    )
    local_archive.sync_case_to_disk(case_id)
    return get_case_detail(case_id)


@app.post("/api/cases/{case_id}/kill")
def toggle_kill_switch(case_id: str, payload: Optional[KillSwitchRequest] = None) -> dict[str, Any]:
    """Immediately halt (or explicitly resume) autonomous honeypot engagement for a case."""
    case = db.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    req = payload or KillSwitchRequest()
    update_fields: dict[str, Any] = {"kill_switch": req.active}
    if req.active and case.get("status") in ("ACTIVE", "FLAGGED"):
        update_fields["status"] = "FLAGGED"

    db.update_case(case_id, **update_fields)
    verb = "ACTIVATED" if req.active else "RELEASED"
    forensics.append_audit_event(
        case_id,
        "OFFICER",
        f"Kill-Switch {verb} by {req.officer_name} | Reason: {req.reason}",
    )
    local_archive.sync_case_to_disk(case_id)
    return get_case_detail(case_id)


@app.get("/api/archive/status")
def archive_status() -> dict[str, Any]:
    """Inspect local disk case archive folders and files."""
    return local_archive.get_archive_status()


@app.post("/api/archive/sync")
def archive_sync(case_id: Optional[str] = Query(default=None, description="Optional single case UUID")) -> dict[str, Any]:
    """Force-save one or all case files (PDF/HTML/MD/JSON) to local disk."""
    if case_id:
        if not db.get_case(case_id):
            raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")
        return local_archive.sync_case_to_disk(case_id)
    return local_archive.sync_all_cases_to_disk(prune_stale=True)


@app.get("/api/graph")
def get_syndicate_graph() -> dict[str, Any]:
    """Return NetworkX correlation graph nodes, edges, and syndicate clusters."""
    return graph_engine.get_graph_payload()


@app.get("/api/cases/{case_id}/export")
def export_case_dossier(
    case_id: str,
    format: str = Query(default="json", pattern="^(json|markdown|md|html|pdf)$"),
    log_audit: bool = Query(default=True, description="Append export event to tamper-evident audit log"),
):
    """Generate a downloadable Court-Ready Evidentiary Dossier with SHA-256 integrity seal."""
    detail = db.get_case_detail(case_id)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    linked = graph_engine.find_case_syndicate_links(case_id)
    dossier = forensics.build_evidentiary_dossier(detail, linked_cases=linked)
    if log_audit:
        forensics.append_audit_event(
            case_id,
            "OFFICER",
            f"Exported evidentiary dossier ({format}) | Seal: {dossier['integrity_seal']['dossier_sha256'][:16]}...",
        )

    short_id = case_id[:8]
    fmt = format.lower()
    if fmt in ("markdown", "md"):
        md_content = forensics.dossier_to_markdown(dossier)
        return PlainTextResponse(
            content=md_content,
            media_type="text/markdown; charset=utf-8",
            headers={
                "Content-Disposition": f'attachment; filename="sentineltrap_dossier_{short_id}.md"'
            },
        )
    if fmt == "html":
        html_content = forensics.dossier_to_html(dossier)
        return HTMLResponse(
            content=html_content,
            headers={
                "Content-Disposition": f'attachment; filename="sentineltrap_dossier_{short_id}.html"'
            },
        )
    if fmt == "pdf":
        pdf_bytes = forensics.dossier_to_pdf(dossier)
        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f'attachment; filename="sentineltrap_dossier_{short_id}.pdf"'
            },
        )
    return JSONResponse(
        content=dossier,
        headers={
            "Content-Disposition": f'attachment; filename="sentineltrap_dossier_{short_id}.json"'
        },
    )


# --- Multi-Platform Social Media Bot Endpoints (Sandboxed Local Mode) ---

@app.get("/api/bots/status")
def list_social_bots() -> dict[str, Any]:
    """Return status, webhook routes, and sample payloads for all 7 social media bots."""
    bots = get_bots_status()
    return {
        "sandbox_mode": True,
        "total_adapters": len(bots),
        "bots": bots,
        "active_sessions": len(WEBHOOK_SESSION_MAP),
    }


@app.get("/api/webhooks/{platform}")
def verify_social_webhook(
    platform: str,
    hub_mode: Optional[str] = Query(default=None, alias="hub.mode"),
    hub_verify_token: Optional[str] = Query(default=None, alias="hub.verify_token"),
    hub_challenge: Optional[str] = Query(default=None, alias="hub.challenge"),
):
    """Support Meta/WhatsApp webhook challenge verification in sandboxed testing."""
    key = platform.lower().strip()
    if key not in ADAPTER_REGISTRY:
        raise HTTPException(
            status_code=404,
            detail=f"Unsupported platform '{platform}'. Supported: {sorted(ADAPTER_REGISTRY.keys())}",
        )
    if hub_mode == "subscribe" and hub_challenge is not None:
        expected = os.getenv("WHATSAPP_VERIFY_TOKEN", "").strip()
        if expected and hub_verify_token != expected:
            raise HTTPException(status_code=403, detail="Webhook verify token mismatch.")
        return PlainTextResponse(content=hub_challenge)
    return {"platform": key, "status": "sandbox_webhook_ready"}


@app.post("/api/webhooks/{platform}")
def receive_social_webhook(
    platform: str,
    payload: dict[str, Any] = Body(...),
    reset_session: bool = Query(default=False, description="Start a fresh case for this sender"),
) -> dict[str, Any]:
    """Ingest a sandboxed webhook event from any supported social media bot adapter."""
    key = platform.lower().strip()
    adapter = ADAPTER_REGISTRY.get(key)
    if not adapter:
        raise HTTPException(
            status_code=404,
            detail=f"Unsupported platform '{platform}'. Supported: {sorted(ADAPTER_REGISTRY.keys())}",
        )

    sender_id, message_text = adapter.parse_inbound(payload)
    if not message_text:
        raise HTTPException(
            status_code=400,
            detail="Could not extract message text from webhook payload.",
        )

    session_key = (key, sender_id)
    if reset_session:
        WEBHOOK_SESSION_MAP.pop(session_key, None)
    existing_case_id = WEBHOOK_SESSION_MAP.get(session_key)
    if existing_case_id and not db.get_case(existing_case_id):
        existing_case_id = None

    result = process_scammer_message(
        message=message_text,
        case_id=existing_case_id,
        platform=adapter.platform_name,
        use_llm_fallback=False,
    )
    WEBHOOK_SESSION_MAP[session_key] = result["case_id"]

    outbound = adapter.format_outbound(
        sender_id=sender_id,
        reply_text=result["honeypot_reply"],
        result=result,
    )
    return {
        "platform": key,
        "platform_display": adapter.platform_name,
        "sender_id": sender_id,
        "case_id": result["case_id"],
        "risk_score": result["risk_score"],
        "risk_level": result["risk_level"],
        "language_detected": result["language_detected"],
        "persona_used": result["persona_used"],
        "scam_type": result["scam_type"],
        "newly_extracted_iocs": result["newly_extracted_iocs"],
        "syndicate_links": result["syndicate_links"],
        "honeypot_reply": result["honeypot_reply"],
        "outbound_webhook_payload": outbound,
    }
