"""
Telegram connection flow:
  POST /telegram/send-code    → user provides phone, we send a Telegram code
  POST /telegram/verify-code  → user provides code, we complete sign-in and store session
  GET  /telegram/session       → get current session info
  DELETE /telegram/session     → disconnect
"""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.telegram import TelegramSession, TelegramChat
from app.schemas.telegram import (
    SendCodeRequest,
    SendCodeResponse,
    VerifyCodeRequest,
    TelegramSessionResponse,
    TelegramChatResponse,
    ToggleMonitoringRequest,
)
from app.services import telegram_client as tg
from app.tasks.scrape import sync_chats_task

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/telegram", tags=["telegram"])

# Temporary storage for pending sign-ins (phone → {phone_code_hash, _session})
# In production use Redis; for MVP an in-process dict suffices
_pending: dict[str, dict] = {}


@router.post("/send-code", response_model=SendCodeResponse)
async def send_code(
    data: SendCodeRequest,
    current_user: User = Depends(get_current_user),
):
    try:
        result = await tg.send_code(data.phone)
    except Exception as exc:
        logger.exception("send_code failed")
        raise HTTPException(status_code=500, detail=str(exc))

    _pending[f"{current_user.id}:{data.phone}"] = result
    return SendCodeResponse(
        phone_code_hash=result["phone_code_hash"],
        message="Verification code sent to your Telegram account.",
    )


@router.post("/verify-code", response_model=TelegramSessionResponse)
async def verify_code(
    data: VerifyCodeRequest,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    key = f"{current_user.id}:{data.phone}"
    pending = _pending.get(key)
    if not pending:
        raise HTTPException(status_code=400, detail="No pending code for this phone. Call /send-code first.")

    try:
        info = await tg.sign_in(
            phone=data.phone,
            code=data.code,
            phone_code_hash=data.phone_code_hash,
            temp_session=pending["_session"],
            two_fa_password=data.password,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        logger.exception("sign_in failed")
        raise HTTPException(status_code=500, detail="Authentication failed")

    # Deactivate old sessions for this user
    old = await db.execute(
        select(TelegramSession).where(TelegramSession.user_id == current_user.id)
    )
    for sess in old.scalars().all():
        sess.is_active = False

    session = TelegramSession(
        user_id=current_user.id,
        phone=data.phone,
        session_string_enc=info["session_enc"],
        telegram_user_id=info["telegram_user_id"],
        telegram_username=info["telegram_username"],
        telegram_first_name=info["telegram_first_name"],
        is_active=True,
    )
    db.add(session)
    await db.flush()

    _pending.pop(key, None)

    # Kick off background sync
    background_tasks.add_task(_sync_chats_bg, session.id)

    return TelegramSessionResponse.model_validate(session)


async def _sync_chats_bg(session_id: str) -> None:
    """Trigger Celery task to sync chats (runs outside request context)."""
    try:
        sync_chats_task.delay(session_id)
    except Exception:
        pass  # Celery may not be running in dev; graceful degradation


@router.get("/session", response_model=TelegramSessionResponse | None)
async def get_session(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TelegramSession).where(
            TelegramSession.user_id == current_user.id,
            TelegramSession.is_active == True,  # noqa: E712
        )
    )
    return result.scalar_one_or_none()


@router.delete("/session", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect_session(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TelegramSession).where(
            TelegramSession.user_id == current_user.id,
            TelegramSession.is_active == True,  # noqa: E712
        )
    )
    session = result.scalar_one_or_none()
    if session:
        session.is_active = False


@router.get("/chats", response_model=list[TelegramChatResponse])
async def list_chats(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TelegramSession).where(
            TelegramSession.user_id == current_user.id,
            TelegramSession.is_active == True,  # noqa: E712
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="No active Telegram session")

    chats_result = await db.execute(
        select(TelegramChat)
        .where(TelegramChat.session_id == session.id, TelegramChat.is_active == True)  # noqa: E712
        .order_by(TelegramChat.title)
    )
    return chats_result.scalars().all()


@router.patch("/chats/{chat_id}/monitoring", response_model=TelegramChatResponse)
async def toggle_monitoring(
    chat_id: str,
    data: ToggleMonitoringRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(TelegramChat)
        .join(TelegramSession, TelegramChat.session_id == TelegramSession.id)
        .where(
            TelegramChat.id == chat_id,
            TelegramSession.user_id == current_user.id,
        )
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")

    chat.is_monitoring = data.is_monitoring
    return chat
