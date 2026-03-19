"""OCID 突合ロジック."""

from collections import defaultdict

from reporter.models.cost import CostEntry
from reporter.models.report import ReconciliationResult
from reporter.models.resource import OciResource


def reconcile(
    resources: list[OciResource],
    costs: list[CostEntry],
) -> tuple[list[ReconciliationResult], list[CostEntry], list[OciResource]]:
    """リソースとコストを OCID で突合する.

    Returns:
        tuple of:
            - reconciled: 突合されたリソース+コストの結果リスト
            - unmatched_costs: リソースに紐づかないコスト（resource_id=None）
            - unmatched_resources: コストが存在しないリソース
    """
    resource_map: dict[str, OciResource] = {r.ocid: r for r in resources}

    costs_by_resource: dict[str, list[CostEntry]] = defaultdict(list)
    unmatched_costs: list[CostEntry] = []

    for cost in costs:
        if cost.resource_id is None:
            unmatched_costs.append(cost)
        else:
            costs_by_resource[cost.resource_id].append(cost)

    reconciled: list[ReconciliationResult] = []
    matched_resource_ocids: set[str] = set()

    for resource_id, resource_costs in costs_by_resource.items():
        resource = resource_map.get(resource_id)
        if resource is not None:
            matched_resource_ocids.add(resource_id)

        reconciled.append(
            ReconciliationResult(
                resource=resource,
                costs=resource_costs,
            )
        )

    unmatched_resources = [r for r in resources if r.ocid not in matched_resource_ocids]

    return reconciled, unmatched_costs, unmatched_resources
