"""K8s 上 WebSocket 結合テスト."""

import json
import os
import pytest
import websockets

BASE_URL = os.environ.get("REPORTER_WEB_URL", "")
pytestmark = pytest.mark.skipif(not BASE_URL, reason="REPORTER_WEB_URL が未設定")


def _ws_url(path: str) -> str:
    return BASE_URL.replace("https://", "wss://").replace("http://", "ws://") + path


class TestK8sWebSocket:
    """K8s 上でのWebSocket結合テスト."""

    async def test_WebSocket接続が確立できる(self):
        import httpx
        # First create a conversation
        async with httpx.AsyncClient(verify=False) as client:
            res = await client.post(f"{BASE_URL}/api/conversations")
            conv_id = res.json()["id"]

        async with websockets.connect(_ws_url(f"/ws/{conv_id}"), ssl=True) as ws:
            # Connection established successfully
            # Send a simple message to test
            await ws.send(json.dumps({"type": "user_message", "content": "テスト"}))
            # Should receive at least one response
            response = await ws.recv()
            data = json.loads(response)
            assert "type" in data
