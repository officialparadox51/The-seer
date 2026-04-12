"""
WebSocket endpoint for live price updates.

Clients connect with their JWT token as a query param:
  ws://host/ws/prices?token=<jwt>

The server pushes price updates every 30 seconds for all calls
tracked by the user's monitored chats.
"""

import asyncio
import json
import logging
from datetime import timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import AsyncSessionLocal
from app.core.security import decode_access_token
from app.models.user import User
from app.models.telegram import TelegramSession, TelegramChat
from app.models.crypto import CryptoCall
from app.services.crypto_oracle import get_current_prices_batch

logger = logging.getLogger(__name__)
router = APIRouter(tags=["websocket"])

PRICE_INTERVAL = 30  # seconds


@router.websocket("/ws/prices")
async def prices_ws(
    websocket: WebSocket,
    token: str = Query(...),
):
    # Authenticate
    user_id = decode_access_token(token)
    if not user_id:
        await websocket.close(code=4001)
        return

    await websocket.accept()

    async with AsyncSessionLocal() as db:
        # Verify user exists
        user_result = await db.execute(select(User).where(User.id == user_id))
        user = user_result.scalar_one_or_none()
        if not user:
            await websocket.close(code=4003)
            return

    try:
        while True:
            async with AsyncSessionLocal() as db:
                call_ids, addresses = await _get_tracked_addresses(db, user_id)

            if addresses:
                price_map = await get_current_prices_batch(addresses)
                updates = []
                async with AsyncSessionLocal() as db:
                    for call_id, address in zip(call_ids, addresses):
                        info = price_map.get(address)
                        if not info:
                            continue

                        # Load call to compute multiplier
                        result = await db.execute(
                            select(CryptoCall).where(CryptoCall.id == call_id)
                        )
                        call = result.scalar_one_or_none()
                        if not call:
                            continue

                        current_mult = None
                        if call.call_mcap_usd and info.mcap_usd:
                            current_mult = round(info.mcap_usd / call.call_mcap_usd, 2)

                        # Update DB
                        call.current_price_usd = info.price_usd
                        call.current_mcap_usd = info.mcap_usd
                        call.current_multiplier = current_mult

                        if current_mult and (call.ath_multiplier is None or current_mult > call.ath_multiplier):
                            call.ath_multiplier = current_mult
                            call.ath_price_usd = info.price_usd
                            call.ath_mcap_usd = info.mcap_usd
                            import datetime
                            call.ath_achieved_at = datetime.datetime.now(timezone.utc)

                        import datetime
                        call.last_updated_at = datetime.datetime.now(timezone.utc)
                        await db.commit()

                        updates.append(
                            {
                                "call_id": call_id,
                                "token_symbol": call.token_symbol,
                                "token_address": address,
                                "current_price_usd": info.price_usd,
                                "current_multiplier": current_mult,
                                "ath_multiplier": call.ath_multiplier,
                            }
                        )

                if updates:
                    await websocket.send_text(json.dumps({"type": "price_update", "data": updates}))

            await asyncio.sleep(PRICE_INTERVAL)

    except WebSocketDisconnect:
        logger.info("Client disconnected from prices WS (user=%s)", user_id)
    except Exception as exc:
        logger.exception("WS error: %s", exc)
        await websocket.close()


async def _get_tracked_addresses(db: AsyncSession, user_id: str) -> tuple[list[str], list[str]]:
    """Return (call_ids, token_addresses) for monitored chats of *user_id*."""
    sessions_result = await db.execute(
        select(TelegramSession).where(
            TelegramSession.user_id == user_id,
            TelegramSession.is_active == True,  # noqa: E712
        )
    )
    session = sessions_result.scalar_one_or_none()
    if not session:
        return [], []

    chats_result = await db.execute(
        select(TelegramChat).where(
            TelegramChat.session_id == session.id,
            TelegramChat.is_monitoring == True,  # noqa: E712
        )
    )
    chats = chats_result.scalars().all()
    chat_ids = [c.id for c in chats]

    if not chat_ids:
        return [], []

    calls_result = await db.execute(
        select(CryptoCall).where(CryptoCall.chat_id.in_(chat_ids))
    )
    calls = calls_result.scalars().all()
    return [c.id for c in calls], [c.token_address for c in calls]
