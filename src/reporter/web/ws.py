"""WebSocket ハンドラ."""

import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from reporter.web.chat_service import ChatService
from reporter.web.db import ChatDB
from reporter.web.llm_client import LLMClient

logger = logging.getLogger(__name__)

ws_router = APIRouter()


@ws_router.websocket("/ws/{conversation_id}")
async def websocket_endpoint(websocket: WebSocket, conversation_id: str):
    """チャットの WebSocket エンドポイント."""
    await websocket.accept()

    db: ChatDB = websocket.app.state.db
    llm = LLMClient()
    service = ChatService(db=db, llm=llm)

    try:
        while True:
            data = await websocket.receive_text()
            try:
                message = json.loads(data)
            except json.JSONDecodeError:
                await websocket.send_json(
                    {"type": "error", "content": "不正なメッセージ形式です。"}
                )
                continue

            if message.get("type") != "user_message":
                await websocket.send_json(
                    {"type": "error", "content": f"未知のメッセージタイプ: {message.get('type')}"}
                )
                continue

            user_content = message.get("content", "").strip()
            if not user_content:
                await websocket.send_json(
                    {"type": "error", "content": "メッセージが空です。"}
                )
                continue

            try:
                async for event in service.handle_message(conversation_id, user_content):
                    await websocket.send_json(event)
            except TimeoutError:
                logger.warning("LLM タイムアウト: conversation=%s", conversation_id)
                await websocket.send_json(
                    {
                        "type": "error",
                        "content": "応答がタイムアウトしました。もう一度お試しください。",
                    }
                )
            except Exception as e:
                logger.exception("メッセージ処理エラー: conversation=%s", conversation_id)
                await websocket.send_json(
                    {
                        "type": "error",
                        "content": f"処理中にエラーが発生しました: {e}\nもう一度お試しください。",
                    }
                )

    except WebSocketDisconnect:
        logger.info("WebSocket 切断: conversation=%s", conversation_id)
    except Exception:
        logger.exception("WebSocket エラー: conversation=%s", conversation_id)
        try:
            await websocket.send_json(
                {"type": "error", "content": "サーバー内部エラーが発生しました。"}
            )
        except Exception:
            pass
