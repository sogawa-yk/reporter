"""マルチエージェント統合テスト."""

import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest

from reporter.agents.base import A2AClientError
from reporter.discovery import DiscoveredAgent, discover_agents_by_role


class TestDiscoverAgentsByRole:
    """役割別エージェント検出の統合テスト."""

    def test_両エージェントを役割別に整理できる(self):
        agents = [
            DiscoveredAgent(
                name="resource-scanner",
                namespace="default",
                url="http://rs:9999",
                card_path="/.well-known/agent-card.json",
                description="",
                port=9999,
                role="RESOURCE_SCANNER",
                skills=["list-resources"],
            ),
            DiscoveredAgent(
                name="cost-analyzer",
                namespace="default",
                url="http://ca:9999",
                card_path="/.well-known/agent-card.json",
                description="",
                port=9999,
                role="COST_ANALYZER",
                skills=["cost-report"],
            ),
        ]
        role_map = discover_agents_by_role(agents)
        assert "RESOURCE_SCANNER" in role_map
        assert "COST_ANALYZER" in role_map
        assert role_map["RESOURCE_SCANNER"].name == "resource-scanner"
        assert role_map["COST_ANALYZER"].name == "cost-analyzer"


class TestFetchDataFromAgents:
    """マルチエージェント並行取得の統合テスト."""

    async def test_両エージェントからデータを並行取得できる(self):
        from reporter.cli import _fetch_data_from_agents
        from reporter.models.cost import CostEntry
        from reporter.models.resource import OciResource

        mock_resource = OciResource(
            ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            display_name="test",
            resource_type="Instance",
            service="COMPUTE",
            lifecycle_state="RUNNING",
            compartment_id="ocid1.compartment.oc1..aaaaaa",
        )
        mock_cost = CostEntry(
            resource_id="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            service="COMPUTE",
            computed_amount=Decimal("100"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        )

        rs_agent = DiscoveredAgent(
            name="rs", namespace="default", url="http://rs:9999",
            card_path="/", description="", port=9999, role="RESOURCE_SCANNER",
        )
        ca_agent = DiscoveredAgent(
            name="ca", namespace="default", url="http://ca:9999",
            card_path="/", description="", port=9999, role="COST_ANALYZER",
        )

        warnings: list[str] = []
        with patch("reporter.agents.resource_scanner.ResourceScannerClient") as MockRS, \
             patch("reporter.agents.cost_analyzer.CostAnalyzerClient") as MockCA:
            MockRS.return_value.fetch_resources = AsyncMock(return_value=[mock_resource])
            MockCA.return_value.fetch_costs = AsyncMock(return_value=[mock_cost])

            resources, costs = await _fetch_data_from_agents(
                resource_scanner_agent=rs_agent,
                cost_analyzer_agent=ca_agent,
                api_key="",
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
                warnings=warnings,
            )

        assert len(resources) == 1
        assert len(costs) == 1
        assert len(warnings) == 0

    async def test_resource_scanner失敗時にコストのみ取得できる(self):
        from reporter.cli import _fetch_data_from_agents
        from reporter.models.cost import CostEntry

        mock_cost = CostEntry(
            resource_id=None,
            service="COMPUTE",
            computed_amount=Decimal("100"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        )

        rs_agent = DiscoveredAgent(
            name="rs", namespace="default", url="http://rs:9999",
            card_path="/", description="", port=9999, role="RESOURCE_SCANNER",
        )
        ca_agent = DiscoveredAgent(
            name="ca", namespace="default", url="http://ca:9999",
            card_path="/", description="", port=9999, role="COST_ANALYZER",
        )

        warnings: list[str] = []
        with patch("reporter.agents.resource_scanner.ResourceScannerClient") as MockRS, \
             patch("reporter.agents.cost_analyzer.CostAnalyzerClient") as MockCA:
            MockRS.return_value.fetch_resources = AsyncMock(
                side_effect=A2AClientError("接続エラー"),
            )
            MockCA.return_value.fetch_costs = AsyncMock(return_value=[mock_cost])

            resources, costs = await _fetch_data_from_agents(
                resource_scanner_agent=rs_agent,
                cost_analyzer_agent=ca_agent,
                api_key="",
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
                warnings=warnings,
            )

        assert len(resources) == 0
        assert len(costs) == 1
        assert len(warnings) == 1
        assert "resource-scanner" in warnings[0]

    async def test_cost_analyzer失敗時にリソースのみ取得できる(self):
        from reporter.cli import _fetch_data_from_agents
        from reporter.models.resource import OciResource

        mock_resource = OciResource(
            ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            display_name="test",
            resource_type="Instance",
            service="COMPUTE",
            lifecycle_state="RUNNING",
            compartment_id="ocid1.compartment.oc1..aaaaaa",
        )

        rs_agent = DiscoveredAgent(
            name="rs", namespace="default", url="http://rs:9999",
            card_path="/", description="", port=9999, role="RESOURCE_SCANNER",
        )
        ca_agent = DiscoveredAgent(
            name="ca", namespace="default", url="http://ca:9999",
            card_path="/", description="", port=9999, role="COST_ANALYZER",
        )

        warnings: list[str] = []
        with patch("reporter.agents.resource_scanner.ResourceScannerClient") as MockRS, \
             patch("reporter.agents.cost_analyzer.CostAnalyzerClient") as MockCA:
            MockRS.return_value.fetch_resources = AsyncMock(return_value=[mock_resource])
            MockCA.return_value.fetch_costs = AsyncMock(
                side_effect=A2AClientError("接続エラー"),
            )

            resources, costs = await _fetch_data_from_agents(
                resource_scanner_agent=rs_agent,
                cost_analyzer_agent=ca_agent,
                api_key="",
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
                warnings=warnings,
            )

        assert len(resources) == 1
        assert len(costs) == 0
        assert len(warnings) == 1
        assert "cost-analyzer" in warnings[0]

    async def test_両エージェント失敗時に警告が2件追加される(self):
        from reporter.cli import _fetch_data_from_agents

        rs_agent = DiscoveredAgent(
            name="rs", namespace="default", url="http://rs:9999",
            card_path="/", description="", port=9999, role="RESOURCE_SCANNER",
        )
        ca_agent = DiscoveredAgent(
            name="ca", namespace="default", url="http://ca:9999",
            card_path="/", description="", port=9999, role="COST_ANALYZER",
        )

        warnings: list[str] = []
        with patch("reporter.agents.resource_scanner.ResourceScannerClient") as MockRS, \
             patch("reporter.agents.cost_analyzer.CostAnalyzerClient") as MockCA:
            MockRS.return_value.fetch_resources = AsyncMock(
                side_effect=A2AClientError("RS エラー"),
            )
            MockCA.return_value.fetch_costs = AsyncMock(
                side_effect=A2AClientError("CA エラー"),
            )

            resources, costs = await _fetch_data_from_agents(
                resource_scanner_agent=rs_agent,
                cost_analyzer_agent=ca_agent,
                api_key="",
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
                warnings=warnings,
            )

        assert len(resources) == 0
        assert len(costs) == 0
        assert len(warnings) == 2

    async def test_片方のエージェントのみ指定時はもう片方を省略する(self):
        from reporter.cli import _fetch_data_from_agents
        from reporter.models.cost import CostEntry

        mock_cost = CostEntry(
            resource_id=None,
            service="COMPUTE",
            computed_amount=Decimal("50"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        )

        ca_agent = DiscoveredAgent(
            name="ca", namespace="default", url="http://ca:9999",
            card_path="/", description="", port=9999, role="COST_ANALYZER",
        )

        warnings: list[str] = []
        with patch("reporter.agents.cost_analyzer.CostAnalyzerClient") as MockCA:
            MockCA.return_value.fetch_costs = AsyncMock(return_value=[mock_cost])

            resources, costs = await _fetch_data_from_agents(
                resource_scanner_agent=None,
                cost_analyzer_agent=ca_agent,
                api_key="",
                period_start=datetime(2026, 2, 16, tzinfo=UTC),
                period_end=datetime(2026, 3, 18, tzinfo=UTC),
                warnings=warnings,
            )

        assert len(resources) == 0
        assert len(costs) == 1
        assert len(warnings) == 0
