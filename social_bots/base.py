"""Shared base adapter routing sandboxed social media messages to local FastAPI."""

from __future__ import annotations

import os
from abc import ABC, abstractmethod
from typing import Any

import httpx


class BaseSocialBotAdapter(ABC):
    """Abstract adapter normalizing inbound social platform webhooks to SentinelTrap AI."""

    platform_key: str = "simulator"
    platform_name: str = "Simulator"
    token_env_var: str = ""

    def __init__(self, backend_url: str | None = None) -> None:
        self.backend_url = (
            backend_url or os.getenv("BACKEND_URL", "http://127.0.0.1:8000")
        ).rstrip("/")

    @property
    def token_configured(self) -> bool:
        return bool(self.token_env_var and os.getenv(self.token_env_var, "").strip())

    @abstractmethod
    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        """Extract (external_sender_id, message_text) from a platform webhook payload."""

    @abstractmethod
    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        """Format SentinelTrap AI's honeypot reply into the platform's outbound payload."""

    def _fallback_parse(self, payload: dict[str, Any]) -> tuple[str, str]:
        """Support simple generic JSON format {'sender_id': ..., 'message': ...}."""
        sender = str(
            payload.get("sender_id")
            or payload.get("from")
            or payload.get("user_id")
            or "demo_sender"
        ).strip()
        text = str(
            payload.get("message")
            or payload.get("text")
            or payload.get("body")
            or ""
        ).strip()
        return sender, text

    def relay_to_backend(self, sender_id: str, message_text: str, case_id: str | None = None) -> dict[str, Any]:
        """Send normalized message to the local FastAPI /api/chat/simulate endpoint."""
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                f"{self.backend_url}/api/chat/simulate",
                json={
                    "message": message_text,
                    "case_id": case_id,
                    "platform": self.platform_name,
                },
            )
            resp.raise_for_status()
            return resp.json()
