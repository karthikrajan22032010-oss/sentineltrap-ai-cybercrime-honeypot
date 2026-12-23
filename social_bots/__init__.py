"""Sandboxed multi-platform social media bot adapters for SentinelTrap AI.

All adapters connect exclusively to the local SentinelTrap AI FastAPI backend
for hackathon demos and synthetic testing. Never connect to unauthorized accounts
or live targets.
"""

from __future__ import annotations

from typing import Any

PLATFORMS: dict[str, dict[str, str]] = {
    "telegram": {
        "display_name": "Telegram",
        "adapter_file": "telegram_bot/bot.py",
        "env_var": "TELEGRAM_BOT_TOKEN",
        "protocol": "Bot API Polling / Local Webhook",
    },
    "whatsapp": {
        "display_name": "WhatsApp",
        "adapter_file": "social_bots/whatsapp_bot.py",
        "env_var": "WHATSAPP_ACCESS_TOKEN",
        "protocol": "WhatsApp Cloud API Webhook (Sandboxed)",
    },
    "instagram": {
        "display_name": "Instagram",
        "adapter_file": "social_bots/instagram_bot.py",
        "env_var": "INSTAGRAM_ACCESS_TOKEN",
        "protocol": "Meta Graph DM Webhook (Sandboxed)",
    },
    "messenger": {
        "display_name": "Facebook Messenger",
        "adapter_file": "social_bots/messenger_bot.py",
        "env_var": "MESSENGER_PAGE_TOKEN",
        "protocol": "Messenger Send API Webhook (Sandboxed)",
    },
    "discord": {
        "display_name": "Discord",
        "adapter_file": "social_bots/discord_bot.py",
        "env_var": "DISCORD_BOT_TOKEN",
        "protocol": "Discord Bot / Interaction Webhook (Sandboxed)",
    },
    "x": {
        "display_name": "X (Twitter)",
        "adapter_file": "social_bots/x_bot.py",
        "env_var": "X_BEARER_TOKEN",
        "protocol": "Account Activity DM Webhook (Sandboxed)",
    },
    "sms": {
        "display_name": "SMS",
        "adapter_file": "social_bots/sms_bot.py",
        "env_var": "SMS_WEBHOOK_SECRET",
        "protocol": "SMS Gateway Webhook (Twilio-compatible)",
    },
}
