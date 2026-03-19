"""WebSocket 結合テスト."""

import json

import pytest
from fastapi import FastAPI
from starlette.testclient import TestClient
from unittest.mock import AsyncMock, MagicMock, patch

from reporter.web.db import ChatDB
from reporter.web.routes import router
from reporter.web.ws import ws_router


@pytest.fixture
async def ws_app(tmp_path):
    """WebSocket テスト用アプリケーションと DB を準備する."""
    app = FastAPI()
    app.include_router(router, prefix="/api")
    app.include_router(ws_router)
    db = ChatDB(db_path=tmp_path / "test_ws.db")
    await db.initialize()
    app.state.db = db
    return app, db


class TestWebSocket:
    """WebSocket 接続テスト."""

    async def test_空メッセージでエラーが返る(self, ws_app):
        """空のメッセージを送信するとエラーが返ることを確認する."""
        app, db = ws_app
        conv = await db.create_conversation()

        client = TestClient(app)
        with client.websocket_connect(f"/ws/{conv.id}") as ws:
            ws.send_text(json.dumps({"type": "user_message", "content": ""}))
            data = ws.receive_json(mode="text")
            assert data["type"] == "error"
            assert "空" in data["content"]

    async def test_不正なJSONでエラーが返る(self, ws_app):
        """不正な JSON を送信するとエラーが返ることを確認する."""
        app, db = ws_app
        conv = await db.create_conversation()

        client = TestClient(app)
        with client.websocket_connect(f"/ws/{conv.id}") as ws:
            ws.send_text("これはJSONではない")
            data = ws.receive_json(mode="text")
            assert data["type"] == "error"
            assert "不正" in data["content"]

    async def test_未知のメッセージタイプでエラーが返る(self, ws_app):
        """未知のメッセージタイプを送信するとエラーが返ることを確認する."""
        app, db = ws_app
        conv = await db.create_conversation()

        client = TestClient(app)
        with client.websocket_connect(f"/ws/{conv.id}") as ws:
            ws.send_text(json.dumps({"type": "unknown_type", "content": "テスト"}))
            data = ws.receive_json(mode="text")
            assert data["type"] == "error"
            assert "未知" in data["content"]
