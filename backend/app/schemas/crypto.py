from datetime import datetime
from pydantic import BaseModel


class CryptoCallResponse(BaseModel):
    id: str
    message_id: int
    message_text: str | None
    caller_username: str | None

    token_address: str
    token_symbol: str | None
    token_name: str | None
    chain: str | None

    called_at: datetime

    call_price_usd: float | None
    call_mcap_usd: float | None

    current_price_usd: float | None
    current_mcap_usd: float | None
    current_multiplier: float | None

    ath_price_usd: float | None
    ath_mcap_usd: float | None
    ath_multiplier: float | None
    ath_achieved_at: datetime | None

    last_updated_at: datetime | None

    model_config = {"from_attributes": True}


class HitRateBucket(BaseModel):
    label: str          # e.g. "<2x"
    count: int
    percentage: float
    avg_max_multiplier: float | None = None   # for the "<2x" bucket


class ChatAnalyticsResponse(BaseModel):
    chat_id: str
    chat_title: str
    timeframe: str          # "1d" | "3d" | "7d" | "30d"
    total_calls: int
    buckets: list[HitRateBucket]


class PriceUpdateResponse(BaseModel):
    call_id: str
    token_symbol: str | None
    token_address: str
    current_price_usd: float | None
    current_multiplier: float | None
    ath_multiplier: float | None
