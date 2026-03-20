"""Web API 統合テスト."""

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from reporter.models.conversation import MessageRole
from reporter.web.db import ChatDB
from reporter.web.routes import router


@pytest.fixture
async def app_client(tmp_path):
    """テスト用アプリケーションと一時 DB を準備する."""
    app = FastAPI()
    app.include_router(router, prefix="/api")
    db = ChatDB(db_path=tmp_path / "test.db")
    await db.initialize()
    app.state.db = db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # client に db 参照を付与してテストからアクセスできるようにする
        client._test_db = db  # type: ignore[attr-defined]
        yield client


@pytest.mark.asyncio
async def test_会話一覧が空で取得できる(app_client: AsyncClient):
    """会話が存在しない状態で一覧取得が空リストを返す."""
    resp = await app_client.get("/api/conversations")
    assert resp.status_code == 200
    data = resp.json()
    assert data == {"conversations": []}


@pytest.mark.asyncio
async def test_会話を作成できる(app_client: AsyncClient):
    """POST で会話を作成し 201 と id が返る."""
    resp = await app_client.post("/api/conversations")
    assert resp.status_code == 201
    data = resp.json()
    assert "id" in data
    assert "title" in data
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_会話のメッセージを取得できる(app_client: AsyncClient):
    """作成直後の会話のメッセージ一覧が空で返る."""
    create_resp = await app_client.post("/api/conversations")
    conv_id = create_resp.json()["id"]

    resp = await app_client.get(f"/api/conversations/{conv_id}/messages")
    assert resp.status_code == 200
    data = resp.json()
    assert data == {"messages": []}


@pytest.mark.asyncio
async def test_存在しない会話は404(app_client: AsyncClient):
    """存在しない会話 ID でメッセージ取得すると 404 を返す."""
    resp = await app_client.get("/api/conversations/nonexistent/messages")
    assert resp.status_code == 404


@pytest.mark.asyncio
async def test_会話を削除できる(app_client: AsyncClient):
    """会話を作成後削除し、一覧から消えることを確認する."""
    create_resp = await app_client.post("/api/conversations")
    conv_id = create_resp.json()["id"]

    delete_resp = await app_client.delete(f"/api/conversations/{conv_id}")
    assert delete_resp.status_code == 204

    list_resp = await app_client.get("/api/conversations")
    assert list_resp.json() == {"conversations": []}


class TestConversationHistory:
    """会話履歴の結合テスト."""

    @pytest.mark.asyncio
    async def test_会話作成後にメッセージを追加して履歴を取得できる(self, app_client: AsyncClient):
        """会話を作成し、DB 経由でメッセージを追加し、API で履歴を取得できることを確認する."""
        # 1. 会話を作成
        create_resp = await app_client.post("/api/conversations")
        assert create_resp.status_code == 201
        conv_id = create_resp.json()["id"]

        # 2. DB 経由でメッセージを追加
        db: ChatDB = app_client._test_db  # type: ignore[attr-defined]
        await db.add_message(
            conversation_id=conv_id,
            role=MessageRole.USER,
            content="最初のメッセージ",
        )
        await db.add_message(
            conversation_id=conv_id,
            role=MessageRole.ASSISTANT,
            content="応答メッセージ",
        )
        await db.add_message(
            conversation_id=conv_id,
            role=MessageRole.USER,
            content="2番目の質問",
        )

        # 3. API でメッセージ履歴を取得
        resp = await app_client.get(f"/api/conversations/{conv_id}/messages")
        assert resp.status_code == 200
        data = resp.json()
        messages = data["messages"]

        # 4. 3件のメッセージが時系列順で返ることを確認
        assert len(messages) == 3
        assert messages[0]["content"] == "最初のメッセージ"
        assert messages[0]["role"] == "user"
        assert messages[1]["content"] == "応答メッセージ"
        assert messages[1]["role"] == "assistant"
        assert messages[2]["content"] == "2番目の質問"
        assert messages[2]["role"] == "user"

    @pytest.mark.asyncio
    async def test_複数会話が一覧に表示される(self, app_client: AsyncClient):
        """3つの会話を作成し、一覧に全て表示されることを確認する."""
        # 1. 3つの会話を作成
        for _ in range(3):
            resp = await app_client.post("/api/conversations")
            assert resp.status_code == 201

        # 2. 一覧を取得
        list_resp = await app_client.get("/api/conversations")
        assert list_resp.status_code == 200
        data = list_resp.json()

        # 3. 3件の会話が返ることを確認
        assert len(data["conversations"]) == 3

    @pytest.mark.asyncio
    async def test_会話削除後に一覧から消える(self, app_client: AsyncClient):
        """会話を作成して削除し、一覧から消えることを確認する."""
        # 1. 会話を作成
        create_resp = await app_client.post("/api/conversations")
        conv_id = create_resp.json()["id"]

        # 2. 削除
        delete_resp = await app_client.delete(f"/api/conversations/{conv_id}")
        assert delete_resp.status_code == 204

        # 3. 一覧を取得
        list_resp = await app_client.get("/api/conversations")
        assert list_resp.status_code == 200
        data = list_resp.json()

        # 4. 空リストであることを確認
        assert data["conversations"] == []
