"""Optional sandboxed Telegram Bot Adapter connected to SentinelTrap AI FastAPI.

IMPORTANT: Only use with a local/sandboxed test bot token you own for hackathon demos.
Do NOT connect to real live targets or unauthorized external accounts.
"""

from __future__ import annotations

import logging
import os
import sys

import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, MessageHandler, filters

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("sentineltrap.telegram_bot")

BACKEND_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()

# Map Telegram chat_id -> SentinelTrap case_id
CHAT_CASE_MAP: dict[int, str] = {}


async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_message:
        return
    await update.effective_message.reply_text(
        "Hello! This is a sandboxed SentinelTrap AI demo bot.\n"
        "Send any synthetic test scam message (English/Tamil/Tanglish/Hindi/Hinglish) "
        "to observe interactive honeypot responses.\n\n"
        "Commands: /newcase | /status | /kill"
    )


async def cmd_newcase(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_message:
        return
    CHAT_CASE_MAP.pop(update.effective_chat.id, None)
    await update.effective_message.reply_text("Started a fresh sandbox case session.")


async def cmd_status(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_message:
        return
    cid = CHAT_CASE_MAP.get(update.effective_chat.id)
    if not cid:
        await update.effective_message.reply_text("No active case linked to this chat yet.")
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(f"{BACKEND_URL}/api/cases/{cid}")
            resp.raise_for_status()
            data = resp.json()
        await update.effective_message.reply_text(
            f"Case ID: {cid[:8]}\n"
            f"Risk: {data['risk_score']}/100 ({data['risk_level']})\n"
            f"Status: {data['status']}\n"
            f"IoCs Captured: {len(data.get('iocs', []))}\n"
            f"Kill-Switch: {'ACTIVE' if data.get('kill_switch') else 'Armed'}"
        )
    except Exception as exc:
        logger.error("Status fetch error: %s", exc)
        await update.effective_message.reply_text("Could not reach SentinelTrap backend.")


async def cmd_kill(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_message:
        return
    cid = CHAT_CASE_MAP.get(update.effective_chat.id)
    if not cid:
        await update.effective_message.reply_text("No active case to halt.")
        return
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{BACKEND_URL}/api/cases/{cid}/kill",
                json={"officer_name": "Telegram Sandbox Operator", "active": True},
            )
            resp.raise_for_status()
        await update.effective_message.reply_text(f"Kill-Switch ACTIVATED for case {cid[:8]}.")
    except Exception as exc:
        logger.error("Kill-switch error: %s", exc)
        await update.effective_message.reply_text("Failed to trigger Kill-Switch.")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.effective_chat or not update.effective_message or not update.effective_message.text:
        return
    chat_id = update.effective_chat.id
    incoming_text = update.effective_message.text.strip()
    case_id = CHAT_CASE_MAP.get(chat_id)

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{BACKEND_URL}/api/chat/simulate",
                json={
                    "message": incoming_text,
                    "case_id": case_id,
                    "platform": "Telegram",
                },
            )
            resp.raise_for_status()
            result = resp.json()
        CHAT_CASE_MAP[chat_id] = result["case_id"]
        reply_text = result.get("honeypot_reply", "...")
        await update.effective_message.reply_text(reply_text)
        logger.info(
            "Case %s | Lang=%s | Risk=%s (%s) | IoCs=%d",
            result["case_id"][:8],
            result["language_detected"],
            result["risk_score"],
            result["risk_level"],
            len(result.get("all_iocs", [])),
        )
    except Exception as exc:
        logger.error("Failed to relay message to FastAPI backend: %s", exc)
        await update.effective_message.reply_text(
            "SentinelTrap backend is unavailable. Ensure FastAPI is running on " + BACKEND_URL
        )


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        print(
            "TELEGRAM_BOT_TOKEN is not set in your .env file.\n"
            "Add your sandboxed test bot token to .env to run the Telegram adapter,\n"
            "or continue using the Streamlit Live Simulator tab."
        )
        sys.exit(0)

    logger.info("Starting SentinelTrap AI Telegram adapter -> %s", BACKEND_URL)
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler("newcase", cmd_newcase))
    app.add_handler(CommandHandler("status", cmd_status))
    app.add_handler(CommandHandler("kill", cmd_kill))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()


if __name__ == "__main__":
    main()
