"""レポート生成ランナー（既存 CLI ロジックの再利用）."""

import asyncio
import json
import logging
from datetime import UTC, datetime, timedelta
from decimal import Decimal

from reporter.config import ReporterConfig

logger = logging.getLogger(__name__)


async def run_report(period_days: int = 30) -> tuple[str, str]:
    """レポートを生成し、(markdown_text, json_data) のタプルを返す."""
    from reporter.agents.cost_analyzer import CostAnalyzerClient
    from reporter.agents.resource_scanner import ResourceScannerClient
    from reporter.analyzer import aggregate_by_service, detect_anomalies
    from reporter.discovery import (
        discover_agents,
        discover_agents_by_role,
        resolve_agent_roles,
    )
    from reporter.models.report import HealthCheckReport
    from reporter.reconciler import reconcile
    from reporter.report.generator import render_report

    config = ReporterConfig()
    now = datetime.now(tz=UTC)
    period_end = now
    period_start = now - timedelta(days=period_days)
    warnings: list[str] = []

    # エージェント検出
    agents = discover_agents()
    if agents:
        agents = await resolve_agent_roles(agents)
    role_map = discover_agents_by_role(agents)

    resource_scanner_agent = role_map.get("RESOURCE_SCANNER")
    cost_analyzer_agent = role_map.get("COST_ANALYZER")

    if not resource_scanner_agent and not cost_analyzer_agent:
        raise RuntimeError("A2A エージェントが見つかりません。")

    # 並行データ取得
    resources = []
    costs = []
    tasks = {}

    if resource_scanner_agent:
        rs_client = ResourceScannerClient(
            base_url=resource_scanner_agent.url, api_key=config.api_key
        )
        tasks["resources"] = rs_client.fetch_resources()

    if cost_analyzer_agent:
        ca_client = CostAnalyzerClient(
            base_url=cost_analyzer_agent.url, api_key=config.api_key
        )
        tasks["costs"] = ca_client.fetch_costs(period_start, period_end)

    if tasks:
        keys = list(tasks.keys())
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)

        for key, result in zip(keys, results):
            if isinstance(result, Exception):
                warnings.append(f"{key} の取得に失敗: {result}")
            elif key == "resources":
                resources = result
            elif key == "costs":
                costs = result

    # 突合・分析
    reconciled, unmatched_costs, unmatched_resources = reconcile(resources, costs)
    anomalies = detect_anomalies(reconciled)
    service_summaries = aggregate_by_service(reconciled)

    total_cost = sum((r.total_cost for r in reconciled), Decimal("0")) if reconciled else Decimal("0")
    currency = str(reconciled[0].currency) if reconciled else "USD"

    report = HealthCheckReport(
        generated_at=now,
        tenant_id=config.tenant_id,
        period_start=period_start,
        period_end=period_end,
        reconciled_items=reconciled,
        anomalies=anomalies,
        service_summaries=service_summaries,
        unmatched_costs=unmatched_costs,
        unmatched_resources=unmatched_resources,
        total_cost=total_cost,
        currency=currency,
        warnings=warnings,
    )

    report_text = render_report(report)

    # LLM コンテキスト用の構造化データ
    report_data = json.dumps(
        {
            "total_cost": str(total_cost),
            "currency": currency,
            "resource_count": len(resources),
            "cost_count": len(costs),
            "anomaly_count": len(anomalies),
            "service_count": len(service_summaries),
            "warnings": warnings,
            "anomalies": [
                {
                    "resource": r.resource.display_name if r.resource else "N/A",
                    "service": r.resource.service if r.resource else "N/A",
                    "cost": str(r.total_cost),
                }
                for r in anomalies
            ],
            "top_services": [
                {"service": s.service, "cost": str(s.total_cost)}
                for s in service_summaries[:5]
            ],
        },
        ensure_ascii=False,
    )

    return report_text, report_data
