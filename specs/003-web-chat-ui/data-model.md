# Data Model: Web チャットインターフェース

**Date**: 2026-03-19
**Feature Branch**: `003-web-chat-ui`

## エンティティ一覧

### 1. Conversation（会話）

全ユーザーが共有する一連のやり取り。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `id` | `str` | Yes | 会話の一意識別子（UUID） |
| `title` | `str` | Yes | 会話のタイトル（最初のメッセージから自動生成） |
| `created_at` | `datetime` | Yes | 作成日時 |
| `updated_at` | `datetime` | Yes | 最終更新日時 |

---

### 2. ChatMessage（チャットメッセージ）

会話内の個別のやり取り。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `id` | `str` | Yes | メッセージの一意識別子（UUID） |
| `conversation_id` | `str` | Yes | 所属する会話の ID（外部キー） |
| `role` | `MessageRole` | Yes | 送信者（`user` / `assistant`） |
| `content` | `str` | Yes | メッセージ内容（テキストまたは Markdown） |
| `message_type` | `MessageType` | Yes | メッセージ種別 |
| `created_at` | `datetime` | Yes | 送信日時 |
| `report_id` | `str \| None` | No | 関連するレポートスナップショットの ID |

---

### 3. MessageRole（メッセージ送信者）

列挙型。

| 値 | 説明 |
|----|------|
| `user` | ユーザーからのメッセージ |
| `assistant` | システム（LLM）からの応答 |

---

### 4. MessageType（メッセージ種別）

列挙型。

| 値 | 説明 |
|----|------|
| `text` | 通常のテキストメッセージ |
| `report` | 生成されたヘルスチェックレポート |
| `error` | エラーメッセージ |
| `progress` | 進捗状況の更新 |

---

### 5. ReportSnapshot（レポートスナップショット）

生成されたレポートの保存データ。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `id` | `str` | Yes | レポートの一意識別子（UUID） |
| `conversation_id` | `str` | Yes | 関連する会話の ID |
| `content` | `str` | Yes | レポート内容（Markdown 形式） |
| `report_data` | `str` | Yes | 構造化レポートデータ（JSON 形式、LLM コンテキスト用） |
| `created_at` | `datetime` | Yes | 生成日時 |

---

## エンティティ関係図

```
Conversation 1 ─── N ChatMessage
     │                    │
     │                    └─ report_id → ReportSnapshot (optional)
     │
     └──── N ReportSnapshot
```

## 状態遷移

### メッセージ送信フロー

```
ユーザー入力
  → ChatMessage(role=user, type=text) 保存
  → LLM 解釈
  ├─ レポート生成が必要
  │   → ChatMessage(role=assistant, type=progress) 送信（WebSocket）
  │   → エージェントからデータ取得
  │   → ReportSnapshot 保存
  │   → ChatMessage(role=assistant, type=report, report_id=...) 保存
  ├─ フォローアップ質問
  │   → ReportSnapshot のデータを LLM コンテキストに追加
  │   → ChatMessage(role=assistant, type=text) 保存
  └─ エラー
      → ChatMessage(role=assistant, type=error) 保存
```

## SQLite スキーマ

```sql
CREATE TABLE conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE messages (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id),
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    message_type TEXT NOT NULL DEFAULT 'text',
    report_id TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE report_snapshots (
    id TEXT PRIMARY KEY,
    conversation_id TEXT NOT NULL REFERENCES conversations(id),
    content TEXT NOT NULL,
    report_data TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE INDEX idx_messages_conversation ON messages(conversation_id, created_at);
CREATE INDEX idx_snapshots_conversation ON report_snapshots(conversation_id);
```
