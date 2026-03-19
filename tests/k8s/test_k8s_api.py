"""K8s 上 REST API 結合テスト.

REPORTER_WEB_URL 環境変数にデプロイ済み URL を指定して実行する。
例: REPORTER_WEB_URL=https://reporter.sogawa-yk.com pytest tests/k8s/ -v
"""

import os
import pytest
import httpx

BASE_URL = os.environ.get("REPORTER_WEB_URL", "")
pytestmark = pytest.mark.skipif(not BASE_URL, reason="REPORTER_WEB_URL が未設定")


class TestK8sApi:
    """K8s 上でのAPI結合テスト."""

    async def test_チャットUIが表示される(self):
        async with httpx.AsyncClient(verify=False) as client:
            response = await client.get(f"{BASE_URL}/")
        assert response.status_code == 200
        assert "OCI ヘルスチェック" in response.text

    async def test_会話一覧APIが動作する(self):
        async with httpx.AsyncClient(verify=False) as client:
            response = await client.get(f"{BASE_URL}/api/conversations")
        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data

    async def test_会話を作成できる(self):
        async with httpx.AsyncClient(verify=False) as client:
            response = await client.post(f"{BASE_URL}/api/conversations")
        assert response.status_code == 201
        data = response.json()
        assert "id" in data

    async def test_会話作成とメッセージ取得の往復(self):
        async with httpx.AsyncClient(verify=False) as client:
            # Create
            create_res = await client.post(f"{BASE_URL}/api/conversations")
            conv_id = create_res.json()["id"]
            # Get messages
            msg_res = await client.get(f"{BASE_URL}/api/conversations/{conv_id}/messages")
            assert msg_res.status_code == 200
            assert msg_res.json()["messages"] == []
            # Delete
            del_res = await client.delete(f"{BASE_URL}/api/conversations/{conv_id}")
            assert del_res.status_code == 204
