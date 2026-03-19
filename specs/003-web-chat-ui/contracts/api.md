# REST API コントラクト: Web チャット

## エンドポイント一覧

### `GET /api/conversations`

会話一覧を取得する。

**レスポンス** (200):

```json
{
  "conversations": [
    {
      "id": "uuid",
      "title": "ヘルスチェックレポート",
      "created_at": "2026-03-19T10:00:00Z",
      "updated_at": "2026-03-19T10:05:00Z",
      "message_count": 5
    }
  ]
}
```

---

### `POST /api/conversations`

新しい会話を作成する。

**レスポンス** (201):

```json
{
  "id": "uuid",
  "title": "新しい会話",
  "created_at": "2026-03-19T10:00:00Z",
  "updated_at": "2026-03-19T10:00:00Z"
}
```

---

### `GET /api/conversations/{conversation_id}/messages`

指定した会話のメッセージ一覧を取得する。

**レスポンス** (200):

```json
{
  "messages": [
    {
      "id": "uuid",
      "role": "user",
      "content": "レポートを生成して",
      "message_type": "text",
      "report_id": null,
      "created_at": "2026-03-19T10:00:00Z"
    },
    {
      "id": "uuid",
      "role": "assistant",
      "content": "# OCI ヘルスチェックレポート\n...",
      "message_type": "report",
      "report_id": "uuid",
      "created_at": "2026-03-19T10:00:30Z"
    }
  ]
}
```

---

### `DELETE /api/conversations/{conversation_id}`

指定した会話を削除する。

**レスポンス** (204): No Content

---

### `GET /`

チャット UI（index.html）を返す。

---

## エラーレスポンス

```json
{
  "detail": "エラーメッセージ"
}
```

| ステータス | 意味 |
|-----------|------|
| 404 | 会話が見つからない |
| 500 | サーバー内部エラー |
