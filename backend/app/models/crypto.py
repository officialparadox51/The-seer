import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    String,
    DateTime,
    Float,
    ForeignKey,
    BigInteger,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class CryptoCall(Base):
    """A crypto token that was 'called' (mentioned) in a Telegram chat."""

    __tablename__ = "crypto_calls"
    __table_args__ = (
        UniqueConstraint("chat_id", "token_address", "called_at", name="uq_call"),
    )

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    chat_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("telegram_chats.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Telegram message ID that contained the call
    message_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    # Excerpt of the original message
    message_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    caller_username: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # Token identification
    token_address: Mapped[str] = mapped_column(String(128), nullable=False)
    token_symbol: Mapped[str | None] = mapped_column(String(32), nullable=True)
    token_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    chain: Mapped[str | None] = mapped_column(String(32), nullable=True)  # ethereum, solana, bsc …
    dex_pair_address: Mapped[str | None] = mapped_column(String(128), nullable=True)

    # Snapshot at call time
    called_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    call_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    call_mcap_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    call_fdv_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    call_volume_24h: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Latest snapshot
    current_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_mcap_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    current_multiplier: Mapped[float | None] = mapped_column(Float, nullable=True)

    # All-time-high since call
    ath_price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    ath_mcap_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    ath_multiplier: Mapped[float | None] = mapped_column(Float, nullable=True)
    ath_achieved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    last_updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    chat: Mapped["TelegramChat"] = relationship("TelegramChat", back_populates="calls")  # type: ignore[name-defined]
    price_snapshots: Mapped[list["PriceSnapshot"]] = relationship(
        "PriceSnapshot", back_populates="call", cascade="all, delete-orphan"
    )


class PriceSnapshot(Base):
    """Periodic price recording for a tracked token."""

    __tablename__ = "price_snapshots"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    call_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("crypto_calls.id", ondelete="CASCADE"),
        nullable=False,
    )
    price_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    mcap_usd: Mapped[float | None] = mapped_column(Float, nullable=True)
    multiplier: Mapped[float | None] = mapped_column(Float, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    call: Mapped[CryptoCall] = relationship("CryptoCall", back_populates="price_snapshots")
