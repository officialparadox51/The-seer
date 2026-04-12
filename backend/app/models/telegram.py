import uuid
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Boolean, ForeignKey, BigInteger, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class TelegramSession(Base):
    __tablename__ = "telegram_sessions"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    # Encrypted Telethon session string
    session_string_enc: Mapped[str | None] = mapped_column(Text, nullable=True)
    telegram_user_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    telegram_username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    telegram_first_name: Mapped[str | None] = mapped_column(String(128), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="telegram_sessions")  # type: ignore[name-defined]
    chats: Mapped[list["TelegramChat"]] = relationship(
        "TelegramChat", back_populates="session", cascade="all, delete-orphan"
    )


class TelegramChat(Base):
    __tablename__ = "telegram_chats"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("telegram_sessions.id", ondelete="CASCADE"),
        nullable=False,
    )
    # Telegram's internal chat ID (can be negative for groups)
    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    title: Mapped[str] = mapped_column(String(256), nullable=False)
    chat_type: Mapped[str] = mapped_column(String(32), nullable=False)  # group/channel/supergroup
    member_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_monitoring: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    last_scraped_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    # Offset for incremental scraping
    last_message_id: Mapped[int] = mapped_column(BigInteger, default=0)

    # Relationships
    session: Mapped[TelegramSession] = relationship(
        "TelegramSession", back_populates="chats"
    )
    calls: Mapped[list["CryptoCall"]] = relationship(  # type: ignore[name-defined]
        "CryptoCall", back_populates="chat", cascade="all, delete-orphan"
    )
