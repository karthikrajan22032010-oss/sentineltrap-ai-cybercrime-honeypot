"""Automatic Local Disk Case Archive for SentinelTrap AI.

Whenever a case is created or modified in the web dashboard or API, this module
writes/updates its complete dossier files directly on the local disk:
    <EXPORTS_DIR>/case_<short_id>/
        ├── case_details.json
        ├── case_report.md
        ├── case_dossier.html
        └── case_dossier.pdf
and maintains `<EXPORTS_DIR>/INDEX.json` summarizing every archived case.
"""

from __future__ import annotations

import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend import db, forensics, graph_engine
from backend.config import settings


def get_exports_root() -> Path:
    """Ensure the exports root folder exists on local disk and return it."""
    root = settings.EXPORTS_DIR
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_case_folder(case_id: str) -> Path:
    """Return the local disk folder path for a specific case."""
    return get_exports_root() / f"case_{case_id[:8]}"


def _write_index() -> dict[str, Any]:
    """Rebuild exports/INDEX.json from the live SQLite database & archive folders."""
    root = get_exports_root()
    cases = db.list_cases(sort_by_risk=True)
    entries: list[dict[str, Any]] = []
    for c in cases:
        cid = c["case_id"]
        folder = root / f"case_{cid[:8]}"
        json_file = folder / "case_details.json"
        seal = ""
        if json_file.exists():
            try:
                seal = (
                    json.loads(json_file.read_text(encoding="utf-8"))
                    .get("integrity_seal", {})
                    .get("dossier_sha256", "")
                )
            except Exception:
                seal = ""
        files_info = []
        if folder.exists():
            for name in ("case_dossier.pdf", "case_dossier.html", "case_report.md", "case_details.json"):
                fp = folder / name
                if fp.exists():
                    files_info.append(
                        {"name": name, "path": str(fp), "size_bytes": fp.stat().st_size}
                    )
        entries.append(
            {
                "case_id": cid,
                "folder": str(folder),
                "platform": c.get("platform"),
                "language_detected": c.get("language_detected"),
                "scam_type": c.get("scam_type"),
                "risk_score": c.get("risk_score"),
                "risk_level": c.get("risk_level"),
                "status": c.get("status"),
                "hitl_verified": c.get("hitl_verified"),
                "kill_switch": c.get("kill_switch"),
                "updated_at": c.get("updated_at"),
                "dossier_sha256": seal,
                "files": files_info,
            }
        )

    index_payload = {
        "updated_at_utc": datetime.now(timezone.utc).isoformat(),
        "exports_dir": str(root),
        "total_cases": len(entries),
        "cases": entries,
    }
    (root / "INDEX.json").write_text(
        json.dumps(index_payload, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    return index_payload


def sync_case_to_disk(case_id: str, rebuild_index: bool = True) -> dict[str, Any]:
    """Save/overwrite a single case's JSON, Markdown, HTML, and PDF files on local disk."""
    detail = db.get_case_detail(case_id)
    if not detail:
        raise ValueError(f"Case not found: {case_id}")

    folder = get_case_folder(case_id)
    folder.mkdir(parents=True, exist_ok=True)

    linked = graph_engine.find_case_syndicate_links(case_id)
    dossier = forensics.build_evidentiary_dossier(detail, linked_cases=linked)

    json_bytes = json.dumps(dossier, indent=2, ensure_ascii=False).encode("utf-8")
    md_bytes = forensics.dossier_to_markdown(dossier).encode("utf-8")
    html_bytes = forensics.dossier_to_html(dossier).encode("utf-8")
    pdf_bytes = forensics.dossier_to_pdf(dossier)

    outputs = {
        "case_details.json": json_bytes,
        "case_report.md": md_bytes,
        "case_dossier.html": html_bytes,
        "case_dossier.pdf": pdf_bytes,
    }
    saved_files: list[dict[str, Any]] = []
    for filename, content in outputs.items():
        target = folder / filename
        target.write_bytes(content)
        saved_files.append({"name": filename, "path": str(target), "size_bytes": len(content)})

    if rebuild_index:
        _write_index()

    return {
        "case_id": case_id,
        "folder": str(folder),
        "dossier_sha256": dossier["integrity_seal"]["dossier_sha256"],
        "files": saved_files,
        "synced_at_utc": datetime.now(timezone.utc).isoformat(),
    }


def sync_all_cases_to_disk(prune_stale: bool = True) -> dict[str, Any]:
    """Sync every case in SQLite to local disk and optionally prune deleted case folders."""
    root = get_exports_root()
    cases = db.list_cases(sort_by_risk=True)
    active_folder_names = {f"case_{c['case_id'][:8]}" for c in cases}

    if prune_stale:
        for child in root.iterdir():
            if child.is_dir() and child.name.startswith("case_") and child.name not in active_folder_names:
                shutil.rmtree(child, ignore_errors=True)

    synced: list[dict[str, Any]] = []
    for c in cases:
        synced.append(sync_case_to_disk(c["case_id"], rebuild_index=False))

    index_payload = _write_index()
    return {
        "exports_dir": str(root),
        "synced_cases": len(synced),
        "updated_at_utc": index_payload["updated_at_utc"],
        "cases": synced,
    }


def get_archive_status() -> dict[str, Any]:
    """Inspect the local disk archive folder and return per-case file status."""
    root = get_exports_root()
    cases = db.list_cases(sort_by_risk=True)
    case_entries: list[dict[str, Any]] = []
    total_files = 0
    total_bytes = 0

    for c in cases:
        cid = c["case_id"]
        folder = root / f"case_{cid[:8]}"
        files_info: list[dict[str, Any]] = []
        if folder.exists():
            for fp in sorted(folder.iterdir()):
                if fp.is_file():
                    sz = fp.stat().st_size
                    total_files += 1
                    total_bytes += sz
                    files_info.append({"name": fp.name, "path": str(fp), "size_bytes": sz})
        case_entries.append(
            {
                "case_id": cid,
                "folder": str(folder),
                "exists": folder.exists() and len(files_info) == 4,
                "file_count": len(files_info),
                "files": files_info,
            }
        )

    return {
        "exports_dir": str(root),
        "index_file": str(root / "INDEX.json"),
        "total_cases": len(cases),
        "archived_case_folders": sum(1 for e in case_entries if e["exists"]),
        "total_files": total_files,
        "total_bytes": total_bytes,
        "cases": case_entries,
    }
