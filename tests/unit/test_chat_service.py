"""ChatService クラスのユニットテスト."""

from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

from reporter.models.conversation import MessageRole
from reporter.web.chat_service import ChatService
from reporter.web.db import ChatDB
from reporter.web.llm_client import LLMClient


@pytest.fixture()
def db(tmp_path: Path) -> ChatDB:
    """一時 DB パスで ChatDB を返す."""
    return ChatDB(db_path=tmp_path / "test_service.db")


@pytest.fixture()
def mock_llm() -> AsyncMock:
    """モック化した LLMClient を返す."""
    return AsyncMock(spec=LLMClient)


@pytest.mark.asyncio()
async def test_テキスト応答をストリーミングできる(db: ChatDB, mock_llm: AsyncMock) -> None:
    await db.initialize()
    conv = await db.create_conversation()
    service = ChatService(db=db, llm=mock_llm)

    # LLM がテキスト応答を返すように設定
    mock_llm.interpret_message.return_value = {
        "action": "text_response",
        "content": "テスト応答",
    }

    async def fake_stream(*args, **kwargs):
        for chunk in ["こんに", "ちは", "！"]:
            yield chunk

    mock_llm.stream_response.return_value = fake_stream()

    events = []
    async for event in service.handle_message(conv.id, "テスト質問"):
        events.append(event)

    # stream_chunk イベントが返されることを確認
    stream_chunks = [e for e in events if e["type"] == "stream_chunk"]
    assert len(stream_chunks) >= 3

    # 途中チャンクは done=False
    assert all(e["done"] is False for e in stream_chunks if e["content"])

    # 最後のチャンクは done=True
    assert stream_chunks[-1]["done"] is True
    assert "message_id" in stream_chunks[-1]


@pytest.mark.asyncio()
async def test_レポート生成アクションを実行できる(db: ChatDB, mock_llm: AsyncMock) -> None:
    await db.initialize()
    conv = await db.create_conversation()
    service = ChatService(db=db, llm=mock_llm)

    # LLM がレポート生成アクションを返すように設定
    mock_llm.interpret_message.return_value = {
        "action": "generate_report",
        "params": {"period_days": 30},
    }

    mock_run_report = AsyncMock(
        return_value=("# レポート結果", '{"total_cost": "500"}')
    )

    with patch("reporter.web.report_runner.run_report", mock_run_report):
        events = []
        async for event in service.handle_message(conv.id, "レポートを生成して"):
            events.append(event)

    # progress イベントが含まれることを確認
    progress_events = [e for e in events if e["type"] == "progress"]
    assert len(progress_events) >= 1

    # 最終的に report タイプの assistant_message が返ることを確認
    report_events = [e for e in events if e["type"] == "assistant_message"]
    assert len(report_events) == 1
    assert report_events[0]["message_type"] == "report"
    assert report_events[0]["content"] == "# レポート結果"
    assert "report_id" in report_events[0]

    # run_report が呼ばれたことを確認
    mock_run_report.assert_awaited_once_with(period_days=30)


class TestChatServiceFollowup:
    """フォローアップ質問のテスト."""

    @pytest.mark.asyncio()
    async def test_フォローアップ質問でレポートデータがコンテキストに含まれる(self, tmp_path):
        """レポートスナップショットがある会話でフォローアップ質問すると、レポートデータがコンテキストとして LLM に渡される."""
        # 1. DB を初期化
        db = ChatDB(db_path=tmp_path / "test_followup.db")
        await db.initialize()

        # 2. 会話を作成
        conv = await db.create_conversation()

        # 3. レポートスナップショットを保存
        await db.save_report_snapshot(
            conversation_id=conv.id,
            content="# テストレポート",
            report_data="test data",
        )

        # 4. ユーザーメッセージを事前に追加（履歴用）
        await db.add_message(
            conversation_id=conv.id,
            role=MessageRole.USER,
            content="レポートを見せて",
        )

        # 5. モック LLM を準備
        mock_llm = AsyncMock(spec=LLMClient)
        mock_llm.interpret_message.return_value = {
            "action": "text_response",
            "content": "回答テキスト",
        }

        # 6. stream_response が「回答テキスト」をチャンクで返すように設定
        async def fake_stream(*args, **kwargs):
            yield "回答テキスト"

        mock_llm.stream_response.return_value = fake_stream()

        service = ChatService(db=db, llm=mock_llm)

        # 7. フォローアップ質問を送信
        events = []
        async for event in service.handle_message(conv.id, "異常リソースの詳細は？"):
            events.append(event)

        # 8. LLM interpret_message がレポートコンテキスト付きで呼ばれたことを確認
        call_args = mock_llm.interpret_message.call_args
        assert call_args is not None
        # 第3引数 (report_context) に "test data" が含まれる
        report_context_arg = call_args[0][2]
        assert report_context_arg == "test data"

        # 9. stream_response もレポートコンテキスト付きで呼ばれたことを確認
        stream_call_args = mock_llm.stream_response.call_args
        assert stream_call_args is not None
        stream_report_context = stream_call_args[0][2]
        assert stream_report_context == "test data"

        # 10. stream_chunk イベントが yield されたことを確認
        stream_chunks = [e for e in events if e["type"] == "stream_chunk"]
        assert len(stream_chunks) >= 1
        content_chunks = [e for e in stream_chunks if e["content"]]
        assert any("回答テキスト" in e["content"] for e in content_chunks)
