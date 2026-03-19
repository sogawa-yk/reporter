"""A2A レスポンスパースの契約テスト."""

from typing import Any
from uuid import uuid4

import pytest

from reporter.agents.base import A2AClientError
from reporter.agents.cost_analyzer import CostAnalyzerClient
from reporter.agents.resource_scanner import ResourceScannerClient


def _make_success_response(data: dict[str, Any]) -> Any:
    """DataPart 付きの正常レスポンスを構築する."""
    from a2a.types import (
        Artifact,
        DataPart,
        SendMessageSuccessResponse,
        Task,
        TaskState,
        TaskStatus,
    )

    class FakeResponse:
        def __init__(self, inner: Any) -> None:
            self.root = inner

    return FakeResponse(
        SendMessageSuccessResponse(
            id="1",
            result=Task(
                id=uuid4().hex,
                contextId=uuid4().hex,
                status=TaskStatus(state=TaskState.completed),
                artifacts=[
                    Artifact(
                        artifactId=uuid4().hex,
                        parts=[DataPart(data=data)],
                    )
                ],
            ),
        )
    )


def _make_failed_response(error_text: str) -> Any:
    """FAILED 状態のレスポンスを構築する."""
    from a2a.types import (
        Message,
        Role,
        SendMessageSuccessResponse,
        Task,
        TaskState,
        TaskStatus,
        TextPart,
    )

    class FakeResponse:
        def __init__(self, inner: Any) -> None:
            self.root = inner

    return FakeResponse(
        SendMessageSuccessResponse(
            id="1",
            result=Task(
                id=uuid4().hex,
                contextId=uuid4().hex,
                status=TaskStatus(
                    state=TaskState.failed,
                    message=Message(
                        messageId=uuid4().hex,
                        role=Role.agent,
                        parts=[TextPart(text=error_text)],
                    ),
                ),
            ),
        )
    )


def _make_input_required_response() -> Any:
    """INPUT_REQUIRED 状態のレスポンスを構築する."""
    from a2a.types import (
        SendMessageSuccessResponse,
        Task,
        TaskState,
        TaskStatus,
    )

    class FakeResponse:
        def __init__(self, inner: Any) -> None:
            self.root = inner

    return FakeResponse(
        SendMessageSuccessResponse(
            id="1",
            result=Task(
                id=uuid4().hex,
                contextId=uuid4().hex,
                status=TaskStatus(state=TaskState.input_required),
            ),
        )
    )


class TestA2AResponseParsing:
    """A2A レスポンスパースのテスト."""

    def test_正常なリソースレスポンスをパースできる(self) -> None:
        client = ResourceScannerClient(base_url="http://localhost:9999")
        data = {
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
        resources = client._parse_resources(data)
        assert len(resources) == 1
        assert resources[0].display_name == "web-server-01"
        assert resources[0].lifecycle_state == "RUNNING"

    def test_正常なコストレスポンスをパースできる(self) -> None:
        client = CostAnalyzerClient(base_url="http://localhost:9999")
        data = {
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
        from datetime import UTC, datetime

        costs = client._parse_costs(
            data,
            datetime(2026, 2, 16, tzinfo=UTC),
            datetime(2026, 3, 18, tzinfo=UTC),
        )
        assert len(costs) == 1
        assert costs[0].service == "COMPUTE"
        assert costs[0].computed_amount == 150

    def test_FAILED状態のエラーメッセージを抽出できる(self) -> None:
        client = CostAnalyzerClient(base_url="http://localhost:9999")
        response = _make_failed_response("テナンシへのアクセス権限がありません")
        with pytest.raises(A2AClientError, match="タスクの実行に失敗"):
            client._extract_data(response)

    def test_INPUT_REQUIRED状態で適切なエラーを返す(self) -> None:
        client = CostAnalyzerClient(base_url="http://localhost:9999")
        response = _make_input_required_response()
        with pytest.raises(A2AClientError, match="追加入力を要求"):
            client._extract_data(response)

    def test_正常なDataPartからデータを抽出できる(self) -> None:
        client = CostAnalyzerClient(base_url="http://localhost:9999")
        data = {"type": "resource_list", "resources": []}
        response = _make_success_response(data)
        result = client._extract_data(response)
        assert result["type"] == "resource_list"

    def test_不正なリソースデータはスキップされる(self) -> None:
        client = ResourceScannerClient(base_url="http://localhost:9999")
        data = {
            "resources": [
                {"invalid": "data"},
                {
                    "ocid": "ocid1.instance.oc1.ap-tokyo-1.valid",
                    "display_name": "valid",
                    "resource_type": "Instance",
                    "service": "COMPUTE",
                    "lifecycle_state": "RUNNING",
                    "compartment_id": "ocid1.compartment.oc1..aaaaaa",
                },
            ]
        }
        resources = client._parse_resources(data)
        assert len(resources) == 1
        assert resources[0].display_name == "valid"
