"""
Chat-level call data endpoints.
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.telegram import TelegramSession, TelegramChat
from app.models.crypto import CryptoCall
from app.schemas.crypto import CryptoCallResponse

router = APIRouter(prefix="/chats", tags=["chats"])


async def _get_user_chat(
    chat_id: str, user: User, db: AsyncSession
) -> TelegramChat:
    result = await db.execute(
        select(TelegramChat)
        .join(TelegramSession, TelegramChat.session_id == TelegramSession.id)
        .where(
            TelegramChat.id == chat_id,
            TelegramSession.user_id == user.id,
        )
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
    return chat


@router.get("/{chat_id}/calls", response_model=list[CryptoCallResponse])
async def list_calls(
    chat_id: str,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, le=200),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    chat = await _get_user_chat(chat_id, current_user, db)

    result = await db.execute(
        select(CryptoCall)
        .where(CryptoCall.chat_id == chat.id)
        .order_by(desc(CryptoCall.called_at))
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()
