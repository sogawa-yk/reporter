"""A2A 共通クライアント基底クラス."""

import logging
from typing import Any
from uuid import uuid4

import httpx
from a2a.client import A2ACardResolver, A2AClient
from a2a.types import (
    DataPart,
    Message,
    MessageSendParams,
    Part,
    Role,
    SendMessageRequest,
    SendMessageSuccessResponse,
    Task,
    TaskState,
    TextPart,
)

logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 120
MAX_RETRIES = 1


class A2AClientError(Exception):
    """A2A エージェントとの通信エラー."""


class BaseA2AClient:
    """A2A エージェントへの共通クライアント基底クラス."""

    def __init__(self, base_url: str, api_key: str = "") -> None:
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key

    async def _send_message_with_retry(self, text: str) -> dict[str, Any]:
        """メッセージを送信し、リトライ付きでレスポンスを取得する."""
        last_error: Exception | None = None
        for attempt in range(MAX_RETRIES + 1):
            try:
                return await self._send_message(text)
            except (httpx.TimeoutException, httpx.ConnectError) as e:
                last_error = e
                if attempt < MAX_RETRIES:
                    logger.warning(
                        "通信エラー（リトライ %d/%d）: %s",
                        attempt + 1,
                        MAX_RETRIES,
                        e,
                    )
                    continue
        raise A2AClientError(
            f"エージェントとの通信に失敗しました（{MAX_RETRIES + 1}回試行）。"
            f"エージェント URL を確認してください: {self.base_url}\n"
            f"詳細: {last_error}"
        )

    async def _send_message(self, text: str) -> dict[str, Any]:
        """A2A メッセージを送信し、DataPart のデータを返す."""
        headers: dict[str, str] = {}
        if self.api_key:
            headers["x-api-key"] = self.api_key

        async with httpx.AsyncClient(
            timeout=httpx.Timeout(TIMEOUT_SECONDS), headers=headers
        ) as httpx_client:
            resolver = A2ACardResolver(httpx_client=httpx_client, base_url=self.base_url)
            try:
                agent_card = await resolver.get_agent_card()
            except Exception as e:
                raise A2AClientError(
                    f"Agent Card の取得に失敗しました。"
                    f"URL: {self.base_url}/.well-known/agent-card.json\n"
                    f"エージェントが起動しているか確認してください。\n"
                    f"詳細: {e}"
                ) from e

            a2a_url = self.base_url
            if agent_card.url:
                from urllib.parse import urlparse

                parsed = urlparse(agent_card.url)
                if parsed.path and parsed.path != "/":
                    a2a_url = f"{self.base_url}{parsed.path}"

            client = A2AClient(httpx_client=httpx_client, agent_card=agent_card, url=a2a_url)

            request = SendMessageRequest(
                id=str(uuid4()),
                params=MessageSendParams(
                    message=Message(
                        messageId=uuid4().hex,
                        role=Role.user,
                        parts=[TextPart(text=text)],
                    )
                ),
            )

            response = await client.send_message(request)

        return self._extract_data(response)

    def _extract_data(self, response: Any) -> dict[str, Any]:
        """レスポンスから DataPart のデータを抽出する."""
        inner = response.root
        if not isinstance(inner, SendMessageSuccessResponse):
            error_msg = getattr(inner, "error", inner)
            raise A2AClientError(f"エージェントからエラーレスポンスを受信しました: {error_msg}")

        result = inner.result

        if isinstance(result, Task):
            state = result.status.state

            if state == TaskState.failed:
                error_text = self._extract_text_from_message(result.status.message)
                raise A2AClientError(
                    f"エージェントがタスクの実行に失敗しました: {error_text}\n"
                    "エージェントのログを確認してください。"
                )

            if state == TaskState.input_required:
                raise A2AClientError(
                    "エージェントが追加入力を要求しています。"
                    "設定（テナンシ ID 等）を確認してください。"
                )

            if state in (TaskState.canceled, TaskState.rejected):
                raise A2AClientError(
                    f"エージェントがタスクを拒否しました（状態: {state.value}）。"
                    "エージェントのスキルと権限を確認してください。"
                )

            if state == TaskState.completed:
                if result.artifacts:
                    for artifact in result.artifacts:
                        data = self._find_data_part(artifact.parts)
                        if data is not None:
                            return data

                if result.status.message:
                    data = self._find_data_part(result.status.message.parts)
                    if data is not None:
                        return data

            raise A2AClientError(
                "エージェントから期待したデータ形式のレスポンスが得られませんでした。"
                f"タスク状態: {state.value}"
            )

        if isinstance(result, Message):
            data = self._find_data_part(result.parts)
            if data is not None:
                return data
            text = self._extract_text_from_parts(result.parts)
            raise A2AClientError(
                f"エージェントからテキストレスポンスのみ受信しました: {text}\n"
                "DataPart 形式のレスポンスが期待されます。"
            )

        raise A2AClientError("不明なレスポンス形式です。")

    def _find_data_part(self, parts: list[Any]) -> dict[str, Any] | None:
        """Parts リストから最初の DataPart のデータを返す."""
        for part in parts:
            inner_part = part.root if isinstance(part, Part) else part
            if isinstance(inner_part, DataPart):
                return dict(inner_part.data)
        return None

    def _extract_text_from_message(self, message: Message | None) -> str:
        """Message からテキストを抽出する."""
        if message is None:
            return "（詳細情報なし）"
        return self._extract_text_from_parts(message.parts)

    def _extract_text_from_parts(self, parts: list[Any]) -> str:
        """Parts リストからテキストを抽出する."""
        texts = []
        for part in parts:
            inner_part = part.root if isinstance(part, Part) else part
            if isinstance(inner_part, TextPart):
                texts.append(inner_part.text)
        return "\n".join(texts) if texts else "（テキスト情報なし）"
