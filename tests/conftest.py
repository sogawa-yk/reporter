"""共通テストフィクスチャ."""

from datetime import UTC, datetime
from decimal import Decimal

import pytest

from reporter.models.cost import CostEntry
from reporter.models.resource import OciResource


@pytest.fixture
def sample_resources() -> list[OciResource]:
    """テスト用 OCI リソースリスト."""
    return [
        OciResource(
            ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            display_name="web-server-01",
            resource_type="Instance",
            service="COMPUTE",
            lifecycle_state="RUNNING",
            compartment_id="ocid1.compartment.oc1..aaaaaa",
        ),
        OciResource(
            ocid="ocid1.instance.oc1.ap-tokyo-1.aaaaaa02",
            display_name="batch-server-01",
            resource_type="Instance",
            service="COMPUTE",
            lifecycle_state="STOPPED",
            compartment_id="ocid1.compartment.oc1..aaaaaa",
        ),
        OciResource(
            ocid="ocid1.autonomousdatabase.oc1.ap-tokyo-1.aaaaaa03",
            display_name="app-db-01",
            resource_type="AutonomousDatabase",
            service="DATABASE",
            lifecycle_state="AVAILABLE",
            compartment_id="ocid1.compartment.oc1..aaaaaa",
        ),
    ]


@pytest.fixture
def sample_costs() -> list[CostEntry]:
    """テスト用コスト情報リスト."""
    return [
        CostEntry(
            resource_id="ocid1.instance.oc1.ap-tokyo-1.aaaaaa01",
            service="COMPUTE",
            resource_name="web-server-01",
            computed_amount=Decimal("150.00"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        ),
        CostEntry(
            resource_id="ocid1.instance.oc1.ap-tokyo-1.aaaaaa02",
            service="COMPUTE",
            resource_name="batch-server-01",
            computed_amount=Decimal("30.00"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        ),
        CostEntry(
            resource_id="ocid1.autonomousdatabase.oc1.ap-tokyo-1.aaaaaa03",
            service="DATABASE",
            resource_name="app-db-01",
            computed_amount=Decimal("500.00"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        ),
        CostEntry(
            resource_id=None,
            service="NETWORKING",
            resource_name=None,
            computed_amount=Decimal("10.00"),
            currency="USD",
            time_usage_started=datetime(2026, 2, 16, tzinfo=UTC),
            time_usage_ended=datetime(2026, 3, 18, tzinfo=UTC),
        ),
    ]
