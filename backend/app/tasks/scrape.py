"""
Celery tasks for scraping Telegram messages and detecting crypto calls.
"""

import asyncio
import logging
from datetime import datetime, timezone

from celery import shared_task

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.scrape.sync_chats_task", bind=True, max_retries=3)
def sync_chats_task(self, session_id: str) -> dict:
    """Sync the chat list for a Telegram session."""
    return asyncio.get_event_loop().run_until_complete(_async_sync_chats(session_id))


@celery_app.task(name="app.tasks.scrape.scrape_chat_task", bind=True, max_retries=3)
def scrape_chat_task(self, chat_db_id: str, session_id: str) -> dict:
    """Scrape messages from a single chat and detect crypto calls."""
    return asyncio.get_event_loop().run_until_complete(
        _async_scrape_chat(chat_db_id, session_id)
    )


@celery_app.task(name="app.tasks.scrape.scrape_all_sessions")
def scrape_all_sessions() -> None:
    """Periodic task: scrape all active monitored chats."""
    asyncio.get_event_loop().run_until_complete(_async_scrape_all())


# ── Async implementations ─────────────────────────────────────────────────────

async def _async_sync_chats(session_id: str) -> dict:
    from app.core.database import AsyncSessionLocal
    from app.models.telegram import TelegramSession, TelegramChat
    from app.services import telegram_client as tg
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        result = await db.execute(
            select(TelegramSession).where(TelegramSession.id == session_id)
        )
        session = result.scalar_one_or_none()
        if not session or not session.session_string_enc:
            return {"error": "Session not found"}

        try:
            dialogs = await tg.get_dialogs(session.session_string_enc)
        except Exception as exc:
            logger.exception("get_dialogs failed for session %s", session_id)
            return {"error": str(exc)}

        existing_result = await db.execute(
            select(TelegramChat).where(TelegramChat.session_id == session_id)
        )
        existing = {c.chat_id: c for c in existing_result.scalars().all()}

        for dialog in dialogs:
            cid = dialog["chat_id"]
            if cid in existing:
                chat = existing[cid]
                chat.title = dialog["title"]
                chat.member_count = dialog.get("member_count")
                chat.username = dialog.get("username")
            else:
                chat = TelegramChat(
                    session_id=session_id,
                    chat_id=cid,
                    title=dialog["title"],
                    chat_type=dialog["chat_type"],
                    member_count=dialog.get("member_count"),
                    username=dialog.get("username"),
                )
                db.add(chat)

        session.last_synced_at = datetime.now(timezone.utc)
        await db.commit()

    return {"synced": len(dialogs)}


async def _async_scrape_chat(chat_db_id: str, session_id: str) -> dict:
    from app.core.database import AsyncSessionLocal
    from app.models.telegram import TelegramSession, TelegramChat
    from app.models.crypto import CryptoCall
    from app.services import telegram_client as tg
    from app.services.message_parser import parse_message
    from app.services.crypto_oracle import (
        lookup_token_by_address,
        lookup_token_by_ticker,
    )
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        # Load chat + session
        chat_result = await db.execute(
            select(TelegramChat).where(TelegramChat.id == chat_db_id)
        )
        chat = chat_result.scalar_one_or_none()
        if not chat:
            return {"error": "Chat not found"}

        sess_result = await db.execute(
            select(TelegramSession).where(TelegramSession.id == session_id)
        )
        session = sess_result.scalar_one_or_none()
        if not session or not session.session_string_enc:
            return {"error": "Session not found"}

        # Fetch messages since last scrape
        try:
            messages = await tg.scrape_chat_messages(
                session_enc=session.session_string_enc,
                chat_id=chat.chat_id,
                min_id=chat.last_message_id,
                limit=500,
            )
        except Exception as exc:
            logger.exception("scrape failed for chat %s", chat_db_id)
            return {"error": str(exc)}

        calls_found = 0
        max_msg_id = chat.last_message_id

        for msg in messages:
            if not msg["text"]:
                continue

            tokens = parse_message(msg["text"])
            for token in tokens:
                address = token.address
                # Resolve ticker to real address if needed
                if token.detection_type == "ticker":
                    info = await lookup_token_by_ticker(token.symbol or "")
                    if not info:
                        continue
                    address = info.address
                    token_info = info
                else:
                    token_info = await lookup_token_by_address(address)
                    if not token_info:
                        continue

                # Deduplicate: skip if already recorded this (chat, address, ~same time)
                existing_call = await db.execute(
                    select(CryptoCall).where(
                        CryptoCall.chat_id == chat_db_id,
                        CryptoCall.token_address == address,
                        CryptoCall.message_id == msg["id"],
                    )
                )
                if existing_call.scalar_one_or_none():
                    continue

                call = CryptoCall(
                    chat_id=chat_db_id,
                    message_id=msg["id"],
                    message_text=msg["text"][:500] if msg["text"] else None,
                    caller_username=msg.get("sender_username"),
                    token_address=address,
                    token_symbol=token_info.symbol,
                    token_name=token_info.name,
                    chain=token_info.chain,
                    dex_pair_address=token_info.pair_address,
                    called_at=msg["date"],
                    call_price_usd=token_info.price_usd,
                    call_mcap_usd=token_info.mcap_usd,
                    call_fdv_usd=token_info.fdv_usd,
                    call_volume_24h=token_info.volume_24h,
                    current_price_usd=token_info.price_usd,
                    current_mcap_usd=token_info.mcap_usd,
                    current_multiplier=1.0 if token_info.mcap_usd else None,
                    ath_multiplier=1.0 if token_info.mcap_usd else None,
                )
                db.add(call)
                calls_found += 1

            max_msg_id = max(max_msg_id, msg["id"])

        chat.last_message_id = max_msg_id
        chat.last_scraped_at = datetime.now(timezone.utc)
        await db.commit()

    return {"calls_found": calls_found, "messages_processed": len(messages)}


async def _async_scrape_all() -> None:
    from app.core.database import AsyncSessionLocal
    from app.models.telegram import TelegramSession, TelegramChat
    from sqlalchemy import select

    async with AsyncSessionLocal() as db:
        sessions_result = await db.execute(
            select(TelegramSession).where(TelegramSession.is_active == True)  # noqa: E712
        )
        sessions = sessions_result.scalars().all()

        for session in sessions:
            chats_result = await db.execute(
                select(TelegramChat).where(
                    TelegramChat.session_id == session.id,
                    TelegramChat.is_monitoring == True,  # noqa: E712
                )
            )
            chats = chats_result.scalars().all()
            for chat in chats:
                scrape_chat_task.delay(chat.id, session.id)
