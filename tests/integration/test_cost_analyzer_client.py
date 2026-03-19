"""A2A クライアント結合テスト（respx でモック）."""

from datetime import UTC, datetime
from uuid import uuid4

import httpx
import pytest
import respx

from reporter.agents.base import A2AClientError
from reporter.agents.cost_analyzer import CostAnalyzerClient
from reporter.agents.resource_scanner import ResourceScannerClient

BASE_URL = "http://cost-analyzer.test.svc.cluster.local"
AGENT_CARD_URL = f"{BASE_URL}/.well-known/agent-card.json"
JSONRPC_URL = BASE_URL

AGENT_CARD = {
    "name": "cost-analyzer",
    "description": "OCI リソース・コスト分析エージェント",
    "url": BASE_URL,
    "version": "0.1.0",
    "capabilities": {},
    "defaultInputModes": ["text"],
    "defaultOutputModes": ["text"],
    "skills": [
        {
            "id": "list-resources",
            "name": "リソース一覧取得",
            "description": "テナンシ内の全リソース一覧を取得する",
            "tags": ["oci", "resources"],
        }
    ],
}


def _jsonrpc_success(data: dict) -> dict:
    """JSON-RPC 成功レスポンスを構築する."""
    return {
        "jsonrpc": "2.0",
        "id": "1",
        "result": {
            "kind": "task",
            "id": uuid4().hex,
            "contextId": uuid4().hex,
            "status": {"state": "completed"},
            "artifacts": [
                {
                    "artifactId": uuid4().hex,
                    "parts": [{"kind": "data", "data": data}],
                }
            ],
        },
    }


def _jsonrpc_failed(error_text: str) -> dict:
    """JSON-RPC 失敗レスポンスを構築する."""
    return {
        "jsonrpc": "2.0",
        "id": "1",
        "result": {
            "kind": "task",
            "id": uuid4().hex,
            "contextId": uuid4().hex,
            "status": {
                "state": "failed",
                "message": {
                    "kind": "message",
                    "messageId": uuid4().hex,
                    "role": "agent",
                    "parts": [{"kind": "text", "text": error_text}],
                },
            },
        },
    }


class TestCostAnalyzerClientIntegration:
    """cost-analyzer A2A クライアントの結合テスト."""

    @respx.mock
    async def test_リソース一覧を正常に取得できる(self) -> None:
        respx.get(AGENT_CARD_URL).mock(return_value=httpx.Response(200, json=AGENT_CARD))
        respx.post(BASE_URL).mock(
            return_value=httpx.Response(
                200,
                json=_jsonrpc_success(
                    {
                        "type": "resource_list",
                        "resources": [
                            {
                                "ocid": "ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
                                "display_name": "web-server-01",
                                "resource_type": "Instance",
                                "service": "COMPUTE",
                                "lifecycle_state": "RUNNING",
                                "compartment_id": "ocid1.compartment.oc1..aaaaaa",
                            }
                        ],
                    }
                ),
            )
        )

        client = ResourceScannerClient(base_url=BASE_URL)
        resources = await client.fetch_resources()

        assert len(resources) == 1
        assert resources[0].display_name == "web-server-01"

    @respx.mock
    async def test_コスト情報を正常に取得できる(self) -> None:
        respx.get(AGENT_CARD_URL).mock(return_value=httpx.Response(200, json=AGENT_CARD))
        respx.post(BASE_URL).mock(
            return_value=httpx.Response(
                200,
                json=_jsonrpc_success(
                    {
                        "type": "cost_report",
                        "costs": [
                            {
                                "resource_id": "ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
                                "service": "COMPUTE",
                                "resource_name": "web-server-01",
                                "computed_amount": 150.00,
                                "currency": "USD",
                                "time_usage_started": "2026-02-16T00:00:00Z",
                                "time_usage_ended": "2026-03-18T00:00:00Z",
                            }
                        ],
                    }
                ),
            )
        )

        client = CostAnalyzerClient(base_url=BASE_URL)
        costs = await client.fetch_costs(
            period_start=datetime(2026, 2, 16, tzinfo=UTC),
            period_end=datetime(2026, 3, 18, tzinfo=UTC),
        )

        assert len(costs) == 1
        assert costs[0].computed_amount == 150

    @respx.mock
    async def test_エージェント通信エラー時にエラーを報告する(self) -> None:
        respx.get(AGENT_CARD_URL).mock(side_effect=httpx.ConnectError("接続拒否"))

        client = CostAnalyzerClient(base_url=BASE_URL)
        with pytest.raises(A2AClientError, match="Agent Card の取得に失敗"):
            await client.fetch_costs(
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
            )

    @respx.mock
    async def test_FAILED状態のレスポンスでエラーを報告する(self) -> None:
        respx.get(AGENT_CARD_URL).mock(return_value=httpx.Response(200, json=AGENT_CARD))
        respx.post(BASE_URL).mock(
            return_value=httpx.Response(
                200,
                json=_jsonrpc_failed("テナンシへのアクセス権限がありません"),
            )
        )

        client = CostAnalyzerClient(base_url=BASE_URL)
        with pytest.raises(A2AClientError, match="タスクの実行に失敗"):
            await client.fetch_costs(
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
            )

    @respx.mock
    async def test_リソース一覧取得失敗時にエラーを送出する(self) -> None:
        respx.get(AGENT_CARD_URL).mock(return_value=httpx.Response(200, json=AGENT_CARD))
        respx.post(BASE_URL).mock(
            return_value=httpx.Response(
                200,
                json=_jsonrpc_failed("このエージェントはリソース一覧をサポートしていません"),
            )
        )

        client = ResourceScannerClient(base_url=BASE_URL)
        with pytest.raises(A2AClientError, match="タスクの実行に失敗"):
            await client.fetch_resources()
