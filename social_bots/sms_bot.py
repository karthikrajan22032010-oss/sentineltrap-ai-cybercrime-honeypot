"""Sandboxed SMS Gateway webhook adapter (Twilio-compatible) for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class SMSBotAdapter(BaseSocialBotAdapter):
    platform_key = "sms"
    platform_name = "SMS"
    token_env_var = "SMS_WEBHOOK_SECRET"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        if "From" in payload and "Body" in payload:
            return str(payload["From"]).strip(), str(payload["Body"]).strip()
        return self._fallback_parse(payload)

    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "To": sender_id,
            "Body": reply_text,
            "platform": "sms",
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "From": "+919000077788",
    "Body": "ALERT: Dear customer, electricity power disconnects tonight. Pay Rs 10 KYC fee at https://bit.ly/demo-eb-99",
}
