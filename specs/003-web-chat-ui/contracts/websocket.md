# WebSocket コントラクト: チャットメッセージング

## 接続

```
ws://{host}/ws/{conversation_id}
```

## クライアント → サーバー

### ユーザーメッセージ送信

```json
{
  "type": "user_message",
  "content": "レポートを生成して"
}
```

## サーバー → クライアント

### アシスタントメッセージ（テキスト）

```json
{
  "type": "assistant_message",
  "message_type": "text",
  "content": "承知しました。レポートを生成します。",
  "message_id": "uuid"
}
```

### 進捗更新

```json
{
  "type": "progress",
  "content": "エージェントからデータを取得中...",
  "step": 1,
  "total_steps": 3
}
```

### レポート生成完了

```json
{
  "type": "assistant_message",
  "message_type": "report",
  "content": "# OCI ヘルスチェックレポート\n...",
  "message_id": "uuid",
  "report_id": "uuid"
}
```

### ストリーミングチャンク（LLM 応答のリアルタイム配信）

```json
{
  "type": "stream_chunk",
  "content": "部分テキスト",
  "done": false
}
```

```json
{
  "type": "stream_chunk",
  "content": "",
  "done": true,
  "message_id": "uuid"
}
```

### エラー

```json
{
  "type": "error",
  "content": "エージェントとの通信に失敗しました。エージェントの稼働状況を確認してください。",
  "message_id": "uuid"
}
```

## 接続ライフサイクル

1. クライアントが `ws://{host}/ws/{conversation_id}` に接続
2. サーバーは接続を受け入れ、該当会話のメッセージを配信可能にする
3. クライアントが `user_message` を送信
4. サーバーが処理を開始し、`progress` / `stream_chunk` / `assistant_message` を順次送信
5. 接続が切断された場合、クライアントは自動再接続を試行
6. 再接続時、REST API で最新メッセージを取得して状態を同期
