"""Sandboxed X (Twitter) DM webhook adapter for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class XBotAdapter(BaseSocialBotAdapter):
    platform_key = "x"
    platform_name = "X (Twitter)"
    token_env_var = "X_BEARER_TOKEN"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        try:
            evt = payload["direct_message_events"][0]
            mc = evt["message_create"]
            sender = str(mc.get("sender_id", "x_demo_sender"))
            text = str(mc["message_data"].get("text", "")).strip()
            if text:
                return sender, text
        except (KeyError, IndexError, TypeError):
            pass
        return self._fallback_parse(payload)

    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "event": {
                "type": "message_create",
                "message_create": {
                    "target": {"recipient_id": sender_id},
                    "message_data": {"text": reply_text},
                },
            },
            "platform": "x",
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "direct_message_events": [
        {
            "message_create": {
                "sender_id": "x_demo_user_77",
                "message_data": {
                    "text": "Sir urgent digital arrest warrant issued on your Aadhaar! Contact CBI helpline +919000055566"
                },
            }
        }
    ]
}
