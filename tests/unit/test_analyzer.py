"""異常検知・サービス集計の単体テスト."""

from datetime import UTC, datetime
from decimal import Decimal

from reporter.analyzer import aggregate_by_service, detect_anomalies
from reporter.models.cost import CostEntry
from reporter.models.report import AnomalyType, ReconciliationResult
from reporter.models.resource import OciResource


def _make_result(
    display_name: str,
    service: str,
    state: str,
    cost: Decimal,
) -> ReconciliationResult:
    """テスト用 ReconciliationResult を作成する."""
    resource = OciResource(
        ocid=f"ocid1.instance.oc1.ap-tokyo-1.{display_name}",
        display_name=display_name,
        resource_type="Instance",
        service=service,
        lifecycle_state=state,
        compartment_id="ocid1.compartment.oc1..aaaaaa",
    )
    cost_entry = CostEntry(
        resource_id=resource.ocid,
        service=service,
        resource_name=display_name,
        computed_amount=cost,
        currency="USD",
        time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
        time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
    )
    return ReconciliationResult(
        resource=resource,
        costs=[cost_entry],
    )


class TestDetectAnomalies:
    """異常検知ロジックのテスト."""

    def test_STOPPED状態で課金ありのリソースをSTOPPED_BUT_CHARGEDとして検出する(
        self,
    ) -> None:
        items = [_make_result("stopped-server", "COMPUTE", "STOPPED", Decimal("30.00"))]
        anomalies = detect_anomalies(items)

        assert len(anomalies) == 1
        assert anomalies[0].anomaly == AnomalyType.STOPPED_BUT_CHARGED

    def test_RUNNING状態で課金ありは異常として検出しない(self) -> None:
        items = [_make_result("running-server", "COMPUTE", "RUNNING", Decimal("150.00"))]
        anomalies = detect_anomalies(items)

        assert len(anomalies) == 0

    def test_STOPPED状態で課金なしは異常として検出しない(self) -> None:
        items = [_make_result("stopped-free", "COMPUTE", "STOPPED", Decimal("0"))]
        anomalies = detect_anomalies(items)

        assert len(anomalies) == 0

    def test_全リソース正常時に空リストを返す(self) -> None:
        items = [
            _make_result("running-1", "COMPUTE", "RUNNING", Decimal("100.00")),
            _make_result("running-2", "DATABASE", "AVAILABLE", Decimal("500.00")),
        ]
        anomalies = detect_anomalies(items)

        assert len(anomalies) == 0

    def test_複数の異常リソースを全て検出する(self) -> None:
        items = [
            _make_result("stopped-1", "COMPUTE", "STOPPED", Decimal("30.00")),
            _make_result("running-1", "COMPUTE", "RUNNING", Decimal("100.00")),
            _make_result("stopped-2", "DATABASE", "STOPPED", Decimal("50.00")),
        ]
        anomalies = detect_anomalies(items)

        assert len(anomalies) == 2


class TestAggregateByService:
    """サービス別コスト集計のテスト."""

    def test_複数サービスをコスト降順でソートする(self) -> None:
        items = [
            _make_result("web-1", "COMPUTE", "RUNNING", Decimal("100.00")),
            _make_result("db-1", "DATABASE", "AVAILABLE", Decimal("500.00")),
            _make_result("net-1", "NETWORKING", "AVAILABLE", Decimal("10.00")),
        ]
        summaries = aggregate_by_service(items)

        assert len(summaries) == 3
        assert summaries[0].service == "DATABASE"
        assert summaries[0].total_cost == Decimal("500.00")
        assert summaries[1].service == "COMPUTE"
        assert summaries[2].service == "NETWORKING"

    def test_サービスごとにリソース一覧が含まれる(self) -> None:
        items = [
            _make_result("web-1", "COMPUTE", "RUNNING", Decimal("100.00")),
            _make_result("web-2", "COMPUTE", "RUNNING", Decimal("200.00")),
            _make_result("db-1", "DATABASE", "AVAILABLE", Decimal("500.00")),
        ]
        summaries = aggregate_by_service(items)

        compute_summary = next(s for s in summaries if s.service == "COMPUTE")
        assert len(compute_summary.resources) == 2
        assert compute_summary.total_cost == Decimal("300.00")

    def test_単一サービスのみの場合(self) -> None:
        items = [
            _make_result("web-1", "COMPUTE", "RUNNING", Decimal("100.00")),
        ]
        summaries = aggregate_by_service(items)

        assert len(summaries) == 1
        assert summaries[0].service == "COMPUTE"

    def test_空リストで空のサマリーを返す(self) -> None:
        summaries = aggregate_by_service([])
        assert len(summaries) == 0
