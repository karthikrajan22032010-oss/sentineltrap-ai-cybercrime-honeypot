"""Sandboxed Instagram DM (Meta Graph) webhook adapter for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class InstagramBotAdapter(BaseSocialBotAdapter):
    platform_key = "instagram"
    platform_name = "Instagram"
    token_env_var = "INSTAGRAM_ACCESS_TOKEN"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        # Meta Graph Instagram Messaging webhook shape
        try:
            event = payload["entry"][0]["messaging"][0]
            sender = str(event["sender"]["id"])
            text = str(event["message"].get("text", "")).strip()
            if text:
                return sender, text
        except (KeyError, IndexError, TypeError):
            pass
        return self._fallback_parse(payload)

    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "recipient": {"id": sender_id},
            "message": {"text": reply_text},
            "messaging_type": "RESPONSE",
            "platform": "instagram",
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "entry": [
        {
            "messaging": [
                {
                    "sender": {"id": "ig_demo_scammer_01"},
                    "message": {
                        "text": "Hi bro! Easy part-time Instagram reels like task, daily 4000 earn! Pay reg fee to demo.taskpay@okaxis"
                    },
                }
            ]
        }
    ]
}
