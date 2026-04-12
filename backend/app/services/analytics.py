"""
Analytics engine – hit rate calculation per chat and timeframe.
"""

from datetime import datetime, timedelta, timezone
from typing import Literal

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.crypto import CryptoCall
from app.models.telegram import TelegramChat
from app.schemas.crypto import HitRateBucket, ChatAnalyticsResponse

Timeframe = Literal["1d", "3d", "7d", "30d"]

TIMEFRAME_DAYS: dict[Timeframe, int] = {
    "1d": 1,
    "3d": 3,
    "7d": 7,
    "30d": 30,
}

# Multiplier thresholds for bucketing
THRESHOLDS = [2.0, 5.0, 10.0, 25.0, 50.0, 100.0]


def _bucket_label(threshold: float) -> str:
    if threshold == 2.0:
        return "2x"
    if threshold == 5.0:
        return "5x"
    if threshold == 10.0:
        return "10x"
    if threshold == 25.0:
        return "25x"
    if threshold == 50.0:
        return "50x"
    return "100x"


def _classify(ath_mult: float | None) -> str:
    """Return the highest multiplier bucket the call reached."""
    if ath_mult is None:
        return "<2x"
    for threshold in reversed(THRESHOLDS):
        if ath_mult >= threshold:
            return _bucket_label(threshold)
    return "<2x"


async def compute_chat_analytics(
    db: AsyncSession,
    chat: TelegramChat,
    timeframe: Timeframe,
) -> ChatAnalyticsResponse:
    days = TIMEFRAME_DAYS[timeframe]
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    result = await db.execute(
        select(CryptoCall)
        .where(
            CryptoCall.chat_id == chat.id,
            CryptoCall.called_at >= cutoff,
        )
    )
    calls = result.scalars().all()

    total = len(calls)
    bucket_counts: dict[str, list[float]] = {"<2x": []}
    for t in THRESHOLDS:
        bucket_counts[_bucket_label(t)] = []

    for call in calls:
        label = _classify(call.ath_multiplier)
        if label == "<2x":
            if call.ath_multiplier is not None:
                bucket_counts["<2x"].append(call.ath_multiplier)
            else:
                bucket_counts["<2x"].append(0.0)
        else:
            bucket_counts[label].append(call.ath_multiplier or 0.0)

    buckets: list[HitRateBucket] = []
    for label in ["<2x"] + [_bucket_label(t) for t in THRESHOLDS]:
        vals = bucket_counts.get(label, [])
        count = len(vals)
        pct = (count / total * 100) if total else 0.0
        avg_max = (sum(vals) / count) if count else None

        buckets.append(
            HitRateBucket(
                label=label,
                count=count,
                percentage=round(pct, 1),
                avg_max_multiplier=round(avg_max, 2) if avg_max is not None else None,
            )
        )

    return ChatAnalyticsResponse(
        chat_id=chat.id,
        chat_title=chat.title,
        timeframe=timeframe,
        total_calls=total,
        buckets=buckets,
    )
