# Implementation Plan: チャット会話バグ修正

**Branch**: `004-fix-chat-conversation-bugs` | **Date**: 2026-03-20 | **Spec**: [spec.md](./spec.md)
**Input**: テストレポート（docs/chat-test-report.md）の BUG-001/BUG-002 修正、修正後テスト再実行による検証ループ

## Summary

テストレポートで発見された2件のバグを修正する。BUG-001（Critical）は `llm_client.py` の `_build_cohere_params` メソッドで OCI GenAI SDK の基底クラス `CohereMessage` を使用している箇所を、役割別の専用クラス `CohereUserMessage` / `CohereChatBotMessage` に変更する。BUG-002（Low）は `chat.js` の `renderMarkdown` 関数に DOMPurify によるHTMLサニタイズを追加する。修正後はテストレポートと同等のテストを再実行し、全シナリオ合格を確認する。

## Technical Context

**Language/Version**: Python 3.11+（バックエンド）、JavaScript（フロントエンド）
**Primary Dependencies**: FastAPI, uvicorn, aiosqlite, oci SDK, Alpine.js, marked.js
**Storage**: SQLite（aiosqlite 経由、会話履歴・レポートスナップショット）
**Testing**: pytest（ユニット/統合）、Playwright（E2Eブラウザテスト）
**Target Platform**: Linux サーバー（ローカル開発: localhost:8000）
**Project Type**: Web application（バックエンド API + フロントエンド SPA）
**Performance Goals**: チャット応答が LLM レスポンス時間以外の追加遅延なく返される
**Constraints**: OCI GenAI API の Cohere Chat 形式に準拠、既存フロントエンド構成（Alpine.js + marked.js）維持
**Scale/Scope**: 修正対象ファイル2件（`llm_client.py`, `chat.js` + `index.html`）、新規依存1件（DOMPurify）

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 判定 | 根拠 |
|------|------|------|
| I. コード品質 — 単一責任 | PASS | 修正は既存メソッド内の1行変更（BUG-001）とサニタイズ追加（BUG-002）のみ |
| I. コード品質 — マジックナンバー禁止 | PASS | 新規定数なし |
| II. テスト基準 — ユニットテスト必須 | PASS | `test_llm_client.py` に会話履歴構築のテスト追加 |
| II. テスト基準 — カバレッジ80%以上 | PASS | 修正箇所は既存テストファイルに追加 |
| III. UX一貫性 — 日本語提供 | PASS | UI変更なし、エラーメッセージ変更なし |
| III. UX一貫性 — 既存パターン維持 | PASS | 既存UIの動作を修正するのみ |
| IV. パフォーマンス — N+1禁止 | PASS | DB操作変更なし |

**ゲート結果**: 全項目 PASS。違反なし。

## Project Structure

### Documentation (this feature)

```text
specs/004-fix-chat-conversation-bugs/
├── spec.md              # 仕様
├── plan.md              # 本ファイル
├── research.md          # Phase 0: 調査結果
├── data-model.md        # Phase 1: データモデル（変更なし確認）
├── quickstart.md        # Phase 1: 修正手順クイックスタート
└── tasks.md             # Phase 2: タスク一覧（/speckit.tasks で生成）
```

### Source Code (repository root)

```text
src/reporter/web/
├── llm_client.py            # BUG-001 修正対象
└── static/
    ├── chat.js              # BUG-002 修正対象
    ├── index.html           # DOMPurify スクリプト読み込み追加
    └── vendor/
        ├── alpine.min.js
        ├── marked.min.js
        └── purify.min.js    # 新規追加（DOMPurify）

tests/
├── unit/
│   └── test_llm_client.py   # BUG-001 テスト追加
└── integration/
    └── test_web_api.py      # 連続会話テスト追加
```

**Structure Decision**: 既存構造を維持。新規ファイルは `vendor/purify.min.js` のみ。

## Implementation Strategy

### 修正・テストループ

ユーザー指示に基づき、以下のサイクルで実装を進める:

1. **BUG-001 修正** → ユニットテスト実行 → 統合テスト実行
2. **BUG-002 修正** → ブラウザテスト実行
3. **テストレポート再現テスト** → 全シナリオ（13ラリー）再実行
4. 失敗があれば修正に戻る（改善完了まで繰り返し）

### Phase 3: BUG-001 修正（Critical）

**修正箇所**: `src/reporter/web/llm_client.py` — `_build_cohere_params` メソッド

**変更内容**:
```python
# Before (line 154)
entry = genai_models.CohereMessage()
entry.role = "CHATBOT" if msg["role"] == "assistant" else "USER"
entry.message = msg_content

# After
if msg["role"] == "assistant":
    entry = genai_models.CohereChatBotMessage(message=msg_content)
else:
    entry = genai_models.CohereUserMessage(message=msg_content)
```

**変更理由**: OCI GenAI SDK の Cohere Chat API は、会話履歴の各エントリに `message` フィールドを必須とする。基底クラス `CohereMessage` には SDK スキーマ上の `message` プロパティが存在せず、シリアライズ時に無視される。専用サブクラスは `message` をスキーマプロパティとして定義しているため、正しくシリアライズされる。

**テスト計画**:
- ユニットテスト: `_build_cohere_params` が `CohereUserMessage` / `CohereChatBotMessage` を返すことを確認
- 統合テスト: `/api/chat` エンドポイントで連続会話（3往復以上）が成功することを確認
- E2Eテスト: ブラウザから同一会話で5件以上のメッセージ送受信

### Phase 4: BUG-002 修正（Low）

**修正箇所**:
1. `src/reporter/web/static/index.html` — DOMPurify スクリプトタグ追加
2. `src/reporter/web/static/chat.js` — `renderMarkdown` 関数にサニタイズ処理追加
3. `src/reporter/web/static/vendor/purify.min.js` — DOMPurify ライブラリ追加

**変更内容**:
```javascript
// chat.js — renderMarkdown
renderMarkdown(text) {
    if (!text) return '';
    let html = (typeof marked !== 'undefined') ? marked.parse(text) : text.replace(/\n/g, '<br>');
    if (typeof DOMPurify !== 'undefined') {
        html = DOMPurify.sanitize(html);
    }
    return html;
}
```

**変更理由**: `x-html` ディレクティブは innerHTML として描画するため、LLM が生成したHTMLに悪意あるスクリプトやイベントハンドラが含まれる可能性がある。DOMPurify はデフォルト設定で安全なHTMLタグ・属性のみを許可し、`<script>`, `onerror`, `onclick` 等を除去する。

**テスト計画**:
- E2Eテスト: `<script>alert('xss')</script>` を含む応答がスクリプト実行されないことを確認
- E2Eテスト: `<img onerror="alert('xss')" src="x">` のイベントハンドラが除去されることを確認
- 目視確認: 正規Markdownが正しくレンダリングされること

### Phase 5: テストレポート再現・検証

テストレポート（docs/chat-test-report.md）の全シナリオを再実行:

| シナリオ | ラリー数 | 期待結果 |
|----------|---------|---------|
| 1. 一般挨拶・基本会話 | 4 | 4/4 成功 |
| 2. レポート生成・フォローアップ | 4 | 4/4 成功 |
| 3. エッジケース・セキュリティ | 5 | 5/5 成功 |

**検証方法**: Playwright ブラウザ自動操作 + REST API 直接呼び出し（テストレポートと同じ手法）

## Complexity Tracking

違反なし。追跡不要。
