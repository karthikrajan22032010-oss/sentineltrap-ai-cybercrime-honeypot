"""Forensic chain-of-custody utilities aligned with BSA 2023 Section 63.

Provides SHA-256 evidence hashing, tamper-evident chained audit logs,
integrity verification, and court-ready dossier rendering (JSON/Markdown/HTML).
"""

from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timezone
from typing import Any

from backend import db

GENESIS_HASH = "0" * 64


def compute_sha256(payload: str) -> str:
    """Compute hexadecimal SHA-256 digest of a UTF-8 string."""
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def hash_message(case_id: str, sender: str, content: str, timestamp: str) -> str:
    """Generate deterministic SHA-256 hash binding message content to case & timestamp."""
    canonical = json.dumps(
        {
            "case_id": case_id,
            "sender": sender,
            "content": content,
            "timestamp": timestamp,
        },
        sort_keys=True,
        ensure_ascii=False,
    )
    return compute_sha256(canonical)


def append_audit_event(case_id: str, actor: str, action: str) -> dict[str, Any]:
    """Append a hash-chained audit log entry linked to the previous entry's hash."""
    actor_norm = actor.upper() if actor.upper() in ("SYSTEM", "OFFICER") else "SYSTEM"
    last_entry = db.get_last_audit_log(case_id)
    prev_hash = last_entry["current_hash"] if last_entry else GENESIS_HASH
    timestamp = datetime.now(timezone.utc).isoformat()
    current_hash = compute_sha256(f"{prev_hash}|{action}|{timestamp}")
    return db.add_audit_log(
        case_id=case_id,
        actor=actor_norm,
        action=action,
        prev_hash=prev_hash,
        current_hash=current_hash,
        timestamp=timestamp,
    )


def verify_audit_chain(audit_logs: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify integrity of the entire tamper-evident audit hash chain."""
    expected_prev = GENESIS_HASH
    for idx, entry in enumerate(audit_logs):
        if entry.get("prev_hash") != expected_prev:
            return {
                "valid": False,
                "checked_entries": idx + 1,
                "broken_at_log_id": entry.get("log_id"),
                "reason": "Previous hash link mismatch.",
            }
        recomputed = compute_sha256(
            f"{entry['prev_hash']}|{entry['action']}|{entry['timestamp']}"
        )
        if entry.get("current_hash") != recomputed:
            return {
                "valid": False,
                "checked_entries": idx + 1,
                "broken_at_log_id": entry.get("log_id"),
                "reason": "Current hash digest mismatch.",
            }
        expected_prev = entry["current_hash"]

    return {
        "valid": True,
        "checked_entries": len(audit_logs),
        "head_hash": expected_prev,
        "reason": "All audit log entries verified intact.",
    }


def verify_message_hashes(case_id: str, messages: list[dict[str, Any]]) -> dict[str, Any]:
    """Verify SHA-256 digests of every message in a case transcript."""
    for idx, msg in enumerate(messages):
        recomputed = hash_message(
            case_id=case_id,
            sender=msg["sender"],
            content=msg["content"],
            timestamp=msg["timestamp"],
        )
        if msg.get("sha256_hash") != recomputed:
            return {
                "valid": False,
                "checked_messages": idx + 1,
                "broken_at_msg_id": msg.get("msg_id"),
            }
    return {"valid": True, "checked_messages": len(messages)}


def build_evidentiary_dossier(
    case_detail: dict[str, Any],
    linked_cases: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Construct a structured BSA 2023 Section 63 aligned evidentiary dossier."""
    case_id = case_detail["case_id"]
    messages = case_detail.get("messages", [])
    iocs = case_detail.get("iocs", [])
    audit_logs = case_detail.get("audit_logs", [])
    exported_at = datetime.now(timezone.utc).isoformat()

    msg_verification = verify_message_hashes(case_id, messages)
    chain_verification = verify_audit_chain(audit_logs)

    core_payload = {
        "standard": "BSA 2023 Section 63 — Electronic Record Certificate (Prototype Format)",
        "agency": "Tamil Nadu Police — Cyber Crime Wing",
        "platform": "SentinelTrap AI (Local Sovereign Mode)",
        "exported_at_utc": exported_at,
        "case_metadata": {
            "case_id": case_id,
            "platform": case_detail.get("platform"),
            "persona_used": case_detail.get("persona_used"),
            "language_detected": case_detail.get("language_detected"),
            "scam_type": case_detail.get("scam_type"),
            "risk_score": case_detail.get("risk_score"),
            "risk_level": case_detail.get("risk_level"),
            "status": case_detail.get("status"),
            "hitl_verified": case_detail.get("hitl_verified"),
            "verified_by": case_detail.get("verified_by"),
            "kill_switch": case_detail.get("kill_switch"),
            "officer_notes": case_detail.get("officer_notes", ""),
            "created_at": case_detail.get("created_at"),
            "updated_at": case_detail.get("updated_at"),
        },
        "risk_breakdown": case_detail.get("risk_breakdown", {}),
        "legal_mappings": case_detail.get("legal_sections", []),
        "extracted_iocs": iocs,
        "cross_case_syndicate_links": linked_cases or [],
        "conversation_transcript": messages,
        "audit_trail": audit_logs,
        "integrity_checks": {
            "message_hashes": msg_verification,
            "audit_hash_chain": chain_verification,
        },
        "disclaimer": (
            "Synthetic/demo prototype output generated locally. Advisory legal mapping "
            "must be reviewed and signed by a competent Police Officer before judicial submission."
        ),
    }

    canonical = json.dumps(core_payload, sort_keys=True, ensure_ascii=False)
    dossier_sha256 = compute_sha256(canonical)
    core_payload["integrity_seal"] = {
        "algorithm": "SHA-256",
        "dossier_sha256": dossier_sha256,
        "certificate_note": (
            "This SHA-256 digest seals the electronic dossier state at export time "
            "for chain-of-custody verification aligned with Section 63, Bharatiya Sakshya Adhiniyam, 2023."
        ),
    }
    return core_payload


def dossier_to_markdown(dossier: dict[str, Any]) -> str:
    """Render an evidentiary dossier dictionary as formatted Markdown."""
    meta = dossier["case_metadata"]
    seal = dossier["integrity_seal"]
    lines = [
        "# SENTINELTRAP AI — COURT-READY EVIDENTIARY DOSSIER",
        f"**Agency:** {dossier['agency']}  ",
        f"**Standard:** {dossier['standard']}  ",
        f"**Exported (UTC):** `{dossier['exported_at_utc']}`  ",
        f"**Dossier Integrity Seal (SHA-256):** `{seal['dossier_sha256']}`",
        "",
        "---",
        "## 1. Case Metadata",
        f"- **Case ID:** `{meta['case_id']}`",
        f"- **Platform:** {meta['platform']}",
        f"- **Honeypot Persona:** `{meta['persona_used']}`",
        f"- **Detected Language:** {meta['language_detected']}",
        f"- **Scam Classification:** `{meta['scam_type']}`",
        f"- **Risk Score:** **{meta['risk_score']} / 100** (`{meta['risk_level']}`)",
        f"- **Status:** `{meta['status']}` | **Kill-Switch:** `{meta['kill_switch']}`",
        f"- **HITL Officer Verified:** `{meta['hitl_verified']}` ({meta.get('verified_by') or 'Pending'})",
    ]
    if meta.get("officer_notes"):
        lines.append(f"- **Officer Notes:** {meta['officer_notes']}")

    lines.extend(["", "## 2. Legal Section Mapping (BNS 2023 / IT Act / Legacy IPC)"])
    if dossier["legal_mappings"]:
        lines.append("| Section | Act | Title | Legacy IPC Note |")
        lines.append("|---|---|---|---|")
        for sec in dossier["legal_mappings"]:
            lines.append(
                f"| **{sec.get('section_code', '')}** | {sec.get('act', '')} | "
                f"{sec.get('title', '')} | {sec.get('ipc_equivalent', 'N/A')} |"
            )
    else:
        lines.append("_No legal sections mapped yet._")

    lines.extend(["", "## 3. Extracted Indicators of Compromise (IoCs)"])
    if dossier["extracted_iocs"]:
        lines.append("| Type | Value | Confidence | Captured (UTC) |")
        lines.append("|---|---|---|---|")
        for ioc in dossier["extracted_iocs"]:
            lines.append(
                f"| `{ioc['ioc_type']}` | `{ioc['value']}` | {ioc['confidence']:.2f} | {ioc['timestamp']} |"
            )
    else:
        lines.append("_No IoCs extracted yet._")

    lines.extend(["", "## 4. Cross-Case Syndicate Correlation"])
    if dossier["cross_case_syndicate_links"]:
        for link in dossier["cross_case_syndicate_links"]:
            lines.append(
                f"- Shared **{link.get('ioc_type')}** `{link.get('value')}` "
                f"linked with case `{link.get('linked_case_id')}` "
                f"({link.get('linked_platform')} / {link.get('linked_risk_level')})"
            )
    else:
        lines.append("_No cross-case syndicate overlaps detected._")

    lines.extend(["", "## 5. Verified Conversation Transcript"])
    for idx, msg in enumerate(dossier["conversation_transcript"], start=1):
        lines.append(f"### Turn {idx} — {msg['sender']} (`{msg['timestamp']}`)")
        lines.append(f"> {msg['content']}")
        lines.append(f"- **SHA-256:** `{msg['sha256_hash']}`")
        lines.append("")

    lines.extend(["## 6. Tamper-Evident Audit Log Chain"])
    lines.append("| Timestamp | Actor | Action | Prev Hash | Current Hash |")
    lines.append("|---|---|---|---|---|")
    for log in dossier["audit_trail"]:
        lines.append(
            f"| {log['timestamp']} | `{log['actor']}` | {log['action']} | "
            f"`{log['prev_hash'][:12]}…` | `{log['current_hash'][:12]}…` |"
        )

    checks = dossier["integrity_checks"]
    lines.extend(
        [
            "",
            "## 7. Section 63 Integrity Verification Summary",
            f"- **Message Hash Verification:** `{'PASS' if checks['message_hashes']['valid'] else 'FAIL'}` ({checks['message_hashes']['checked_messages']} checked)",
            f"- **Audit Hash Chain Verification:** `{'PASS' if checks['audit_hash_chain']['valid'] else 'FAIL'}` ({checks['audit_hash_chain']['checked_entries']} entries)",
            "",
            f"> **Disclaimer:** {dossier['disclaimer']}",
        ]
    )
    return "\n".join(lines)


def dossier_to_html(dossier: dict[str, Any]) -> str:
    """Render an evidentiary dossier dictionary as printable dark/clean court-ready HTML."""
    meta = dossier["case_metadata"]
    seal = dossier["integrity_seal"]
    checks = dossier["integrity_checks"]

    esc = html.escape
    legal_rows = "".join(
        f"<tr><td><strong>{esc(str(s.get('section_code', '')))}</strong></td>"
        f"<td>{esc(str(s.get('act', '')))}</td>"
        f"<td>{esc(str(s.get('title', '')))}</td>"
        f"<td>{esc(str(s.get('ipc_equivalent', 'N/A')))}</td></tr>"
        for s in dossier["legal_mappings"]
    ) or "<tr><td colspan='4'>No legal sections mapped.</td></tr>"

    ioc_rows = "".join(
        f"<tr><td><code>{esc(str(i['ioc_type']))}</code></td>"
        f"<td><code>{esc(str(i['value']))}</code></td>"
        f"<td>{i['confidence']:.2f}</td>"
        f"<td>{esc(str(i['timestamp']))}</td></tr>"
        for i in dossier["extracted_iocs"]
    ) or "<tr><td colspan='4'>No IoCs extracted.</td></tr>"

    msg_blocks = "".join(
        f"<div class='msg {esc(m['sender'].lower())}'>"
        f"<div class='meta'><strong>{esc(m['sender'])}</strong> &middot; {esc(m['timestamp'])}</div>"
        f"<p>{esc(m['content'])}</p>"
        f"<div class='hash'>SHA-256: <code>{esc(m['sha256_hash'])}</code></div></div>"
        for m in dossier["conversation_transcript"]
    )

    audit_rows = "".join(
        f"<tr><td>{esc(a['timestamp'])}</td><td>{esc(a['actor'])}</td>"
        f"<td>{esc(a['action'])}</td>"
        f"<td><code>{esc(a['prev_hash'][:14])}…</code></td>"
        f"<td><code>{esc(a['current_hash'][:14])}…</code></td></tr>"
        for a in dossier["audit_trail"]
    )

    link_items = "".join(
        f"<li>Shared <strong>{esc(str(l.get('ioc_type')))}</strong> "
        f"<code>{esc(str(l.get('value')))}</code> &harr; Case "
        f"<code>{esc(str(l.get('linked_case_id')))}</code> "
        f"({esc(str(l.get('linked_platform')))} / {esc(str(l.get('linked_risk_level')))})</li>"
        for l in dossier["cross_case_syndicate_links"]
    ) or "<li>No cross-case syndicate overlaps detected.</li>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>SentinelTrap AI Dossier - {esc(meta['case_id'])}</title>
<style>
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #f4f6f9; color: #111827; margin: 24px; line-height: 1.5; }}
  .sheet {{ max-width: 960px; margin: auto; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 32px; }}
  .banner {{ background: #0b192c; color: #f8fafc; padding: 20px 24px; border-radius: 6px; border-left: 6px solid #d97706; }}
  .banner h1 {{ margin: 0 0 6px; font-size: 22px; letter-spacing: 0.4px; }}
  .banner p {{ margin: 2px 0; font-size: 13px; color: #cbd5e1; }}
  h2 {{ color: #0b192c; border-bottom: 2px solid #e2e8f0; padding-bottom: 4px; margin-top: 26px; font-size: 16px; }}
  .grid {{ display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px 24px; font-size: 14px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 8px; font-size: 13px; }}
  th, td {{ border: 1px solid #cbd5e1; padding: 8px 10px; text-align: left; }}
  th {{ background: #f1f5f9; color: #0f172a; }}
  .msg {{ border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 14px; margin-bottom: 10px; }}
  .msg.scammer {{ border-left: 4px solid #dc2626; background: #fef2f2; }}
  .msg.honeypot {{ border-left: 4px solid #2563eb; background: #eff6ff; }}
  .msg .meta {{ font-size: 12px; color: #475569; }}
  .msg .hash {{ font-size: 11px; color: #334155; word-break: break-all; }}
  .seal {{ background: #ecfdf5; border: 1px solid #10b981; border-radius: 6px; padding: 12px 16px; margin-top: 20px; word-break: break-all; font-size: 13px; }}
  code {{ background: #f1f5f9; padding: 1px 4px; border-radius: 3px; font-size: 12px; }}
  .disclaimer {{ margin-top: 18px; font-size: 12px; color: #475569; font-style: italic; }}
</style>
</head>
<body>
<div class="sheet">
  <div class="banner">
    <h1>SENTINELTRAP AI — EVIDENTIARY DOSSIER</h1>
    <p>{esc(dossier['agency'])} &middot; {esc(dossier['standard'])}</p>
    <p>Exported (UTC): {esc(dossier['exported_at_utc'])}</p>
  </div>

  <h2>1. Case Summary</h2>
  <div class="grid">
    <div><strong>Case ID:</strong> <code>{esc(str(meta['case_id']))}</code></div>
    <div><strong>Platform:</strong> {esc(str(meta['platform']))}</div>
    <div><strong>Scam Type:</strong> <code>{esc(str(meta['scam_type']))}</code></div>
    <div><strong>Risk Score:</strong> <strong>{meta['risk_score']}/100 ({esc(str(meta['risk_level']))})</strong></div>
    <div><strong>Persona Used:</strong> <code>{esc(str(meta['persona_used']))}</code></div>
    <div><strong>Detected Language:</strong> {esc(str(meta['language_detected']))}</div>
    <div><strong>Status:</strong> {esc(str(meta['status']))}</div>
    <div><strong>HITL Verified:</strong> {'YES' if meta['hitl_verified'] else 'PENDING'} ({esc(str(meta.get('verified_by') or '—'))})</div>
  </div>
  <p><strong>Officer Notes:</strong> {esc(str(meta.get('officer_notes') or 'None recorded.'))}</p>

  <h2>2. Legal Section Mapping (BNS 2023 / IT Act / IPC Cross-Ref)</h2>
  <table><thead><tr><th>Section</th><th>Act</th><th>Title</th><th>Legacy IPC Note</th></tr></thead><tbody>{legal_rows}</tbody></table>

  <h2>3. Extracted Indicators of Compromise (IoCs)</h2>
  <table><thead><tr><th>Type</th><th>Value</th><th>Confidence</th><th>Timestamp (UTC)</th></tr></thead><tbody>{ioc_rows}</tbody></table>

  <h2>4. Cross-Case Syndicate Correlation</h2>
  <ul>{link_items}</ul>

  <h2>5. Verified Conversation Transcript</h2>
  {msg_blocks}

  <h2>6. Tamper-Evident Audit Log Chain</h2>
  <table><thead><tr><th>Timestamp</th><th>Actor</th><th>Action</th><th>Prev Hash</th><th>Current Hash</th></tr></thead><tbody>{audit_rows}</tbody></table>

  <div class="seal">
    <strong>BSA 2023 Section 63 — Integrity Seal (SHA-256):</strong><br/>
    <code>{esc(seal['dossier_sha256'])}</code><br/>
    <span>Message Hash Check: <strong>{'PASS' if checks['message_hashes']['valid'] else 'FAIL'}</strong> ({checks['message_hashes']['checked_messages']} messages) &middot;
    Audit Chain Check: <strong>{'PASS' if checks['audit_hash_chain']['valid'] else 'FAIL'}</strong> ({checks['audit_hash_chain']['checked_entries']} entries)</span>
  </div>
  <p class="disclaimer">{esc(dossier['disclaimer'])}</p>
</div>
</body>
</html>"""


def _register_pdf_font() -> tuple[str, str, bool]:
    """Register a Unicode font (Tamil/Hindi capable) for ReportLab if available."""
    from pathlib import Path
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    candidates = [
        (r"C:\Windows\Fonts\Nirmala.ttc", 0, "NirmalaUI"),
        ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf", None, "NotoSans"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", None, "DejaVuSans"),
    ]
    for path_str, sub_idx, font_name in candidates:
        fp = Path(path_str)
        if not fp.exists():
            continue
        try:
            if font_name not in pdfmetrics.getRegisteredFontNames():
                if sub_idx is not None:
                    pdfmetrics.registerFont(TTFont(font_name, str(fp), subfontIndex=sub_idx))
                else:
                    pdfmetrics.registerFont(TTFont(font_name, str(fp)))
            return font_name, font_name, True
        except Exception:
            continue
    return "Helvetica", "Helvetica-Bold", False


def _safe_pdf_text(value: Any, unicode_ok: bool) -> str:
    """Escape XML entities for ReportLab Paragraph and sanitize if fallback font is used."""
    raw = str(value if value is not None else "")
    if not unicode_ok:
        raw = raw.encode("latin-1", errors="replace").decode("latin-1")
    return html.escape(raw)


def dossier_to_pdf(dossier: dict[str, Any]) -> bytes:
    """Render a Court-Ready Evidentiary Dossier as downloadable PDF bytes (BSA 2023 Sec. 63)."""
    from io import BytesIO
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (
        Paragraph,
        SimpleDocTemplate,
        Spacer,
        Table,
        TableStyle,
    )

    body_font, bold_font, unicode_ok = _register_pdf_font()
    tx = lambda v: _safe_pdf_text(v, unicode_ok)

    meta = dossier["case_metadata"]
    seal = dossier["integrity_seal"]
    checks = dossier["integrity_checks"]

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"SentinelTrap AI Dossier - {meta['case_id']}",
        author="SentinelTrap AI - TN Police Cyber Crime Wing",
    )

    navy = colors.HexColor("#0B192C")
    amber = colors.HexColor("#D97706")
    slate_bg = colors.HexColor("#F1F5F9")
    border_col = colors.HexColor("#CBD5E1")
    red_bg = colors.HexColor("#FEF2F2")
    red_bar = colors.HexColor("#DC2626")
    blue_bg = colors.HexColor("#EFF6FF")
    blue_bar = colors.HexColor("#2563EB")
    green_bg = colors.HexColor("#ECFDF5")
    green_bar = colors.HexColor("#10B981")

    s_title = ParagraphStyle(
        "Title", fontName=bold_font, fontSize=16, leading=20, textColor=colors.white
    )
    s_sub = ParagraphStyle(
        "Sub", fontName=body_font, fontSize=8.5, leading=12, textColor=colors.HexColor("#CBD5E1")
    )
    s_h2 = ParagraphStyle(
        "H2",
        fontName=bold_font,
        fontSize=11,
        leading=14,
        textColor=navy,
        spaceBefore=11,
        spaceAfter=4,
    )
    s_body = ParagraphStyle(
        "Body", fontName=body_font, fontSize=8.5, leading=12, textColor=colors.HexColor("#111827")
    )
    s_small = ParagraphStyle(
        "Small", fontName=body_font, fontSize=7.2, leading=9.5, textColor=colors.HexColor("#334155")
    )
    s_th = ParagraphStyle(
        "TH", fontName=bold_font, fontSize=8, leading=10.5, textColor=colors.HexColor("#0F172A")
    )

    story: list[Any] = []

    # Dark-navy Police Command Header Banner
    banner_tbl = Table(
        [
            [Paragraph(tx("SENTINELTRAP AI — EVIDENTIARY DOSSIER"), s_title)],
            [Paragraph(tx(f"{dossier['agency']}  |  {dossier['standard']}"), s_sub)],
            [Paragraph(tx(f"Exported (UTC): {dossier['exported_at_utc']}"), s_sub)],
        ],
        colWidths=[doc.width],
    )
    banner_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), navy),
                ("LINEBEFORE", (0, 0), (0, -1), 5, amber),
                ("LEFTPADDING", (0, 0), (-1, -1), 12),
                ("RIGHTPADDING", (0, 0), (-1, -1), 12),
                ("TOPPADDING", (0, 0), (0, 0), 10),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 10),
                ("TOPPADDING", (0, 1), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -2), 1),
            ]
        )
    )
    story.append(banner_tbl)
    story.append(Spacer(1, 8))

    # 1. Case Metadata Summary
    story.append(Paragraph(tx("1. Case Summary"), s_h2))
    meta_rows = [
        [
            Paragraph(tx(f"<b>Case ID:</b> {meta['case_id']}"), s_body),
            Paragraph(tx(f"<b>Platform:</b> {meta['platform']}"), s_body),
        ],
        [
            Paragraph(tx(f"<b>Scam Type:</b> {meta['scam_type']}"), s_body),
            Paragraph(tx(f"<b>Risk Score:</b> {meta['risk_score']}/100 ({meta['risk_level']})"), s_body),
        ],
        [
            Paragraph(tx(f"<b>Persona Used:</b> {meta['persona_used']}"), s_body),
            Paragraph(tx(f"<b>Detected Language:</b> {meta['language_detected']}"), s_body),
        ],
        [
            Paragraph(tx(f"<b>Status:</b> {meta['status']}"), s_body),
            Paragraph(
                tx(
                    f"<b>HITL Verified:</b> {'YES' if meta['hitl_verified'] else 'PENDING'} "
                    f"({meta.get('verified_by') or '—'})"
                ),
                s_body,
            ),
        ],
    ]
    meta_tbl = Table(meta_rows, colWidths=[doc.width * 0.56, doc.width * 0.44])
    meta_tbl.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F8FAFC")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 7),
                ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    story.append(meta_tbl)
    story.append(Spacer(1, 4))
    story.append(
        Paragraph(
            tx(f"<b>Officer Notes:</b> {meta.get('officer_notes') or 'None recorded.'}"),
            s_body,
        )
    )

    # 2. Legal Section Mapping
    story.append(Paragraph(tx("2. Legal Section Mapping (BNS 2023 / IT Act / IPC Cross-Ref)"), s_h2))
    legal_data = [
        [
            Paragraph(tx("Section"), s_th),
            Paragraph(tx("Act"), s_th),
            Paragraph(tx("Title"), s_th),
            Paragraph(tx("Legacy IPC Note"), s_th),
        ]
    ]
    for sec in dossier["legal_mappings"]:
        legal_data.append(
            [
                Paragraph(tx(sec.get("section_code", "")), s_body),
                Paragraph(tx(sec.get("act", "")), s_small),
                Paragraph(tx(sec.get("title", "")), s_small),
                Paragraph(tx(sec.get("ipc_equivalent", "N/A")), s_small),
            ]
        )
    if len(legal_data) == 1:
        legal_data.append([Paragraph(tx("No legal sections mapped."), s_body), "", "", ""])
    legal_tbl = Table(
        legal_data,
        colWidths=[doc.width * 0.16, doc.width * 0.24, doc.width * 0.38, doc.width * 0.22],
        repeatRows=1,
    )
    legal_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), slate_bg),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(legal_tbl)

    # 3. Extracted IoCs
    story.append(Paragraph(tx("3. Extracted Indicators of Compromise (IoCs)"), s_h2))
    ioc_data = [
        [
            Paragraph(tx("Type"), s_th),
            Paragraph(tx("Value"), s_th),
            Paragraph(tx("Conf."), s_th),
            Paragraph(tx("Captured (UTC)"), s_th),
        ]
    ]
    for ioc in dossier["extracted_iocs"]:
        ioc_data.append(
            [
                Paragraph(tx(ioc["ioc_type"]), s_small),
                Paragraph(tx(ioc["value"]), s_small),
                Paragraph(tx(f"{ioc['confidence']:.2f}"), s_small),
                Paragraph(tx(ioc["timestamp"]), s_small),
            ]
        )
    if len(ioc_data) == 1:
        ioc_data.append([Paragraph(tx("No IoCs extracted."), s_body), "", "", ""])
    ioc_tbl = Table(
        ioc_data,
        colWidths=[doc.width * 0.18, doc.width * 0.42, doc.width * 0.09, doc.width * 0.31],
        repeatRows=1,
    )
    ioc_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), slate_bg),
                ("GRID", (0, 0), (-1, -1), 0.5, border_col),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    story.append(ioc_tbl)

    # 4. Cross-Case Syndicate Correlation
    story.append(Paragraph(tx("4. Cross-Case Syndicate Correlation"), s_h2))
    links = dossier.get("cross_case_syndicate_links", [])
    if links:
        for lk in links:
            story.append(
                Paragraph(
                    tx(
                        f"• Shared {lk.get('ioc_type')}: {lk.get('value')} "
                        f"↔ Case {lk.get('linked_case_id')} "
                        f"({lk.get('linked_platform')} / {lk.get('linked_risk_level')})"
                    ),
                    s_body,
                )
            )
    else:
        story.append(Paragraph(tx("No cross-case syndicate overlaps detected."), s_body))

    # 5. Verified Conversation Transcript
    story.append(Paragraph(tx("5. Verified Conversation Transcript (SHA-256 Hashed)"), s_h2))
    for idx, msg in enumerate(dossier["conversation_transcript"], start=1):
        is_scammer = msg["sender"] == "SCAMMER"
        bg = red_bg if is_scammer else blue_bg
        bar = red_bar if is_scammer else blue_bar
        card = Table(
            [
                [Paragraph(tx(f"<b>Turn {idx} · {msg['sender']}</b>  ({msg['timestamp']})"), s_small)],
                [Paragraph(tx(msg["content"]), s_body)],
                [Paragraph(tx(f"SHA-256: {msg['sha256_hash']}"), s_small)],
            ],
            colWidths=[doc.width],
        )
        card.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, -1), bg),
                    ("LINEBEFORE", (0, 0), (0, -1), 3.5, bar),
                    ("BOX", (0, 0), (-1, -1), 0.4, border_col),
                    ("LEFTPADDING", (0, 0), (-1, -1), 8),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                    ("TOPPADDING", (0, 0), (0, 0), 4),
                    ("BOTTOMPADDING", (0, -1), (-1, -1), 4),
                    ("TOPPADDING", (0, 1), (-1, -1), 1),
                    ("BOTTOMPADDING", (0, 0), (-1, -2), 1),
                ]
            )
        )
        story.append(card)
        story.append(Spacer(1, 4))

    # 6. Tamper-Evident Audit Log Chain
    story.append(Paragraph(tx("6. Tamper-Evident Audit Log Hash Chain"), s_h2))
    audit_data = [
        [
            Paragraph(tx("Timestamp"), s_th),
            Paragraph(tx("Actor"), s_th),
            Paragraph(tx("Action"), s_th),
            Paragraph(tx("Prev Hash"), s_th),
            Paragraph(tx("Current Hash"), s_th),
        ]
    ]
    for log in dossier["audit_trail"]:
        audit_data.append(
            [
                Paragraph(tx(log["timestamp"][:19]), s_small),
                Paragraph(tx(log["actor"]), s_small),
                Paragraph(tx(log["action"]), s_small),
                Paragraph(tx(f"{log['prev_hash'][:10]}…"), s_small),
                Paragraph(tx(f"{log['current_hash'][:10]}…"), s_small),
            ]
        )
    audit_tbl = Table(
        audit_data,
        colWidths=[
            doc.width * 0.18,
            doc.width * 0.10,
            doc.width * 0.44,
            doc.width * 0.14,
            doc.width * 0.14,
        ],
        repeatRows=1,
    )
    audit_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), slate_bg),
                ("GRID", (0, 0), (-1, -1), 0.4, border_col),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(audit_tbl)
    story.append(Spacer(1, 10))

    # BSA 2023 Section 63 Integrity Seal Box
    msg_status = "PASS" if checks["message_hashes"]["valid"] else "FAIL"
    chain_status = "PASS" if checks["audit_hash_chain"]["valid"] else "FAIL"
    seal_tbl = Table(
        [
            [Paragraph(tx("<b>BSA 2023 Section 63 — Integrity Seal (SHA-256)</b>"), s_body)],
            [Paragraph(tx(seal["dossier_sha256"]), s_small)],
            [
                Paragraph(
                    tx(
                        f"Message Hash Check: {msg_status} ({checks['message_hashes']['checked_messages']} msgs)  |  "
                        f"Audit Chain Check: {chain_status} ({checks['audit_hash_chain']['checked_entries']} entries)"
                    ),
                    s_small,
                )
            ],
        ],
        colWidths=[doc.width],
    )
    seal_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), green_bg),
                ("BOX", (0, 0), (-1, -1), 1.0, green_bar),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (0, 0), 7),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 7),
                ("TOPPADDING", (0, 1), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -2), 1),
            ]
        )
    )
    story.append(seal_tbl)
    story.append(Spacer(1, 6))
    story.append(Paragraph(tx(dossier["disclaimer"]), s_small))

    doc.build(story)
    return buf.getvalue()
