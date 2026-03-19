"""A2A クライアント: resource-scanner エージェント接続."""

import logging
from typing import Any

from reporter.agents.base import A2AClientError, BaseA2AClient
from reporter.models.resource import OciResource

logger = logging.getLogger(__name__)

ResourceScannerError = A2AClientError


class ResourceScannerClient(BaseA2AClient):
    """resource-scanner エージェントへの A2A クライアント."""

    async def fetch_resources(self) -> list[OciResource]:
        """リソース一覧を取得する."""
        response_data = await self._send_message_with_retry(
            "テナンシ内の全リソース一覧を取得してください"
        )
        return self._parse_resources(response_data)

    def _parse_resources(self, data: dict[str, Any]) -> list[OciResource]:
        """DataPart のデータを OciResource リストにパースする."""
        resources_data = data.get("resources", [])
        resources: list[OciResource] = []
        for item in resources_data:
            try:
                resources.append(OciResource(**item))
            except Exception as e:
                logger.warning("リソースのパースに失敗（スキップ）: %s - %s", item, e)
        return resources
