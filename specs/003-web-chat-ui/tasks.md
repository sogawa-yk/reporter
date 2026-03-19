# Tasks: Web チャットインターフェース

**Input**: Design documents from `/specs/003-web-chat-ui/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

**Test Strategy**: ローカル単体・結合テスト → K8s デプロイ → K8s 結合・E2E テスト (Playwright MCP)

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: Web チャット機能のプロジェクト構造・依存関係・基盤の準備

- [x] T001 pyproject.toml に Web 依存（fastapi, uvicorn, aiosqlite, anthropic, websockets）を [web] extras として追加する in pyproject.toml
- [x] T002 web サブパッケージのディレクトリ構造を作成する in src/reporter/web/__init__.py
- [x] T003 [P] テストディレクトリ構造（tests/e2e/, tests/k8s/）を作成する in tests/e2e/__init__.py, tests/k8s/__init__.py
- [x] T004 [P] k8s マニフェスト用ディレクトリを作成する in k8s/

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 全ユーザーストーリーが依存するデータベース層・LLM クライアント・FastAPI アプリケーション基盤

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T005 Conversation, ChatMessage, ReportSnapshot の Pydantic モデルを作成する in src/reporter/models/conversation.py
- [x] T006 MessageRole, MessageType の列挙型を定義する in src/reporter/models/conversation.py
- [x] T007 models/__init__.py にチャットモデルを公開する in src/reporter/models/__init__.py
- [x] T008 SQLite データベース初期化・テーブル作成・CRUD 操作を実装する in src/reporter/web/db.py
- [x] T009 [P] LLM クライアント（Anthropic Claude API 連携、ストリーミング対応）を実装する in src/reporter/web/llm_client.py
- [x] T010 FastAPI アプリケーション定義（静的ファイル配信、CORS、ライフサイクル）を実装する in src/reporter/web/app.py
- [x] T011 python -m reporter.web エントリポイントを作成する in src/reporter/web/__init__.py
- [x] T012 テスト: DB 操作のユニットテストを作成する in tests/unit/test_db.py
- [ ] T013 [P] テスト: LLM クライアントのユニットテスト（モック）を作成する in tests/unit/test_llm_client.py

**Checkpoint**: DB + LLM クライアント + FastAPI アプリが起動する状態

---

## Phase 3: User Story 1 - チャットでヘルスチェックレポートを要求する (Priority: P1) 🎯 MVP

**Goal**: チャット UI からレポート生成を依頼し、進捗付きでレポートが表示される

**Independent Test**: ブラウザでチャット画面を開き、「レポートを生成して」と入力してレポートが表示されることを確認する

### Implementation for User Story 1

- [x] T014 [US1] チャットサービス（メッセージ受信→LLM 解釈→レポート生成→応答）を実装する in src/reporter/web/chat_service.py
- [x] T015 [US1] REST API ルート（会話一覧、作成、メッセージ取得、削除）を実装する in src/reporter/web/routes.py
- [x] T016 [US1] WebSocket ハンドラ（メッセージ送受信、ストリーミング、進捗配信）を実装する in src/reporter/web/ws.py
- [x] T017 [US1] チャット UI の HTML を作成する in src/reporter/web/static/index.html
- [x] T018 [P] [US1] チャット UI のスタイルシート（レスポンシブ、モバイル対応）を作成する in src/reporter/web/static/style.css
- [x] T019 [US1] チャット UI の JavaScript（WebSocket 接続、メッセージ送受信、Markdown レンダリング）を実装する in src/reporter/web/static/chat.js
- [x] T020 [US1] テスト: チャットサービスのユニットテストを作成する in tests/unit/test_chat_service.py
- [x] T021 [US1] テスト: REST API の結合テストを作成する in tests/integration/test_web_api.py
- [ ] T022 [US1] テスト: WebSocket の結合テストを作成する in tests/integration/test_websocket.py

**Checkpoint**: ブラウザでレポート生成が動作する状態

---

## Phase 4: User Story 2 - レポートの対話的な深掘り (Priority: P2)

**Goal**: 生成済みレポートに対するフォローアップ質問に LLM が回答する

**Independent Test**: レポート生成後に「異常リソースの詳細を教えて」と入力し、レポートデータに基づいた回答が返ることを確認する

### Implementation for User Story 2

- [x] T023 [US2] chat_service にフォローアップ質問処理（レポートデータを LLM コンテキストに追加）を実装する in src/reporter/web/chat_service.py
- [x] T024 [US2] db.py にレポートスナップショットの取得（会話 ID から最新レポート）を実装する in src/reporter/web/db.py
- [x] T025 [US2] テスト: フォローアップ質問のユニットテストを作成する in tests/unit/test_chat_service.py
- [x] T026 [US2] テスト: フォローアップ質問の結合テスト（WebSocket 経由）を作成する in tests/integration/test_websocket.py

**Checkpoint**: フォローアップ質問への回答が動作する状態

---

## Phase 5: User Story 3 - 会話履歴の保持と参照 (Priority: P3)

**Goal**: 会話履歴がサーバー側に保存され、ブラウザ再読み込み後も参照可能

**Independent Test**: 会話後にブラウザを再読み込みし、過去の会話が表示されることを確認する

### Implementation for User Story 3

- [x] T027 [US3] chat.js に会話一覧の表示・切り替え・新規作成 UI を実装する in src/reporter/web/static/chat.js
- [x] T028 [US3] chat.js にページ読み込み時の会話履歴復元ロジックを実装する in src/reporter/web/static/chat.js
- [x] T029 [P] [US3] index.html にサイドバー（会話一覧）のレイアウトを追加する in src/reporter/web/static/index.html
- [x] T030 [P] [US3] style.css にサイドバー・会話一覧のスタイルを追加する in src/reporter/web/static/style.css
- [x] T031 [US3] テスト: 会話履歴 REST API の結合テストを作成する in tests/integration/test_web_api.py

**Checkpoint**: 会話履歴の保持・復元が動作する状態

---

## Phase 6: Kubernetes デプロイ & テスト

**Purpose**: K8s マニフェスト作成、デプロイ、K8s 上での結合・E2E テスト

- [x] T032 Dockerfile を作成する in Dockerfile
- [x] T033 [P] K8s Deployment マニフェストを作成する in k8s/deployment.yaml
- [x] T034 [P] K8s Service マニフェストを作成する in k8s/service.yaml
- [x] T035 [P] K8s Ingress マニフェスト（既存 IngressClass 使用）を作成する in k8s/ingress.yaml
- [x] T036 K8s デプロイ実施（OCIR プッシュ + kubectl apply）
- [x] T037 テスト: K8s 上 REST API 結合テストを作成する in tests/k8s/test_k8s_api.py
- [x] T038 [P] テスト: K8s 上 WebSocket 結合テストを作成する in tests/k8s/test_k8s_websocket.py
- [ ] T039 テスト: Playwright MCP による E2E テスト（チャット送信→レポート表示）を作成する in tests/e2e/test_chat_e2e.py

**Checkpoint**: K8s 上でアプリケーションが動作し、全テストが通過する状態

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: 品質向上と仕上げ

- [x] T040 [P] エラーハンドリングの統一（WebSocket 切断、LLM タイムアウト、エージェント障害）を実装する in src/reporter/web/ws.py, src/reporter/web/chat_service.py
- [x] T041 [P] WebSocket 自動再接続ロジック（指数バックオフ、最大5回）を chat.js に追加する in src/reporter/web/static/chat.js
- [x] T042 quickstart.md の手順で動作検証を実行する（K8s API テスト 4件通過）

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 依存なし — 即座に開始可能
- **Foundational (Phase 2)**: Phase 1 完了後に開始。全ユーザーストーリーをブロック
- **User Story 1 (Phase 3)**: Phase 2 完了後に開始
- **User Story 2 (Phase 4)**: Phase 3 完了後に開始（US1 のチャットサービスとレポート生成に依存）
- **User Story 3 (Phase 5)**: Phase 3 完了後に開始（US1 の基本 UI に依存）
- **K8s デプロイ (Phase 6)**: Phase 3〜5 の必要なストーリー完了後
- **Polish (Phase 7)**: 全フェーズ完了後

### User Story Dependencies

- **User Story 1 (P1)**: Phase 2 完了後に開始可能。他ストーリーへの依存なし
- **User Story 2 (P2)**: US1 のチャットサービス・レポート生成に依存。US1 完了後に開始
- **User Story 3 (P3)**: US1 の基本 UI に依存。US1 完了後に開始。US2 とは独立して並行可能

### Parallel Opportunities

- Phase 1: T003 と T004 は並行実行可能
- Phase 2: T009 は T008 と並行実行可能、T012 と T013 は並行実行可能
- Phase 3: T018 は T017 と並行実行可能
- Phase 5: T029 と T030 は並行実行可能、US2 と US3 は並行実行可能
- Phase 6: T033, T034, T035 は並行実行可能、T037 と T038 は並行実行可能

---

## Parallel Example: User Story 1

```bash
# 基本 UI ファイルを並行作成:
Task: T017 "チャット UI の HTML を作成する in src/reporter/web/static/index.html"
Task: T018 "チャット UI のスタイルシートを作成する in src/reporter/web/static/style.css"
```

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup（T001-T004）
2. Complete Phase 2: Foundational（T005-T013）— CRITICAL
3. Complete Phase 3: User Story 1（T014-T022）
4. **STOP and VALIDATE**: ブラウザでレポート生成が動作することを確認
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → DB + LLM + FastAPI 基盤が動作
2. User Story 1 → チャットでレポート生成 → Deploy/Demo（MVP!）
3. User Story 2 → フォローアップ質問 → Deploy/Demo
4. User Story 3 → 会話履歴 → Deploy/Demo
5. K8s デプロイ → 本番環境で動作確認
6. Polish → エラーハンドリング・品質向上

### Test Execution Order

```
Phase 2: ローカル単体テスト (T012, T013)
Phase 3: ローカル単体テスト (T020) + 結合テスト (T021, T022)
Phase 4: ローカル単体テスト (T025) + 結合テスト (T026)
Phase 5: ローカル結合テスト (T031)
Phase 6: K8s デプロイ → K8s 結合テスト (T037, T038) → E2E テスト (T039, Playwright MCP)
```

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- フロントエンドはバニラ HTML/CSS/JS（ビルドステップ不要）
- LLM のモックには anthropic SDK のテストユーティリティを使用
- Playwright MCP は K8s デプロイ後の E2E テストでのみ使用
- 既存の reporter モジュール（reconciler, analyzer, agents 等）は変更不要
