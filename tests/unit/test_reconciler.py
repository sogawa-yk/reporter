"""reconciler の単体テスト."""

from datetime import UTC, datetime
from decimal import Decimal

from reporter.models.cost import CostEntry
from reporter.models.resource import OciResource
from reporter.reconciler import reconcile


class TestReconcile:
    """OCID 突合ロジックのテスト."""

    def test_OCIDが一致するリソースとコストが突合される(
        self, sample_resources: list[OciResource], sample_costs: list[CostEntry]
    ) -> None:
        reconciled, unmatched_costs, unmatched_resources = reconcile(sample_resources, sample_costs)

        matched_ocids = {r.resource.ocid for r in reconciled if r.resource is not None}
        assert "ocid1.instance.oc1.ap-tokyo-1.aaaaaa01" in matched_ocids
        assert "ocid1.instance.oc1.ap-tokyo-1.aaaaaa02" in matched_ocids
        assert "ocid1.autonomousdatabase.oc1.ap-tokyo-1.aaaaaa03" in matched_ocids

    def test_コスト情報なしのリソースがunmatched_resourcesに含まれる(self) -> None:
        resources = [
            OciResource(
                ocid="ocid1.instance.oc1.ap-tokyo-1.no-cost",
                display_name="no-cost-server",
                resource_type="Instance",
                service="COMPUTE",
                lifecycle_state="RUNNING",
                compartment_id="ocid1.compartment.oc1..aaaaaa",
            )
        ]
        costs: list[CostEntry] = []

        reconciled, unmatched_costs, unmatched_resources = reconcile(resources, costs)

        assert len(unmatched_resources) == 1
        assert unmatched_resources[0].display_name == "no-cost-server"

    def test_リソース情報なしのコストがunmatched_costsに含まれる(
        self, sample_resources: list[OciResource], sample_costs: list[CostEntry]
    ) -> None:
        reconciled, unmatched_costs, unmatched_resources = reconcile(sample_resources, sample_costs)

        # NETWORKING コスト（resource_id=None）は unmatched_costs に入る
        assert len(unmatched_costs) == 1
        assert unmatched_costs[0].service == "NETWORKING"

    def test_空データで正常に処理できる(self) -> None:
        reconciled, unmatched_costs, unmatched_resources = reconcile([], [])

        assert reconciled == []
        assert unmatched_costs == []
        assert unmatched_resources == []

    def test_突合結果のtotal_costが正しく算出される(
        self, sample_resources: list[OciResource], sample_costs: list[CostEntry]
    ) -> None:
        reconciled, _, _ = reconcile(sample_resources, sample_costs)

        web_server = next(
            r for r in reconciled if r.resource and r.resource.display_name == "web-server-01"
        )
        assert web_server.total_cost == Decimal("150.00")

    def test_resource_idがNoneのコストはunmatched_costsに分類される(self) -> None:
        resources: list[OciResource] = []
        costs = [
            CostEntry(
                resource_id=None,
                service="NETWORKING",
                computed_amount=Decimal("10.00"),
                currency="USD",
                time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
                time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
            )
        ]

        reconciled, unmatched_costs, unmatched_resources = reconcile(resources, costs)

        assert len(unmatched_costs) == 1
        assert unmatched_costs[0].service == "NETWORKING"

    def test_削除済みリソースのコストは突合不可として処理される(self) -> None:
        resources: list[OciResource] = []
        costs = [
            CostEntry(
                resource_id="ocid1.instance.oc1.ap-tokyo-1.deleted",
                service="COMPUTE",
                resource_name="deleted-server",
                computed_amount=Decimal("50.00"),
                currency="USD",
                time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
                time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
            )
        ]

        reconciled, unmatched_costs, unmatched_resources = reconcile(resources, costs)

        # resource_id はあるがリソースが見つからない → reconciled に resource=None で追加
        assert len(reconciled) == 1
        assert reconciled[0].resource is None
        assert reconciled[0].total_cost == Decimal("50.00")
