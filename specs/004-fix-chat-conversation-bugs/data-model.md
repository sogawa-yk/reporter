# Data Model: チャット会話バグ修正

**Date**: 2026-03-20 | **Feature**: 004-fix-chat-conversation-bugs

## データモデル変更

**変更なし** — 本修正はデータモデルへの変更を伴わない。

### 確認済みエンティティ

| エンティティ | 変更 | 備考 |
|-------------|------|------|
| Conversation | なし | スキーマ変更不要 |
| ChatMessage | なし | スキーマ変更不要 |
| ReportSnapshot | なし | スキーマ変更不要 |

### 影響を受けるデータフロー

| フロー | 変更内容 |
|--------|---------|
| 会話履歴 → OCI GenAI API | `CohereMessage` → `CohereUserMessage` / `CohereChatBotMessage` へのマッピング方法が変更。データ自体は同一 |
| LLM応答 → フロントエンド表示 | Markdown → HTML 変換後に DOMPurify サニタイズが追加。表示データの構造は変更なし |
