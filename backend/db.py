"""SQLite relational database schema and CRUD operations for SentinelTrap AI."""

from __future__ import annotations

import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Generator, Optional

from backend.config import settings


def utc_now_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


def get_db_path() -> Path:
    """Ensure parent directory exists and return resolved SQLite DB path."""
    path = settings.DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    """Provide a SQLite connection with row dictionary access and FK enforcement."""
    conn = sqlite3.connect(str(get_db_path()), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Initialize the 4 required SentinelTrap AI SQLite tables."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS cases (
                case_id TEXT PRIMARY KEY,
                platform TEXT NOT NULL DEFAULT 'Simulator',
                persona_used TEXT NOT NULL DEFAULT 'cautious_citizen',
                language_detected TEXT NOT NULL DEFAULT 'English',
                scam_type TEXT NOT NULL DEFAULT 'unknown',
                risk_score INTEGER NOT NULL DEFAULT 1,
                risk_level TEXT NOT NULL DEFAULT 'LOW',
                status TEXT NOT NULL DEFAULT 'ACTIVE',
                hitl_verified INTEGER NOT NULL DEFAULT 0,
                kill_switch INTEGER NOT NULL DEFAULT 0,
                legal_sections_json TEXT NOT NULL DEFAULT '[]',
                risk_breakdown_json TEXT NOT NULL DEFAULT '{}',
                officer_notes TEXT NOT NULL DEFAULT '',
                verified_by TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                msg_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                sender TEXT NOT NULL CHECK(sender IN ('SCAMMER', 'HONEYPOT')),
                content TEXT NOT NULL,
                sha256_hash TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS extracted_iocs (
                ioc_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                ioc_type TEXT NOT NULL CHECK(
                    ioc_type IN ('UPI', 'PHONE', 'BANK_ACCOUNT', 'IFSC', 'URL', 'CRYPTO_WALLET')
                ),
                value TEXT NOT NULL,
                confidence REAL NOT NULL DEFAULT 0.9,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                log_id TEXT PRIMARY KEY,
                case_id TEXT NOT NULL,
                actor TEXT NOT NULL CHECK(actor IN ('SYSTEM', 'OFFICER')),
                action TEXT NOT NULL,
                prev_hash TEXT NOT NULL,
                current_hash TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                FOREIGN KEY (case_id) REFERENCES cases(case_id) ON DELETE CASCADE
            );

            CREATE INDEX IF NOT EXISTS idx_messages_case_id ON messages(case_id);
            CREATE INDEX IF NOT EXISTS idx_iocs_case_id ON extracted_iocs(case_id);
            CREATE INDEX IF NOT EXISTS idx_iocs_value ON extracted_iocs(value);
            CREATE INDEX IF NOT EXISTS idx_audit_case_id ON audit_logs(case_id);
            """
        )


def _deserialize_case(row: sqlite3.Row) -> dict[str, Any]:
    """Convert a SQLite case row into a clean Python dictionary."""
    data = dict(row)
    data["hitl_verified"] = bool(data.get("hitl_verified", 0))
    data["kill_switch"] = bool(data.get("kill_switch", 0))
    try:
        data["legal_sections"] = json.loads(data.pop("legal_sections_json", "[]") or "[]")
    except json.JSONDecodeError:
        data["legal_sections"] = []
    try:
        data["risk_breakdown"] = json.loads(data.pop("risk_breakdown_json", "{}") or "{}")
    except json.JSONDecodeError:
        data["risk_breakdown"] = {}
    return data


def create_case(
    platform: str = "Simulator",
    persona_used: str = "cautious_citizen",
    language_detected: str = "English",
    scam_type: str = "unknown",
    case_id: Optional[str] = None,
) -> dict[str, Any]:
    """Create a new honeypot investigation case and return it."""
    cid = case_id or str(uuid.uuid4())
    now = utc_now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO cases (
                case_id, platform, persona_used, language_detected, scam_type,
                risk_score, risk_level, status, hitl_verified, kill_switch,
                legal_sections_json, risk_breakdown_json, officer_notes,
                verified_by, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                cid,
                platform,
                persona_used,
                language_detected,
                scam_type,
                1,
                "LOW",
                "ACTIVE",
                0,
                0,
                "[]",
                "{}",
                "",
                None,
                now,
                now,
            ),
        )
    return get_case(cid)  # type: ignore[return-value]


def get_case(case_id: str) -> Optional[dict[str, Any]]:
    """Fetch a single case record by ID."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM cases WHERE case_id = ?", (case_id,)).fetchone()
    return _deserialize_case(row) if row else None


def list_cases(sort_by_risk: bool = True) -> list[dict[str, Any]]:
    """Return all cases sorted by risk_score DESC (default), plus message/IoC counts."""
    order_clause = "c.risk_score DESC, c.updated_at DESC" if sort_by_risk else "c.updated_at DESC"
    with get_connection() as conn:
        rows = conn.execute(
            f"""
            SELECT c.*,
                   (SELECT COUNT(*) FROM messages m WHERE m.case_id = c.case_id) AS message_count,
                   (SELECT COUNT(*) FROM extracted_iocs i WHERE i.case_id = c.case_id) AS ioc_count
            FROM cases c
            ORDER BY {order_clause}
            """
        ).fetchall()
    return [_deserialize_case(row) for row in rows]


def update_case(case_id: str, **fields: Any) -> Optional[dict[str, Any]]:
    """Update allowed fields on a case record."""
    allowed = {
        "platform",
        "persona_used",
        "language_detected",
        "scam_type",
        "risk_score",
        "risk_level",
        "status",
        "hitl_verified",
        "kill_switch",
        "legal_sections",
        "risk_breakdown",
        "officer_notes",
        "verified_by",
    }
    updates: list[str] = []
    params: list[Any] = []

    for key, val in fields.items():
        if key not in allowed:
            continue
        if key == "legal_sections":
            updates.append("legal_sections_json = ?")
            params.append(json.dumps(val, ensure_ascii=False))
        elif key == "risk_breakdown":
            updates.append("risk_breakdown_json = ?")
            params.append(json.dumps(val, ensure_ascii=False))
        elif key in ("hitl_verified", "kill_switch"):
            updates.append(f"{key} = ?")
            params.append(1 if val else 0)
        else:
            updates.append(f"{key} = ?")
            params.append(val)

    if not updates:
        return get_case(case_id)

    updates.append("updated_at = ?")
    params.append(utc_now_iso())
    params.append(case_id)

    with get_connection() as conn:
        conn.execute(
            f"UPDATE cases SET {', '.join(updates)} WHERE case_id = ?",
            tuple(params),
        )
    return get_case(case_id)


def add_message(
    case_id: str,
    sender: str,
    content: str,
    sha256_hash: str,
    timestamp: Optional[str] = None,
) -> dict[str, Any]:
    """Insert a hashed conversation message into the messages table."""
    msg_id = str(uuid.uuid4())
    ts = timestamp or utc_now_iso()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO messages (msg_id, case_id, sender, content, sha256_hash, timestamp)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (msg_id, case_id, sender, content, sha256_hash, ts),
        )
        conn.execute("UPDATE cases SET updated_at = ? WHERE case_id = ?", (ts, case_id))
    return {
        "msg_id": msg_id,
        "case_id": case_id,
        "sender": sender,
        "content": content,
        "sha256_hash": sha256_hash,
        "timestamp": ts,
    }


def get_messages(case_id: str) -> list[dict[str, Any]]:
    """Retrieve chronological message transcript for a case."""
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT * FROM messages
            WHERE case_id = ?
            ORDER BY timestamp ASC, rowid ASC
            """,
            (case_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def add_iocs(case_id: str, iocs: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Insert newly discovered IoCs for a case, deduplicating by (case_id, ioc_type, value)."""
    inserted: list[dict[str, Any]] = []
    if not iocs:
        return inserted

    with get_connection() as conn:
        existing_rows = conn.execute(
            "SELECT ioc_type, value FROM extracted_iocs WHERE case_id = ?",
            (case_id,),
        ).fetchall()
        existing = {(r["ioc_type"], r["value"].lower()) for r in existing_rows}

        for item in iocs:
            ioc_type = item["ioc_type"]
            value = str(item["value"]).strip()
            confidence = float(item.get("confidence", 0.9))
            key = (ioc_type, value.lower())
            if not value or key in existing:
                continue
            ioc_id = str(uuid.uuid4())
            ts = utc_now_iso()
            conn.execute(
                """
                INSERT INTO extracted_iocs (ioc_id, case_id, ioc_type, value, confidence, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (ioc_id, case_id, ioc_type, value, confidence, ts),
            )
            existing.add(key)
            inserted.append(
                {
                    "ioc_id": ioc_id,
                    "case_id": case_id,
                    "ioc_type": ioc_type,
                    "value": value,
                    "confidence": confidence,
                    "timestamp": ts,
                }
            )
    return inserted


def get_iocs(case_id: str) -> list[dict[str, Any]]:
    """Retrieve all extracted IoCs for a given case."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM extracted_iocs WHERE case_id = ? ORDER BY timestamp ASC, rowid ASC",
            (case_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_all_iocs() -> list[dict[str, Any]]:
    """Retrieve all extracted IoCs across all cases for graph correlation."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM extracted_iocs ORDER BY timestamp ASC, rowid ASC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_last_audit_log(case_id: str) -> Optional[dict[str, Any]]:
    """Return the most recent audit log entry for hash-chain linkage."""
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT * FROM audit_logs
            WHERE case_id = ?
            ORDER BY rowid DESC
            LIMIT 1
            """,
            (case_id,),
        ).fetchone()
    return dict(row) if row else None


def add_audit_log(
    case_id: str,
    actor: str,
    action: str,
    prev_hash: str,
    current_hash: str,
    timestamp: str,
) -> dict[str, Any]:
    """Append a tamper-evident chained audit log entry."""
    log_id = str(uuid.uuid4())
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO audit_logs (log_id, case_id, actor, action, prev_hash, current_hash, timestamp)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (log_id, case_id, actor, action, prev_hash, current_hash, timestamp),
        )
    return {
        "log_id": log_id,
        "case_id": case_id,
        "actor": actor,
        "action": action,
        "prev_hash": prev_hash,
        "current_hash": current_hash,
        "timestamp": timestamp,
    }


def get_audit_logs(case_id: str) -> list[dict[str, Any]]:
    """Retrieve chronological chained audit trail for a case."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM audit_logs WHERE case_id = ? ORDER BY rowid ASC",
            (case_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def get_case_detail(case_id: str) -> Optional[dict[str, Any]]:
    """Return complete case file including transcript, IoCs, and chained audit logs."""
    case = get_case(case_id)
    if not case:
        return None
    case["messages"] = get_messages(case_id)
    case["iocs"] = get_iocs(case_id)
    case["audit_logs"] = get_audit_logs(case_id)
    return case


def delete_case(case_id: str) -> bool:
    """Delete a synthetic/test case and cascade related records."""
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM cases WHERE case_id = ?", (case_id,))
    return cur.rowcount > 0
