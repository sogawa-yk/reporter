"""CLI 定義（typer）."""

import asyncio
import logging
import sys
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from reporter.config import ReporterConfig

app = typer.Typer(
    name="reporter",
    help="OCI ヘルスチェックレポート生成エージェント",
)
console = Console(stderr=True)

EXIT_CODE_AGENT_ERROR = 1
EXIT_CODE_CONFIG_ERROR = 2


@app.callback(invoke_without_command=True)
def main(ctx: typer.Context) -> None:
    """OCI ヘルスチェックレポート生成エージェント."""
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())
        raise typer.Exit()


@app.command("report")
def report_command(
    tenant_id: Annotated[
        str,
        typer.Option("--tenant-id", "-t", help="対象テナンシ OCID"),
    ] = "",
    period_days: Annotated[
        int,
        typer.Option("--period-days", "-p", help="コスト集計期間（日数）"),
    ] = 0,
    api_key: Annotated[
        str,
        typer.Option(
            "--api-key",
            "-k",
            help="A2A API キー（省略時は K8s Secret mini-a2a-auth から取得）",
        ),
    ] = "",
    output: Annotated[
        Path | None,
        typer.Option("--output", "-o", help="レポート出力先ファイルパス"),
    ] = None,
) -> None:
    """統合ヘルスチェックレポートを生成する."""
    config = ReporterConfig()

    if tenant_id:
        config.tenant_id = tenant_id
    if period_days > 0:
        config.period_days = period_days
    if api_key:
        config.api_key = api_key

    logging.basicConfig(
        level=getattr(logging, config.log_level.upper(), logging.INFO),
        format="%(levelname)s: %(message)s",
    )

    if not config.api_key:
        config.api_key = _load_api_key_from_secret()

    if not config.tenant_id:
        console.print(
            "[red]エラー: テナンシ ID が指定されていません。[/red]\n"
            "  --tenant-id オプションまたは REPORTER_TENANT_ID 環境変数を設定してください。"
        )
        raise typer.Exit(code=EXIT_CODE_CONFIG_ERROR)

    try:
        report_text = asyncio.run(_generate_report(config))
    except Exception as e:
        console.print(f"[red]エラー: {e}[/red]")
        raise typer.Exit(code=EXIT_CODE_AGENT_ERROR) from None

    if output:
        output.write_text(report_text, encoding="utf-8")
        console.print(f"[green]レポートを保存しました: {output}[/green]")
    else:
        sys.stdout.write(report_text)


@app.command("discover")
def discover_command() -> None:
    """Kubernetes クラスタ内の A2A エージェントを一覧表示する."""
    from reporter.discovery import discover_agents, resolve_agent_roles

    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")

    agents = discover_agents()

    if not agents:
        console.print(
            "[yellow]A2A エージェントが見つかりませんでした。[/yellow]\n"
            "  Service に a2a.protocol/enabled=true ラベルを付与してください。\n"
            "  詳細: docs/a2a-agent-discovery.md"
        )
        raise typer.Exit()

    agents = asyncio.run(resolve_agent_roles(agents))

    table = Table(title="検出された A2A エージェント")
    table.add_column("名前", style="cyan")
    table.add_column("Namespace")
    table.add_column("URL")
    table.add_column("役割")
    table.add_column("説明")

    role_labels = {
        "RESOURCE_SCANNER": "リソーススキャナ",
        "COST_ANALYZER": "コスト分析",
    }

    for agent in agents:
        role_label = role_labels.get(agent.role or "", "不明")
        table.add_row(agent.name, agent.namespace, agent.url, role_label, agent.description)

    console.print(table)


K8S_SECRET_NAME = "mini-a2a-auth"
K8S_SECRET_KEY = "api-key"


def _load_api_key_from_secret() -> str:
    """Kubernetes Secret mini-a2a-auth から API キーを取得する."""
    import subprocess

    try:
        result = subprocess.run(
            [
                "kubectl",
                "get",
                "secret",
                K8S_SECRET_NAME,
                "-o",
                f"jsonpath={{.data.{K8S_SECRET_KEY}}}",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return ""

    if result.returncode != 0 or not result.stdout:
        return ""

    import base64

    try:
        api_key = base64.b64decode(result.stdout).decode()
        console.print(f"  API キーを K8s Secret [cyan]{K8S_SECRET_NAME}[/cyan] から取得")
        return api_key
    except Exception:
        return ""


async def _generate_report(config: ReporterConfig) -> str:
    """レポート生成のメインフロー."""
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

    now = datetime.now(tz=UTC)
    period_end = now
    period_start = now - timedelta(days=config.period_days)
    warnings: list[str] = []

    # サービスディスカバリでエージェントを検出
    with console.status("A2A エージェントを検出中..."):
        agents = discover_agents()
        if agents:
            agents = await resolve_agent_roles(agents)
        role_map = discover_agents_by_role(agents)

    resource_scanner_agent = role_map.get("RESOURCE_SCANNER")
    cost_analyzer_agent = role_map.get("COST_ANALYZER")

    if not resource_scanner_agent and not cost_analyzer_agent:
        raise RuntimeError(
            "A2A エージェントが見つかりません。\n"
            "  以下を確認してください:\n"
            "  1. K8s Service に a2a.protocol/enabled=true ラベルを付与\n"
            "  2. エージェントが起動しているか確認\n"
            "  3. `reporter discover` で検出状況を確認"
        )

    if resource_scanner_agent:
        console.print(
            f"  resource-scanner: [cyan]{resource_scanner_agent.name}[/cyan] "
            f"({resource_scanner_agent.url})"
        )
    else:
        console.print("  [yellow]resource-scanner: 未検出[/yellow]")

    if cost_analyzer_agent:
        console.print(
            f"  cost-analyzer: [cyan]{cost_analyzer_agent.name}[/cyan] "
            f"({cost_analyzer_agent.url})"
        )
    else:
        console.print("  [yellow]cost-analyzer: 未検出[/yellow]")

    # 並行データ取得
    with console.status("エージェントからデータを取得中..."):
        resources, costs = await _fetch_data_from_agents(
            resource_scanner_agent=resource_scanner_agent,
            cost_analyzer_agent=cost_analyzer_agent,
            api_key=config.api_key,
            period_start=period_start,
            period_end=period_end,
            warnings=warnings,
        )

    console.print(f"  リソース: {len(resources)} 件、コスト: {len(costs)} 件を取得")

    with console.status("データを突合中..."):
        reconciled, unmatched_costs, unmatched_resources = reconcile(resources, costs)

    with console.status("異常を検知中..."):
        anomalies = detect_anomalies(reconciled)

    with console.status("サービス別集計中..."):
        service_summaries = aggregate_by_service(reconciled)

    total_cost = _calculate_total_cost(reconciled, costs)
    currency = _determine_currency(reconciled, costs)

    health_report = HealthCheckReport(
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

    return render_report(health_report)


async def _fetch_data_from_agents(
    *,
    resource_scanner_agent: object | None,
    cost_analyzer_agent: object | None,
    api_key: str,
    period_start: datetime,
    period_end: datetime,
    warnings: list[str],
) -> tuple[list, list]:
    """両エージェントから並行してデータを取得する."""
    from reporter.agents.cost_analyzer import CostAnalyzerClient
    from reporter.agents.resource_scanner import ResourceScannerClient
    from reporter.models.cost import CostEntry
    from reporter.models.resource import OciResource

    resources: list[OciResource] = []
    costs: list[CostEntry] = []

    tasks = {}

    if resource_scanner_agent is not None:
        client = ResourceScannerClient(
            base_url=resource_scanner_agent.url, api_key=api_key  # type: ignore[union-attr]
        )
        tasks["resources"] = client.fetch_resources()

    if cost_analyzer_agent is not None:
        client_cost = CostAnalyzerClient(
            base_url=cost_analyzer_agent.url, api_key=api_key  # type: ignore[union-attr]
        )
        tasks["costs"] = client_cost.fetch_costs(period_start, period_end)

    if not tasks:
        return resources, costs

    # 並行実行し、例外も結果として受け取る
    keys = list(tasks.keys())
    results = await asyncio.gather(*tasks.values(), return_exceptions=True)

    for key, result in zip(keys, results):
        if isinstance(result, Exception):
            if key == "resources":
                warnings.append(
                    f"リソース情報を取得できませんでした（resource-scanner 接続エラー）: {result}"
                )
                console.print(f"  [yellow]resource-scanner エラー: {result}[/yellow]")
            elif key == "costs":
                warnings.append(
                    f"コスト情報を取得できませんでした（cost-analyzer 接続エラー）: {result}"
                )
                console.print(f"  [yellow]cost-analyzer エラー: {result}[/yellow]")
        elif key == "resources":
            resources = result
        elif key == "costs":
            costs = result

    return resources, costs


def _calculate_total_cost(
    reconciled: list,
    costs: list,  # noqa: ANN001
) -> Decimal:
    """全体合計コストを算出する."""
    if reconciled:
        return sum((r.total_cost for r in reconciled), Decimal("0"))
    if costs:
        return sum((c.computed_amount for c in costs), Decimal("0"))
    return Decimal("0")


def _determine_currency(
    reconciled: list,
    costs: list,  # noqa: ANN001
) -> str:
    """通貨コードを決定する."""
    if reconciled:
        return str(reconciled[0].currency)
    if costs:
        return str(costs[0].currency)
    return "USD"
