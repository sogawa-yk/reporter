"""チャット会話関連モデル."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class MessageRole(StrEnum):
    """メッセージ送信者."""

    USER = "user"
    ASSISTANT = "assistant"


class MessageType(StrEnum):
    """メッセージ種別."""

    TEXT = "text"
    REPORT = "report"
    ERROR = "error"
    PROGRESS = "progress"


class ChatMessage(BaseModel):
    """会話内の個別メッセージ."""

    id: str
    conversation_id: str
    role: MessageRole
    content: str
    message_type: MessageType = MessageType.TEXT
    report_id: str | None = None
    created_at: datetime


class Conversation(BaseModel):
    """全ユーザーが共有する会話."""

    id: str
    title: str
    created_at: datetime
    updated_at: datetime


class ReportSnapshot(BaseModel):
    """生成されたレポートの保存データ."""

    id: str
    conversation_id: str
    content: str
    report_data: str
    created_at: datetime
