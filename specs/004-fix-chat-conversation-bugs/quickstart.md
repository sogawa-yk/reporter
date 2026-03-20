# Quickstart: チャット会話バグ修正

**Date**: 2026-03-20 | **Feature**: 004-fix-chat-conversation-bugs

## 前提条件

- Python 3.11+ がインストール済み
- プロジェクト依存関係がインストール済み（`pip install -e ".[web]"`）
- OCI GenAI API の認証情報が設定済み

## 修正手順

### Step 1: BUG-001 修正（会話履歴バグ）

`src/reporter/web/llm_client.py` の `_build_cohere_params` メソッド内で、`CohereMessage()` を `CohereUserMessage()` / `CohereChatBotMessage()` に置換する。

### Step 2: BUG-002 修正（HTMLサニタイズ）

1. DOMPurify の minified ビルドを `src/reporter/web/static/vendor/purify.min.js` に配置
2. `index.html` に `<script src="/static/vendor/purify.min.js" defer></script>` を追加
3. `chat.js` の `renderMarkdown` 関数内で `DOMPurify.sanitize()` を呼び出す

### Step 3: テスト実行

```bash
# ユニットテスト
pytest tests/unit/test_llm_client.py -v

# 統合テスト
pytest tests/integration/test_web_api.py -v

# ローカルサーバー起動（E2Eテスト用）
uvicorn src.reporter.web.app:app --host 0.0.0.0 --port 8000
```

### Step 4: テストレポート再現

テストレポート（docs/chat-test-report.md）の全13ラリーを Playwright で再実行し、全シナリオの合格を確認する。
