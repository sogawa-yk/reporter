"""レポート生成の単体テスト."""

from datetime import UTC, datetime
from decimal import Decimal

from reporter.models.cost import CostEntry
from reporter.models.report import (
    HealthCheckReport,
    ReconciliationResult,
)
from reporter.models.resource import OciResource
from reporter.report.generator import render_report


class TestRenderReport:
    """Markdown レポート生成のテスト."""

    def _make_report(self) -> HealthCheckReport:
        resource = OciResource(
            ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            display_name="web-server-01",
            resource_type="Instance",
            service="COMPUTE",
            lifecycle_state="RUNNING",
            compartment_id="ocid1.compartment.oc1..aaaaaa",
        )
        cost = CostEntry(
            resource_id="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            service="COMPUTE",
            resource_name="web-server-01",
            computed_amount=Decimal("150.00"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        )
        reconciled = ReconciliationResult(
            resource=resource,
            costs=[cost],
        )

        return HealthCheckReport(
            generated_at=datetime(2026, 3, 18, 12, 0, 0, tzinfo=UTC),
            tenant_id="ocid1.tenancy.oc1..aaaaaa",
            period_start=datetime(2026, 2, 16, tzinfo=UTC),
            period_end=datetime(2026, 3, 18, tzinfo=UTC),
            reconciled_items=[reconciled],
            total_cost=Decimal("150.00"),
            currency="USD",
        )

    def test_レポートにリソース名が含まれる(self) -> None:
        report = self._make_report()
        output = render_report(report)
        assert "web-server-01" in output

    def test_レポートにライフサイクル状態が含まれる(self) -> None:
        report = self._make_report()
        output = render_report(report)
        assert "RUNNING" in output

    def test_レポートにコスト金額が含まれる(self) -> None:
        report = self._make_report()
        output = render_report(report)
        assert "150.00" in output

    def test_レポートに対象期間が含まれる(self) -> None:
        report = self._make_report()
        output = render_report(report)
        assert "2026-02-16" in output
        assert "2026-03-18" in output

    def test_レポートがMarkdown形式である(self) -> None:
        report = self._make_report()
        output = render_report(report)
        assert output.startswith("#")

    def test_空レポートが正常に生成される(self) -> None:
        report = HealthCheckReport(
            generated_at=datetime(2026, 3, 18, 12, 0, 0, tzinfo=UTC),
            tenant_id="ocid1.tenancy.oc1..aaaaaa",
            period_start=datetime(2026, 2, 16, tzinfo=UTC),
            period_end=datetime(2026, 3, 18, tzinfo=UTC),
            reconciled_items=[],
            total_cost=Decimal("0"),
            currency="USD",
        )
        output = render_report(report)
        assert "ヘルスチェックレポート" in output


class TestPartialReportWarnings:
    """部分レポートの警告バナーテスト."""

    def _make_report(self, warnings: list[str] | None = None) -> HealthCheckReport:
        return HealthCheckReport(
            generated_at=datetime(2026, 3, 18, 12, 0, 0, tzinfo=UTC),
            tenant_id="ocid1.tenancy.oc1..aaaaaa",
            period_start=datetime(2026, 2, 16, tzinfo=UTC),
            period_end=datetime(2026, 3, 18, tzinfo=UTC),
            reconciled_items=[],
            total_cost=Decimal("0"),
            currency="USD",
            warnings=warnings or [],
        )

    def test_警告なしのレポートに警告バナーが含まれない(self) -> None:
        report = self._make_report()
        output = render_report(report)
        assert "警告" not in output

    def test_リソース取得失敗の警告バナーが表示される(self) -> None:
        report = self._make_report(warnings=["リソース情報を取得できませんでした"])
        output = render_report(report)
        assert "警告" in output
        assert "リソース情報を取得できませんでした" in output

    def test_コスト取得失敗の警告バナーが表示される(self) -> None:
        report = self._make_report(warnings=["コスト情報を取得できませんでした"])
        output = render_report(report)
        assert "警告" in output
        assert "コスト情報を取得できませんでした" in output

    def test_複数の警告が全て表示される(self) -> None:
        report = self._make_report(
            warnings=[
                "リソース情報を取得できませんでした",
                "コスト情報を取得できませんでした",
            ],
        )
        output = render_report(report)
        assert "警告" in output
        assert "リソース情報を取得できませんでした" in output
        assert "コスト情報を取得できませんでした" in output
