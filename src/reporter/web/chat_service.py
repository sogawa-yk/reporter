"""チャットビジネスロジック."""

import json
import logging
from collections.abc import AsyncGenerator

from reporter.models.conversation import MessageRole, MessageType
from reporter.web.db import ChatDB
from reporter.web.llm_client import LLMClient

logger = logging.getLogger(__name__)


class ChatService:
    """チャットメッセージの処理を担当する."""

    def __init__(self, db: ChatDB, llm: LLMClient) -> None:
        self.db = db
        self.llm = llm

    async def handle_message(
        self,
        conversation_id: str,
        user_message: str,
    ) -> AsyncGenerator[dict, None]:
        """ユーザーメッセージを処理し、応答をストリームで返す.

        Yields:
            {"type": "progress", "content": "..."} |
            {"type": "stream_chunk", "content": "...", "done": bool} |
            {"type": "assistant_message", "message_type": "report"|"text", ...} |
            {"type": "error", "content": "..."}
        """
        # ユーザーメッセージを保存
        await self.db.add_message(
            conversation_id=conversation_id,
            role=MessageRole.USER,
            content=user_message,
        )

        # 会話履歴を取得
        messages = await self.db.get_messages(conversation_id)
        history = [
            {"role": msg.role.value, "content": msg.content}
            for msg in messages
            if msg.message_type in (MessageType.TEXT, MessageType.REPORT)
        ]

        # レポートコンテキスト取得（フォローアップ用）
        latest_report = await self.db.get_latest_report(conversation_id)
        report_context = latest_report.report_data if latest_report else None

        try:
            # LLM でメッセージを解釈
            interpretation = await self.llm.interpret_message(
                user_message, history[:-1], report_context
            )

            if interpretation["action"] == "generate_report":
                async for event in self._generate_report(
                    conversation_id, interpretation.get("params", {})
                ):
                    yield event
            else:
                # テキスト応答をストリーミング
                async for event in self._stream_text_response(
                    conversation_id, user_message, history[:-1], report_context
                ):
                    yield event

        except Exception as e:
            logger.exception("メッセージ処理中にエラーが発生しました")
            error_content = f"エラーが発生しました: {e}\nもう一度お試しください。"
            msg = await self.db.add_message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=error_content,
                message_type=MessageType.ERROR,
            )
            yield {
                "type": "error",
                "content": error_content,
                "message_id": msg.id,
            }

    async def _generate_report(
        self,
        conversation_id: str,
        params: dict,
    ) -> AsyncGenerator[dict, None]:
        """レポートを生成する."""
        from reporter.web.report_runner import run_report

        yield {"type": "progress", "content": "レポート生成を開始します...", "step": 1, "total_steps": 3}

        yield {"type": "progress", "content": "エージェントからデータを取得中...", "step": 2, "total_steps": 3}

        try:
            period_days = params.get("period_days", 30)
            report_text, report_data = await run_report(period_days=period_days)
        except Exception as e:
            error_content = f"レポート生成に失敗しました: {e}\nエージェントの稼働状況を確認してください。"
            msg = await self.db.add_message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=error_content,
                message_type=MessageType.ERROR,
            )
            yield {"type": "error", "content": error_content, "message_id": msg.id}
            return

        yield {"type": "progress", "content": "レポートを生成中...", "step": 3, "total_steps": 3}

        # レポートスナップショットを保存
        snapshot = await self.db.save_report_snapshot(
            conversation_id=conversation_id,
            content=report_text,
            report_data=report_data,
        )

        # レポートメッセージを保存
        msg = await self.db.add_message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=report_text,
            message_type=MessageType.REPORT,
            report_id=snapshot.id,
        )

        yield {
            "type": "assistant_message",
            "message_type": "report",
            "content": report_text,
            "message_id": msg.id,
            "report_id": snapshot.id,
        }

    async def _stream_text_response(
        self,
        conversation_id: str,
        user_message: str,
        history: list[dict[str, str]],
        report_context: str | None,
    ) -> AsyncGenerator[dict, None]:
        """LLM のテキスト応答をストリーミングする."""
        full_content = ""

        async for chunk in self.llm.stream_response(
            user_message, history, report_context
        ):
            full_content += chunk
            yield {"type": "stream_chunk", "content": chunk, "done": False}

        # 完成メッセージを保存
        msg = await self.db.add_message(
            conversation_id=conversation_id,
            role=MessageRole.ASSISTANT,
            content=full_content,
            message_type=MessageType.TEXT,
        )

        yield {"type": "stream_chunk", "content": "", "done": True, "message_id": msg.id}
