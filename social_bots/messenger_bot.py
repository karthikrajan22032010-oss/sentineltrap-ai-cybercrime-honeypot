"""Sandboxed Facebook Messenger webhook adapter for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class MessengerBotAdapter(BaseSocialBotAdapter):
    platform_key = "messenger"
    platform_name = "Facebook Messenger"
    token_env_var = "MESSENGER_PAGE_TOKEN"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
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
            "platform": "messenger",
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "entry": [
        {
            "messaging": [
                {
                    "sender": {"id": "fb_demo_scammer_01"},
                    "message": {
                        "text": "Namaste sir, investment double scheme! Send 5000rs to UPI demo.vip@ybl or call +919000055566"
                    },
                }
            ]
        }
    ]
}
