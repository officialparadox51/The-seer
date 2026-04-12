"""
Celery tasks for periodically refreshing token prices.
"""

import asyncio
import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.tasks.prices.update_all_prices")
def update_all_prices() -> dict:
    """Update prices for every tracked CryptoCall."""
    return asyncio.get_event_loop().run_until_complete(_async_update_all())


async def _async_update_all() -> dict:
    from app.core.database import AsyncSessionLocal
    from app.models.crypto import CryptoCall, PriceSnapshot
    from app.models.telegram import TelegramChat, TelegramSession
    from app.services.crypto_oracle import get_current_prices_batch
    from sqlalchemy import select

    updated = 0

    async with AsyncSessionLocal() as db:
        # Only update calls from monitored chats
        sessions_result = await db.execute(
            select(TelegramSession).where(TelegramSession.is_active == True)  # noqa: E712
        )
        sessions = sessions_result.scalars().all()
        session_ids = [s.id for s in sessions]

        chats_result = await db.execute(
            select(TelegramChat).where(
                TelegramChat.session_id.in_(session_ids),
                TelegramChat.is_monitoring == True,  # noqa: E712
            )
        )
        chat_ids = [c.id for c in chats_result.scalars().all()]

        if not chat_ids:
            return {"updated": 0}

        calls_result = await db.execute(
            select(CryptoCall).where(CryptoCall.chat_id.in_(chat_ids))
        )
        calls = calls_result.scalars().all()

        if not calls:
            return {"updated": 0}

        # Fetch prices in batches of 30
        batch_size = 30
        for i in range(0, len(calls), batch_size):
            batch = calls[i : i + batch_size]
            addresses = [c.token_address for c in batch]
            price_map = await get_current_prices_batch(addresses)

            for call in batch:
                info = price_map.get(call.token_address)
                if not info:
                    continue

                call.current_price_usd = info.price_usd
                call.current_mcap_usd = info.mcap_usd

                if call.call_mcap_usd and info.mcap_usd:
                    mult = info.mcap_usd / call.call_mcap_usd
                    call.current_multiplier = round(mult, 4)

                    if call.ath_multiplier is None or mult > call.ath_multiplier:
                        call.ath_multiplier = round(mult, 4)
                        call.ath_price_usd = info.price_usd
                        call.ath_mcap_usd = info.mcap_usd
                        call.ath_achieved_at = datetime.now(timezone.utc)

                call.last_updated_at = datetime.now(timezone.utc)

                # Store snapshot
                snapshot = PriceSnapshot(
                    call_id=call.id,
                    price_usd=info.price_usd,
                    mcap_usd=info.mcap_usd,
                    multiplier=call.current_multiplier,
                )
                db.add(snapshot)
                updated += 1

        await db.commit()

    return {"updated": updated}
