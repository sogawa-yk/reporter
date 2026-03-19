# Implementation Plan: Web チャットインターフェース

**Branch**: `003-web-chat-ui` | **Date**: 2026-03-19 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/003-web-chat-ui/spec.md`

## Summary

ブラウザからアクセスするチャット UI を追加し、自然言語でヘルスチェックレポートの生成・フォローアップ質問ができるようにする。バックエンドは FastAPI + WebSocket でリアルタイム通信、OCI GenAI Service で自然言語解釈、SQLite で会話履歴永続化。フロントエンドは軽量な HTML/CSS/JS チャット UI。Kubernetes 上の既存 IngressClass で公開する。

## Technical Context

**Language/Version**: Python 3.11+（バックエンド）、HTML/CSS/JavaScript（フロントエンド）
**Primary Dependencies**: FastAPI, uvicorn, websockets, oci（OCI GenAI Service）、既存 reporter モジュール群
**Storage**: SQLite（会話履歴・レポートスナップショット）
**Testing**:
- ローカル: pytest, pytest-asyncio, respx（単体テスト・結合テスト）
- K8s上: Playwright MCP（フロントエンド E2E テスト）、httpx（API 結合テスト）
**Target Platform**: Linux（Kubernetes クラスタ、既存 IngressClass で公開）
**Project Type**: Web アプリケーション（バックエンド API + フロントエンド）
**Performance Goals**: チャットメッセージ送信から初回レスポンスまで 200ms 以内（p95、LLM 応答を除く）
**Constraints**: 同時接続 10 ユーザー以下、認証なし（MVP）
**Scale/Scope**: チャット画面 1 画面、WebSocket 接続 + REST API

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 判定 | 根拠 |
|------|------|------|
| I. コード品質 | PASS | バックエンドは既存 reporter モジュールを活用、Web 層は FastAPI で薄く構築。単一責任を維持。 |
| II. テスト基準 | PASS | ローカルで単体・結合テスト（pytest）→ K8s デプロイ後に結合・E2E テスト（Playwright MCP）の2段階テスト戦略。 |
| III. ユーザー体験の一貫性 | PASS | チャット UI は日本語テキスト。エラーメッセージは具体的な対処方法を含む。レポート表示は CLI 出力と同等。 |
| IV. パフォーマンス要件 | PASS | WebSocket でリアルタイム通信。LLM ストリーミングレスポンスで進捗表示。SQLite は 10 ユーザー規模で十分。 |

## Project Structure

### Documentation (this feature)

```text
specs/003-web-chat-ui/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── api.md
│   └── websocket.md
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/reporter/
├── (既存モジュール — 変更なし)
├── web/                         # Web チャット機能（新規）
│   ├── __init__.py
│   ├── app.py                   # FastAPI アプリケーション定義
│   ├── routes.py                # REST API ルート
│   ├── ws.py                    # WebSocket ハンドラ
│   ├── chat_service.py          # チャットビジネスロジック
│   ├── llm_client.py            # OCI GenAI Service クライアント
│   ├── db.py                    # SQLite データベース操作
│   └── static/                  # フロントエンド静的ファイル
│       ├── index.html           # チャット画面
│       ├── style.css            # スタイルシート
│       └── chat.js              # チャット JavaScript
├── models/
│   └── conversation.py          # Conversation, ChatMessage モデル（新規）

k8s/                             # Kubernetes マニフェスト（新規）
├── deployment.yaml              # reporter-web Deployment
├── service.yaml                 # ClusterIP Service
└── ingress.yaml                 # Ingress（既存 IngressClass を使用）

tests/
├── unit/
│   ├── test_chat_service.py     # チャットサービスのテスト
│   ├── test_llm_client.py       # LLM クライアントのテスト
│   └── test_db.py               # DB 操作のテスト
├── integration/
│   ├── test_web_api.py          # REST API 結合テスト（ローカル）
│   └── test_websocket.py        # WebSocket 結合テスト（ローカル）
├── e2e/
│   └── test_chat_e2e.py         # Playwright MCP E2E テスト（K8s 上）
└── k8s/
    ├── test_k8s_api.py          # K8s 上 API 結合テスト
    └── test_k8s_websocket.py    # K8s 上 WebSocket 結合テスト
```

**Structure Decision**: 既存の `src/reporter/` 構造に `web/` サブパッケージを追加。フロントエンドは `web/static/` に配置し FastAPI の StaticFiles で配信。Kubernetes マニフェストは `k8s/` ディレクトリに配置。テストはローカル用（unit/, integration/）と K8s 用（e2e/, k8s/）に分離。

## Test Strategy

### 1. ローカルテスト（CI/開発環境）

- **単体テスト** (pytest): chat_service, llm_client, db の各モジュール
- **結合テスト** (pytest + httpx/websockets): FastAPI アプリケーションに対する API・WebSocket テスト

### 2. K8s デプロイ後テスト

- **K8s 結合テスト** (pytest + httpx): デプロイ済みアプリケーションの API エンドポイントに対するテスト
- **E2E テスト** (Playwright MCP): ブラウザ操作によるチャット UI のエンドツーエンドテスト

### テスト実行順序

```
ローカル単体テスト → ローカル結合テスト → K8s デプロイ → K8s 結合テスト → K8s E2E テスト
```

## Complexity Tracking

> 違反なし — 追加の正当化は不要
