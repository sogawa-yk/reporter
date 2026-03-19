"""OCI GenAI Service クライアント."""

import json
import logging
import os
from collections.abc import AsyncGenerator
from functools import partial
from typing import Any

import oci

logger = logging.getLogger(__name__)

DEFAULT_MODEL_ID = "cohere.command-r-plus"
GENAI_ENDPOINT = "https://inference.generativeai.us-chicago-1.oci.oraclecloud.com"

SYSTEM_PROMPT = """あなたは OCI ヘルスチェックレポートのアシスタントです。
ユーザーの要求に応じて以下のアクションを実行します:

1. レポート生成: ユーザーが「レポートを生成して」「ヘルスチェック」等の要求をしたら、以下の JSON を **だけ** 返してください:
   {"action": "generate_report", "period_days": 30}
   period_days はユーザーが期間を指定した場合はその値にしてください。

2. フォローアップ質問: レポートデータが提供されている場合、そのデータを参照してユーザーの質問に回答してください。

3. 一般的な質問: OCI リソースやコストに関する一般的な質問に回答してください。

回答はすべて日本語で行ってください。"""


class LLMClient:
    """OCI GenAI Service クライアント."""

    def __init__(
        self,
        compartment_id: str | None = None,
        model_id: str = DEFAULT_MODEL_ID,
    ) -> None:
        self.compartment_id = compartment_id or os.environ.get(
            "OCI_GENAI_COMPARTMENT_ID", ""
        )
        self.model_id = model_id
        self._client = self._create_client()

    def _create_client(self) -> oci.generative_ai_inference.GenerativeAiInferenceClient:
        """OCI GenAI クライアントを作成する."""
        try:
            signer = oci.auth.signers.InstancePrincipalsSecurityTokenSigner()
            logger.info("OCI Instance Principal 認証を使用")
            return oci.generative_ai_inference.GenerativeAiInferenceClient(
                config={}, signer=signer, service_endpoint=GENAI_ENDPOINT
            )
        except Exception:
            logger.info("OCI API Key 認証にフォールバック")
            config = oci.config.from_file()
            return oci.generative_ai_inference.GenerativeAiInferenceClient(
                config=config, service_endpoint=GENAI_ENDPOINT
            )

    async def interpret_message(
        self,
        user_message: str,
        conversation_history: list[dict[str, str]],
        report_context: str | None = None,
    ) -> dict[str, Any]:
        """ユーザーメッセージを解釈し、アクションを判定する.

        Returns:
            {"action": "generate_report", "params": {...}} または
            {"action": "text_response", "content": "..."}
        """
        messages = self._build_chat_messages(conversation_history, user_message, report_context)

        import asyncio

        response = await asyncio.get_event_loop().run_in_executor(
            None, partial(self._chat_sync, messages)
        )

        text = response.data.chat_response.text.strip()

        # JSON アクションのパースを試行
        try:
            parsed = json.loads(text)
            if parsed.get("action") == "generate_report":
                return {
                    "action": "generate_report",
                    "params": {"period_days": parsed.get("period_days", 30)},
                }
        except (json.JSONDecodeError, AttributeError):
            pass

        return {"action": "text_response", "content": text}

    async def stream_response(
        self,
        user_message: str,
        conversation_history: list[dict[str, str]],
        report_context: str | None = None,
    ) -> AsyncGenerator[str, None]:
        """テキスト応答を生成する（OCI GenAI は同期なのでチャンク分割で擬似ストリーミング）."""
        messages = self._build_chat_messages(conversation_history, user_message, report_context)

        import asyncio

        response = await asyncio.get_event_loop().run_in_executor(
            None, partial(self._chat_sync, messages)
        )

        text = response.data.chat_response.text

        # 擬似ストリーミング: 文単位で分割して yield
        chunk_size = 50
        for i in range(0, len(text), chunk_size):
            yield text[i : i + chunk_size]

    def _chat_sync(
        self, messages: list[oci.generative_ai_inference.models.CohereMessage],
    ) -> Any:
        """同期で GenAI Chat API を呼び出す."""
        chat_request = oci.generative_ai_inference.models.CohereChatRequest(
            message=messages[-1].message if messages else "",
            chat_history=[m for m in messages[:-1]] if len(messages) > 1 else None,
            preamble_override=SYSTEM_PROMPT,
            max_tokens=4096,
            temperature=0.3,
            is_stream=False,
        )

        chat_detail = oci.generative_ai_inference.models.ChatDetails(
            compartment_id=self.compartment_id,
            serving_mode=oci.generative_ai_inference.models.OnDemandServingMode(
                model_id=self.model_id,
            ),
            chat_request=chat_request,
        )

        return self._client.chat(chat_detail)

    def _build_chat_messages(
        self,
        history: list[dict[str, str]],
        user_message: str,
        report_context: str | None = None,
    ) -> list[oci.generative_ai_inference.models.CohereMessage]:
        """OCI GenAI Chat API 用のメッセージリストを構築する."""
        messages = []

        for msg in history[-10:]:
            role = "CHATBOT" if msg["role"] == "assistant" else "USER"
            messages.append(
                oci.generative_ai_inference.models.CohereMessage(
                    role=role,
                    message=msg["content"],
                )
            )

        content = user_message
        if report_context:
            content = f"[レポートデータ]\n{report_context}\n\n[ユーザーの質問]\n{user_message}"

        messages.append(
            oci.generative_ai_inference.models.CohereMessage(
                role="USER",
                message=content,
            )
        )

        return messages
