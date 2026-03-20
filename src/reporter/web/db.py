"""SQLite データベース操作."""

import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

import aiosqlite

from reporter.models.conversation import (
    ChatMessage,
    Conversation,
    MessageRole,
    MessageType,
    ReportSnapshot,
)

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH = Path("reporter_chat.db")

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    message_type TEXT NOT NULL DEFAULT 'text',
    report_id TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS report_snapshots (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    report_data TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id, created_at);
CREATE INDEX IF NOT EXISTS idx_snapshots_conversation ON report_snapshots(conversation_id);
"""


class ChatDB:
    """チャット会話の永続化を管理する."""

    def __init__(self, db_path: Path = DEFAULT_DB_PATH) -> None:
        self.db_path = db_path

    async def initialize(self) -> None:
        """データベースを初期化しテーブルを作成する."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.executescript(SCHEMA_SQL)
            await db.commit()
        logger.info("データベースを初期化しました: %s", self.db_path)

    async def create_conversation(self, title: str = "新しい会話") -> Conversation:
        """新しい会話を作成する."""
        now = datetime.now(tz=UTC).isoformat()
        conv = Conversation(
            id=uuid4().hex,
            title=title,
            created_at=datetime.fromisoformat(now),
            updated_at=datetime.fromisoformat(now),
        )
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (conv.id, conv.title, now, now),
            )
            await db.commit()
        return conv

    async def list_conversations(self) -> list[Conversation]:
        """会話一覧を取得する（更新日時降順）."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM conversations ORDER BY updated_at DESC"
            ) as cursor:
                rows = await cursor.fetchall()
        return [
            Conversation(
                id=row["id"],
                title=row["title"],
                created_at=datetime.fromisoformat(row["created_at"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
            )
            for row in rows
        ]

    async def delete_conversation(self, conversation_id: str) -> bool:
        """会話を削除する."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            cursor = await db.execute(
                "DELETE FROM conversations WHERE id = ?", (conversation_id,)
            )
            await db.commit()
            return cursor.rowcount > 0

    async def add_message(
        self,
        conversation_id: str,
        role: MessageRole,
        content: str,
        message_type: MessageType = MessageType.TEXT,
        report_id: str | None = None,
    ) -> ChatMessage:
        """メッセージを追加する."""
        now = datetime.now(tz=UTC).isoformat()
        msg = ChatMessage(
            id=uuid4().hex,
            conversation_id=conversation_id,
            role=role,
            content=content,
            message_type=message_type,
            report_id=report_id,
            created_at=datetime.fromisoformat(now),
        )
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO messages (id, conversation_id, role, content, message_type, report_id, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (msg.id, conversation_id, role.value, content, message_type.value, report_id, now),
            )
            await db.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (now, conversation_id),
            )
            await db.commit()
        return msg

    async def get_messages(self, conversation_id: str) -> list[ChatMessage]:
        """会話のメッセージ一覧を取得する."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at",
                (conversation_id,),
            ) as cursor:
                rows = await cursor.fetchall()
        return [
            ChatMessage(
                id=row["id"],
                conversation_id=row["conversation_id"],
                role=MessageRole(row["role"]),
                content=row["content"],
                message_type=MessageType(row["message_type"]),
                report_id=row["report_id"],
                created_at=datetime.fromisoformat(row["created_at"]),
            )
            for row in rows
        ]

    async def save_report_snapshot(
        self,
        conversation_id: str,
        content: str,
        report_data: str,
    ) -> ReportSnapshot:
        """レポートスナップショットを保存する."""
        now = datetime.now(tz=UTC).isoformat()
        snapshot = ReportSnapshot(
            id=uuid4().hex,
            conversation_id=conversation_id,
            content=content,
            report_data=report_data,
            created_at=datetime.fromisoformat(now),
        )
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO report_snapshots (id, conversation_id, content, report_data, created_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (snapshot.id, conversation_id, content, report_data, now),
            )
            await db.commit()
        return snapshot

    async def get_latest_report(self, conversation_id: str) -> ReportSnapshot | None:
        """会話の最新レポートスナップショットを取得する."""
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM report_snapshots WHERE conversation_id = ? ORDER BY created_at DESC LIMIT 1",
                (conversation_id,),
            ) as cursor:
                row = await cursor.fetchone()
        if row is None:
            return None
        return ReportSnapshot(
            id=row["id"],
            conversation_id=row["conversation_id"],
            content=row["content"],
            report_data=row["report_data"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )
