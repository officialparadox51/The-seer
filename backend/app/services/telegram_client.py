"""
Telegram MTProto client wrapper using Telethon.

Each user gets their own Telethon session (stored encrypted in the DB).
We spin up a client per operation, use it, then disconnect.
"""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.errors import (
    SessionPasswordNeededError,
    PhoneCodeInvalidError,
    PasswordHashInvalidError,
)
from telethon.tl.types import (
    Channel,
    Chat,
    User as TLUser,
    MessageMediaDocument,
    MessageMediaPhoto,
)

from app.core.config import settings
from app.core.security import encrypt_string, decrypt_string

logger = logging.getLogger(__name__)

API_ID = settings.TELEGRAM_API_ID
API_HASH = settings.TELEGRAM_API_HASH


@asynccontextmanager
async def _client(session_string: str | None = None) -> AsyncIterator[TelegramClient]:
    session = StringSession(session_string) if session_string else StringSession()
    client = TelegramClient(session, API_ID, API_HASH)
    await client.connect()
    try:
        yield client
    finally:
        await client.disconnect()


# ── Auth flow ─────────────────────────────────────────────────────────────────

async def send_code(phone: str) -> dict:
    """Request a login code to be sent to *phone*. Returns phone_code_hash."""
    async with _client() as client:
        result = await client.send_code_request(phone)
        return {
            "phone_code_hash": result.phone_code_hash,
            "_session": client.session.save(),   # temp session for the next step
        }


async def sign_in(
    phone: str,
    code: str,
    phone_code_hash: str,
    temp_session: str,
    two_fa_password: str | None = None,
) -> dict:
    """
    Complete sign-in.
    Returns ``{"session_enc": ..., "user": {...}}`` on success.
    Raises ``SessionPasswordNeededError`` if 2FA is required and *two_fa_password* is None.
    """
    async with _client(temp_session) as client:
        try:
            user = await client.sign_in(phone, code, phone_code_hash=phone_code_hash)
        except SessionPasswordNeededError:
            if not two_fa_password:
                raise
            user = await client.sign_in(password=two_fa_password)
        except PhoneCodeInvalidError:
            raise ValueError("Invalid verification code")

        session_string = client.session.save()
        session_enc = encrypt_string(session_string)

        return {
            "session_enc": session_enc,
            "telegram_user_id": user.id,
            "telegram_username": getattr(user, "username", None),
            "telegram_first_name": getattr(user, "first_name", None),
        }


# ── Scraping helpers ──────────────────────────────────────────────────────────

async def get_dialogs(session_enc: str) -> list[dict]:
    """Return all group/channel dialogs for the authenticated user."""
    session_string = decrypt_string(session_enc)
    dialogs_out = []

    async with _client(session_string) as client:
        if not await client.is_user_authorized():
            raise PermissionError("Telegram session is no longer valid")

        async for dialog in client.iter_dialogs():
            entity = dialog.entity
            chat_type = _entity_type(entity)
            if chat_type not in ("group", "channel", "supergroup"):
                continue

            dialogs_out.append(
                {
                    "chat_id": dialog.id,
                    "title": dialog.title or "",
                    "chat_type": chat_type,
                    "member_count": getattr(entity, "participants_count", None),
                    "username": getattr(entity, "username", None),
                }
            )

    return dialogs_out


async def scrape_chat_messages(
    session_enc: str,
    chat_id: int,
    min_id: int = 0,
    limit: int = 1000,
) -> list[dict]:
    """
    Fetch up to *limit* messages from *chat_id*, starting after *min_id*.
    Returns list of message dicts with keys: id, date, text, sender_username.
    """
    session_string = decrypt_string(session_enc)
    messages_out = []

    async with _client(session_string) as client:
        if not await client.is_user_authorized():
            raise PermissionError("Telegram session is no longer valid")

        async for msg in client.iter_messages(
            chat_id,
            limit=limit,
            min_id=min_id,
            reverse=True,
        ):
            text = msg.text or ""
            # Include caption from media messages
            if not text and hasattr(msg, "message"):
                text = msg.message or ""

            sender_username = None
            if msg.sender:
                sender_username = getattr(msg.sender, "username", None)

            messages_out.append(
                {
                    "id": msg.id,
                    "date": msg.date,
                    "text": text,
                    "sender_username": sender_username,
                }
            )

    return messages_out


def _entity_type(entity) -> str:
    if isinstance(entity, Channel):
        return "supergroup" if entity.megagroup else "channel"
    if isinstance(entity, Chat):
        return "group"
    if isinstance(entity, TLUser):
        return "user"
    return "unknown"
