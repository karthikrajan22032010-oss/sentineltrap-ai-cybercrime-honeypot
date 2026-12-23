"""Central registry for all 7 sandboxed social media bot adapters."""

from __future__ import annotations

from typing import Any

from social_bots import (
    PLATFORMS,
    discord_bot,
    instagram_bot,
    messenger_bot,
    sms_bot,
    telegram_adapter,
    whatsapp_bot,
    x_bot,
)
from social_bots.base import BaseSocialBotAdapter

ADAPTER_REGISTRY: dict[str, BaseSocialBotAdapter] = {
    "telegram": telegram_adapter.TelegramWebhookAdapter(),
    "whatsapp": whatsapp_bot.WhatsAppBotAdapter(),
    "instagram": instagram_bot.InstagramBotAdapter(),
    "messenger": messenger_bot.MessengerBotAdapter(),
    "discord": discord_bot.DiscordBotAdapter(),
    "x": x_bot.XBotAdapter(),
    "sms": sms_bot.SMSBotAdapter(),
}

SAMPLE_PAYLOADS: dict[str, dict[str, Any]] = {
    "telegram": telegram_adapter.SAMPLE_PAYLOAD,
    "whatsapp": whatsapp_bot.SAMPLE_PAYLOAD,
    "instagram": instagram_bot.SAMPLE_PAYLOAD,
    "messenger": messenger_bot.SAMPLE_PAYLOAD,
    "discord": discord_bot.SAMPLE_PAYLOAD,
    "x": x_bot.SAMPLE_PAYLOAD,
    "sms": sms_bot.SAMPLE_PAYLOAD,
}


def get_bots_status() -> list[dict[str, Any]]:
    """Return status metadata for all registered sandboxed social media bots."""
    items: list[dict[str, Any]] = []
    for key, meta in PLATFORMS.items():
        adapter = ADAPTER_REGISTRY[key]
        items.append(
            {
                "platform_key": key,
                "display_name": meta["display_name"],
                "protocol": meta["protocol"],
                "adapter_file": meta["adapter_file"],
                "webhook_endpoint": f"/api/webhooks/{key}",
                "env_var": meta["env_var"],
                "token_configured": adapter.token_configured,
                "mode": "token_configured" if adapter.token_configured else "sandbox_webhook_ready",
                "sample_payload": SAMPLE_PAYLOADS.get(key, {}),
            }
        )
    return items
