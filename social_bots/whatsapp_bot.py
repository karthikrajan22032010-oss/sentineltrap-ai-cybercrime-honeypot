"""Sandboxed WhatsApp Cloud API webhook adapter for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class WhatsAppBotAdapter(BaseSocialBotAdapter):
    platform_key = "whatsapp"
    platform_name = "WhatsApp"
    token_env_var = "WHATSAPP_ACCESS_TOKEN"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        # Standard Meta WhatsApp Business Cloud API webhook shape
        try:
            entry = payload["entry"][0]["changes"][0]["value"]
            msg = entry["messages"][0]
            sender = str(msg.get("from", "wa_demo_sender"))
            text = str(msg.get("text", {}).get("body", "")).strip()
            if text:
                return sender, text
        except (KeyError, IndexError, TypeError):
            pass
        return self._fallback_parse(payload)

    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "messaging_product": "whatsapp",
            "to": sender_id,
            "type": "text",
            "text": {"body": reply_text},
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "entry": [
        {
            "changes": [
                {
                    "value": {
                        "messages": [
                            {
                                "from": "919000011122",
                                "text": {
                                    "body": "URGENT: Your bank KYC expired. Update at https://bit.ly/demo-wa-kyc or call 9000011122"
                                },
                            }
                        ]
                    }
                }
            ]
        }
    ]
}
