"""REST API ルート."""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from reporter.web.chat_service import ChatService
from reporter.web.db import ChatDB
from reporter.web.llm_client import LLMClient

router = APIRouter()


class ChatRequest(BaseModel):
    """チャットリクエスト."""

    message: str
    conversation_id: str | None = None


@router.post("/chat")
async def chat(req: ChatRequest, request: Request):
    """チャットメッセージを送信し、応答を返す."""
    db: ChatDB = request.app.state.db
    llm = LLMClient()
    service = ChatService(db=db, llm=llm)

    # 会話が指定されていない場合は新規作成
    conv_id = req.conversation_id
    if not conv_id:
        conv = await db.create_conversation(title=req.message[:30])
        conv_id = conv.id

    # メッセージを処理し、全イベントを収集
    events: list[dict] = []
    async for event in service.handle_message(conv_id, req.message):
        events.append(event)

    # 最終的な応答を構築
    response_content = ""
    response_type = "text"
    error = None

    for event in events:
        if event["type"] == "error":
            error = event["content"]
        elif event["type"] == "assistant_message":
            response_content = event["content"]
            response_type = event.get("message_type", "text")
        elif event["type"] == "stream_chunk" and not event.get("done"):
            response_content += event["content"]

    if error:
        return {
            "conversation_id": conv_id,
            "type": "error",
            "content": error,
        }

    return {
        "conversation_id": conv_id,
        "type": response_type,
        "content": response_content,
    }


@router.get("/conversations")
async def list_conversations(request: Request):
    """会話一覧を取得する."""
    db: ChatDB = request.app.state.db
    conversations = await db.list_conversations()
    return {
        "conversations": [
            {
                "id": c.id,
                "title": c.title,
                "created_at": c.created_at.isoformat(),
                "updated_at": c.updated_at.isoformat(),
            }
            for c in conversations
        ]
    }


@router.post("/conversations", status_code=201)
async def create_conversation(request: Request):
    """新しい会話を作成する."""
    db: ChatDB = request.app.state.db
    conv = await db.create_conversation()
    return {
        "id": conv.id,
        "title": conv.title,
        "created_at": conv.created_at.isoformat(),
        "updated_at": conv.updated_at.isoformat(),
    }


@router.get("/conversations/{conversation_id}/messages")
async def get_messages(conversation_id: str, request: Request):
    """会話のメッセージ一覧を取得する."""
    db: ChatDB = request.app.state.db
    messages = await db.get_messages(conversation_id)
    if not messages:
        conversations = await db.list_conversations()
        if not any(c.id == conversation_id for c in conversations):
            raise HTTPException(status_code=404, detail="会話が見つかりません")
    return {
        "messages": [
            {
                "id": m.id,
                "role": m.role.value,
                "content": m.content,
                "message_type": m.message_type.value,
                "report_id": m.report_id,
                "created_at": m.created_at.isoformat(),
            }
            for m in messages
        ]
    }


@router.delete("/conversations/{conversation_id}", status_code=204)
async def delete_conversation(conversation_id: str, request: Request):
    """会話を削除する."""
    db: ChatDB = request.app.state.db
    deleted = await db.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="会話が見つかりません")


@router.get("/health")
async def health():
    """ヘルスチェック."""
    return {"status": "ok"}
