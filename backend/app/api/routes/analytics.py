"""
Analytics endpoints – hit rates per chat and per timeframe.
"""

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.api.deps import get_current_user
from app.models.user import User
from app.models.telegram import TelegramSession, TelegramChat
from app.schemas.crypto import ChatAnalyticsResponse
from app.services.analytics import compute_chat_analytics

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/chats/{chat_id}", response_model=ChatAnalyticsResponse)
async def chat_analytics(
    chat_id: str,
    timeframe: Literal["1d", "3d", "7d", "30d"] = Query(default="7d"),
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

    return await compute_chat_analytics(db, chat, timeframe)  # type: ignore[arg-type]


@router.get("/overview", response_model=list[ChatAnalyticsResponse])
async def overview_analytics(
    timeframe: Literal["1d", "3d", "7d", "30d"] = Query(default="7d"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Return analytics for ALL monitored chats belonging to the current user."""
    sessions_result = await db.execute(
        select(TelegramSession).where(
            TelegramSession.user_id == current_user.id,
            TelegramSession.is_active == True,  # noqa: E712
        )
    )
    session = sessions_result.scalar_one_or_none()
    if not session:
        return []

    chats_result = await db.execute(
        select(TelegramChat).where(
            TelegramChat.session_id == session.id,
            TelegramChat.is_monitoring == True,  # noqa: E712
        )
    )
    chats = chats_result.scalars().all()

    results = []
    for chat in chats:
        analytics = await compute_chat_analytics(db, chat, timeframe)  # type: ignore[arg-type]
        results.append(analytics)

    return results
