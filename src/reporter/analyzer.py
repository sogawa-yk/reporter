"""異常検知・コストサービス集計."""

from collections import defaultdict
from decimal import Decimal

from reporter.models.report import (
    AnomalyType,
    ReconciliationResult,
    ServiceCostSummary,
)


def detect_anomalies(
    reconciled: list[ReconciliationResult],
) -> list[ReconciliationResult]:
    """STOPPED 状態かつ課金ありのリソースを検出する."""
    anomalies: list[ReconciliationResult] = []
    for item in reconciled:
        if (
            item.resource is not None
            and item.resource.lifecycle_state == "STOPPED"
            and item.total_cost > 0
        ):
            item.anomaly = AnomalyType.STOPPED_BUT_CHARGED
            anomalies.append(item)
    return anomalies


def aggregate_by_service(
    reconciled: list[ReconciliationResult],
) -> list[ServiceCostSummary]:
    """突合結果をサービス別に集計し、コスト降順でソートする."""
    service_map: dict[str, list[ReconciliationResult]] = defaultdict(list)

    for item in reconciled:
        service_name = _get_service_name(item)
        service_map[service_name].append(item)

    summaries: list[ServiceCostSummary] = []
    for service, items in service_map.items():
        total_cost = sum((i.total_cost for i in items), Decimal("0"))
        currency = items[0].currency if items else "USD"
        summaries.append(
            ServiceCostSummary(
                service=service,
                total_cost=total_cost,
                currency=currency,
                resources=items,
            )
        )

    summaries.sort(key=lambda s: s.total_cost, reverse=True)
    return summaries


def _get_service_name(item: ReconciliationResult) -> str:
    """ReconciliationResult からサービス名を取得する."""
    if item.resource is not None:
        return item.resource.service
    if item.costs:
        return item.costs[0].service
    return "UNKNOWN"
