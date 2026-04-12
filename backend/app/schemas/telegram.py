from datetime import datetime
from pydantic import BaseModel


class SendCodeRequest(BaseModel):
    phone: str


class SendCodeResponse(BaseModel):
    phone_code_hash: str
    message: str


class VerifyCodeRequest(BaseModel):
    phone: str
    code: str
    phone_code_hash: str
    password: str | None = None  # 2FA password if needed


class TelegramSessionResponse(BaseModel):
    id: str
    phone: str
    telegram_username: str | None
    telegram_first_name: str | None
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TelegramChatResponse(BaseModel):
    id: str
    chat_id: int
    title: str
    chat_type: str
    member_count: int | None
    username: str | None
    is_monitoring: bool
    last_scraped_at: datetime | None

    model_config = {"from_attributes": True}


class ToggleMonitoringRequest(BaseModel):
    is_monitoring: bool
