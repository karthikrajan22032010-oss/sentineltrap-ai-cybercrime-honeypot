"""Sandboxed Telegram webhook adapter (complements polling script telegram_bot/bot.py)."""

from __future__ import annotations

from typing import Any

from social_bots.base import BaseSocialBotAdapter


class TelegramWebhookAdapter(BaseSocialBotAdapter):
    platform_key = "telegram"
    platform_name = "Telegram"
    token_env_var = "TELEGRAM_BOT_TOKEN"

    def parse_inbound(self, payload: dict[str, Any]) -> tuple[str, str]:
        msg = payload.get("message") or payload.get("edited_message")
        if isinstance(msg, dict) and msg.get("text"):
            chat_id = str((msg.get("chat") or {}).get("id") or (msg.get("from") or {}).get("id") or "tg_demo")
            return chat_id, str(msg["text"]).strip()
        return self._fallback_parse(payload)

    def format_outbound(self, sender_id: str, reply_text: str, result: dict[str, Any]) -> dict[str, Any]:
        return {
            "method": "sendMessage",
            "chat_id": sender_id,
            "text": reply_text,
            "platform": "telegram",
            "sentineltrap_sandbox": True,
            "case_id": result.get("case_id"),
        }


SAMPLE_PAYLOAD: dict[str, Any] = {
    "message": {
        "chat": {"id": 900011223},
        "text": "Hi bro, daily 3000rs part-time Google Maps task! Deposit 1000rs to demo.taskpay@okaxis",
    }
}
