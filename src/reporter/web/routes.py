"""REST API ルート."""

from fastapi import APIRouter, HTTPException, Request

router = APIRouter()


@router.get("/conversations")
async def list_conversations(request: Request):
    """会話一覧を取得する."""
    db = request.app.state.db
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
    db = request.app.state.db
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
    db = request.app.state.db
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
    db = request.app.state.db
    deleted = await db.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="会話が見つかりません")
