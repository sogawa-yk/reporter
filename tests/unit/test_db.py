"""ChatDB クラスのユニットテスト."""

import asyncio
from pathlib import Path

import pytest

from reporter.models.conversation import MessageRole, MessageType
from reporter.web.db import ChatDB


@pytest.fixture()
def db(tmp_path: Path) -> ChatDB:
    """一時 DB パスで ChatDB を返す."""
    return ChatDB(db_path=tmp_path / "test.db")


async def _init(db: ChatDB) -> ChatDB:
    await db.initialize()
    return db


@pytest.mark.asyncio()
async def test_会話を作成できる(db: ChatDB) -> None:
    await db.initialize()
    conv = await db.create_conversation(title="テスト会話")

    assert conv.id
    assert conv.title == "テスト会話"
    assert conv.created_at is not None
    assert conv.updated_at is not None


@pytest.mark.asyncio()
async def test_会話一覧を取得できる(db: ChatDB) -> None:
    await db.initialize()
    conv1 = await db.create_conversation(title="会話1")
    conv2 = await db.create_conversation(title="会話2")

    conversations = await db.list_conversations()

    assert len(conversations) == 2
    # updated_at DESC なので後に作成した conv2 が先
    assert conversations[0].id == conv2.id
    assert conversations[1].id == conv1.id


@pytest.mark.asyncio()
async def test_会話を削除できる(db: ChatDB) -> None:
    await db.initialize()
    conv = await db.create_conversation(title="削除テスト")

    result = await db.delete_conversation(conv.id)

    assert result is True
    conversations = await db.list_conversations()
    assert len(conversations) == 0


@pytest.mark.asyncio()
async def test_メッセージを追加できる(db: ChatDB) -> None:
    await db.initialize()
    conv = await db.create_conversation()

    user_msg = await db.add_message(
        conversation_id=conv.id,
        role=MessageRole.USER,
        content="こんにちは",
    )
    assistant_msg = await db.add_message(
        conversation_id=conv.id,
        role=MessageRole.ASSISTANT,
        content="お手伝いします",
    )

    assert user_msg.role == MessageRole.USER
    assert user_msg.content == "こんにちは"
    assert user_msg.conversation_id == conv.id
    assert assistant_msg.role == MessageRole.ASSISTANT
    assert assistant_msg.content == "お手伝いします"


@pytest.mark.asyncio()
async def test_メッセージ一覧を取得できる(db: ChatDB) -> None:
    await db.initialize()
    conv = await db.create_conversation()

    await db.add_message(conv.id, MessageRole.USER, "最初のメッセージ")
    await db.add_message(conv.id, MessageRole.ASSISTANT, "返信")

    messages = await db.get_messages(conv.id)

    assert len(messages) == 2
    # created_at ASC 順
    assert messages[0].role == MessageRole.USER
    assert messages[0].content == "最初のメッセージ"
    assert messages[1].role == MessageRole.ASSISTANT
    assert messages[1].content == "返信"


@pytest.mark.asyncio()
async def test_レポートスナップショットを保存_取得できる(db: ChatDB) -> None:
    await db.initialize()
    conv = await db.create_conversation()

    snapshot = await db.save_report_snapshot(
        conversation_id=conv.id,
        content="# レポート本文",
        report_data='{"total_cost": "100"}',
    )

    assert snapshot.id
    assert snapshot.content == "# レポート本文"
    assert snapshot.report_data == '{"total_cost": "100"}'

    latest = await db.get_latest_report(conv.id)

    assert latest is not None
    assert latest.id == snapshot.id
    assert latest.content == "# レポート本文"


@pytest.mark.asyncio()
async def test_存在しない会話の削除はFalseを返す(db: ChatDB) -> None:
    await db.initialize()

    result = await db.delete_conversation("nonexistent-id")

    assert result is False
