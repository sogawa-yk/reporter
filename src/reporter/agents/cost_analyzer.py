"""A2A クライアント: cost-analyzer エージェント接続."""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Any

from reporter.agents.base import A2AClientError, BaseA2AClient
from reporter.models.cost import CostEntry

logger = logging.getLogger(__name__)

# 後方互換性のためエイリアスを公開
CostAnalyzerError = A2AClientError


class CostAnalyzerClient(BaseA2AClient):
    """cost-analyzer エージェントへの A2A クライアント."""

    async def fetch_costs(self, period_start: datetime, period_end: datetime) -> list[CostEntry]:
        """コスト情報を取得する."""
        start_str = period_start.strftime("%Y-%m-%d")
        end_str = period_end.strftime("%Y-%m-%d")
        text = f"{start_str}から{end_str}のサービス別コストを教えて"
        response_data = await self._send_message_with_retry(text)
        return self._parse_costs(response_data, period_start, period_end)

    def _parse_costs(
        self,
        data: dict[str, Any],
        period_start: datetime,
        period_end: datetime,
    ) -> list[CostEntry]:
        """DataPart のデータを CostEntry リストにパースする.

        以下の2つの形式をサポート:
        1. 直接形式: data.costs[] に CostEntry 互換のオブジェクト
        2. breakdown 形式: data.data.items[] に service, amount, percentage
        """
        if "costs" in data:
            return self._parse_costs_direct(data["costs"])

        if "data" in data and "items" in data["data"]:
            return self._parse_costs_breakdown(data, period_start, period_end)

        if "items" in data:
            return self._parse_costs_breakdown({"data": data}, period_start, period_end)

        logger.warning("不明なコストデータ形式: %s", list(data.keys()))
        return []

    def _parse_costs_direct(self, costs_data: list[dict[str, Any]]) -> list[CostEntry]:
        """直接形式のコストデータをパースする."""
        costs: list[CostEntry] = []
        for item in costs_data:
            try:
                if "computed_amount" in item:
                    item["computed_amount"] = Decimal(str(item["computed_amount"]))
                if "quantity" in item and item["quantity"] is not None:
                    item["quantity"] = Decimal(str(item["quantity"]))
                costs.append(CostEntry(**item))
            except Exception as e:
                logger.warning("コスト情報のパースに失敗（スキップ）: %s - %s", item, e)
        return costs

    def _parse_costs_breakdown(
        self,
        data: dict[str, Any],
        period_start: datetime,
        period_end: datetime,
    ) -> list[CostEntry]:
        """breakdown 形式のコストデータを CostEntry リストに変換する."""
        inner = data.get("data", {})
        items = inner.get("items", [])
        currency = inner.get("currency", "JPY")

        costs: list[CostEntry] = []
        for item in items:
            try:
                amount = Decimal(str(item["amount"]))
                if amount <= 0:
                    continue
                costs.append(
                    CostEntry(
                        resource_id=None,
                        service=item["service"],
                        resource_name=None,
                        computed_amount=amount,
                        currency=currency,
                        time_usage_started=period_start,
                        time_usage_ended=period_end,
                    )
                )
            except Exception as e:
                logger.warning("コスト情報のパースに失敗（スキップ）: %s - %s", item, e)
        return costs
