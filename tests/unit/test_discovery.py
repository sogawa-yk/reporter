"""エージェント役割識別ロジックの単体テスト."""

import pytest

from reporter.discovery import (
    DiscoveredAgent,
    _identify_role,
    _identify_role_by_name,
    discover_agents_by_role,
)


def _make_agent(
    name: str,
    role: str | None = None,
    skills: list[str] | None = None,
) -> DiscoveredAgent:
    """テスト用 DiscoveredAgent を生成するヘルパー."""
    return DiscoveredAgent(
        name=name,
        namespace="default",
        url=f"http://{name}.default.svc.cluster.local:8080",
        card_path="/.well-known/agent-card.json",
        description="",
        port=8080,
        role=role,
        skills=skills or [],
    )


class TestDiscoveryRoleIdentification:
    """エージェント役割識別のテスト."""

    def test_名前にresource_scannerを含むエージェントの役割を識別できる(self) -> None:
        role = _identify_role_by_name("oci-resource-scanner-agent")
        assert role == "RESOURCE_SCANNER"

    def test_名前にcost_analyzerを含むエージェントの役割を識別できる(self) -> None:
        role = _identify_role_by_name("oci-cost-analyzer-agent")
        assert role == "COST_ANALYZER"

    def test_スキルIDからリソーススキャナを識別できる(self) -> None:
        role = _identify_role("unknown-agent", ["list-resources"])
        assert role == "RESOURCE_SCANNER"

    def test_スキルIDからコスト分析を識別できる(self) -> None:
        role = _identify_role("unknown-agent", ["cost-report"])
        assert role == "COST_ANALYZER"

    def test_不明なエージェント名はNoneを返す(self) -> None:
        role = _identify_role_by_name("totally-unknown-agent")
        assert role is None

    def test_複数エージェントを役割別に整理できる(self) -> None:
        agents = [
            _make_agent("resource-scanner", role="RESOURCE_SCANNER"),
            _make_agent("cost-analyzer", role="COST_ANALYZER"),
        ]
        role_map = discover_agents_by_role(agents)
        assert "RESOURCE_SCANNER" in role_map
        assert "COST_ANALYZER" in role_map
        assert role_map["RESOURCE_SCANNER"].name == "resource-scanner"
        assert role_map["COST_ANALYZER"].name == "cost-analyzer"

    def test_同一役割のエージェントが複数ある場合は最初のものを使用する(self) -> None:
        agents = [
            _make_agent("resource-scanner-1", role="RESOURCE_SCANNER"),
            _make_agent("resource-scanner-2", role="RESOURCE_SCANNER"),
        ]
        role_map = discover_agents_by_role(agents)
        assert role_map["RESOURCE_SCANNER"].name == "resource-scanner-1"
        assert len(role_map) == 1

    def test_roleがNoneのエージェントはスキップされる(self) -> None:
        agents = [
            _make_agent("unknown-agent", role=None),
            _make_agent("cost-analyzer", role="COST_ANALYZER"),
        ]
        role_map = discover_agents_by_role(agents)
        assert len(role_map) == 1
        assert "COST_ANALYZER" in role_map
