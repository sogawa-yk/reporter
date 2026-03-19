"""CostEntry モデル."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, field_validator, model_validator


class CostEntry(BaseModel):
    """サービスまたはリソース単位の課金データ."""

    resource_id: str | None = None
    service: str
    resource_name: str | None = None
    computed_amount: Decimal
    currency: str
    time_usage_started: datetime
    time_usage_ended: datetime
    unit: str | None = None
    quantity: Decimal | None = None
    compartment_id: str | None = None
    sku_name: str | None = None

    @field_validator("computed_amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("computed_amount は 0 以上である必要があります")
        return v

    @model_validator(mode="after")
    def validate_period(self) -> "CostEntry":
        if self.time_usage_started >= self.time_usage_ended:
            raise ValueError("time_usage_started は time_usage_ended より前である必要があります")
        return self
