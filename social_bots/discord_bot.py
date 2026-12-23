"""Sandboxed Discord Bot / Interaction webhook adapter for SentinelTrap AI."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class DiscordBotAdapter(BaseSocialBotAdapter):
    platform_key = "discord"
    platform_name = "Discord"
    token_env_var = "DISCORD_BOT_TOKEN"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        if isinstance(payload.get("author"), dict) and payload.get("content"):
            sender = str(payload["author"].get("id") or payload["author"].get("username") or "discord_demo")
            return sender, str(payload["content"]).strip()
        return self._fallback_parse(payload)

    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "channel_recipient_id": sender_id,
            "content": reply_text,
            "platform": "discord",
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "author": {"id": "discord_demo_991", "username": "AlphaCryptoVIP_Demo"},
    "content": "Join our VIP crypto pump server! Transfer 150 USDT (TRC20) to TDemoSynthWallet999999999999999999",
}
