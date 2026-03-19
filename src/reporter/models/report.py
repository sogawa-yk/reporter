"""レポート関連モデル: ReconciliationResult, AnomalyType, ServiceCostSummary, HealthCheckReport."""

from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel

from reporter.models.cost import CostEntry
from reporter.models.resource import OciResource


class AgentRole(StrEnum):
    """エージェントの役割."""

    RESOURCE_SCANNER = "RESOURCE_SCANNER"
    COST_ANALYZER = "COST_ANALYZER"


class AnomalyType(StrEnum):
    """異常種別."""

    STOPPED_BUT_CHARGED = "STOPPED_BUT_CHARGED"


class ReconciliationResult(BaseModel):
    """リソースとコストを OCID で突合した結果."""

    resource: OciResource | None = None
    costs: list[CostEntry]
    total_cost: Decimal = Decimal("0")
    currency: str = "USD"
    anomaly: AnomalyType | None = None

    def model_post_init(self, __context: object) -> None:
        if self.costs and self.total_cost == Decimal("0"):
            self.total_cost = sum((c.computed_amount for c in self.costs), Decimal("0"))
        if self.costs:
            self.currency = self.costs[0].currency


class ServiceCostSummary(BaseModel):
    """サービス別コストサマリー."""

    service: str
    total_cost: Decimal
    currency: str
    resources: list[ReconciliationResult]


class HealthCheckReport(BaseModel):
    """統合ヘルスチェックレポート."""

    generated_at: datetime
    tenant_id: str
    period_start: datetime
    period_end: datetime
    reconciled_items: list[ReconciliationResult]
    anomalies: list[ReconciliationResult] = []
    service_summaries: list[ServiceCostSummary] = []
    unmatched_costs: list[CostEntry] = []
    unmatched_resources: list[OciResource] = []
    total_cost: Decimal = Decimal("0")
    currency: str = "USD"
    warnings: list[str] = []
