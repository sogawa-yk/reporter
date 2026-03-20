# Research: Web チャットインターフェース

**Date**: 2026-03-19
**Feature Branch**: `003-web-chat-ui`

## 1. Web フレームワーク選定

**Decision**: FastAPI + uvicorn

**Rationale**:
- 既存プロジェクトが Python 3.11+ / async ベースであり、FastAPI は自然な選択
- WebSocket のネイティブサポートにより、リアルタイム通信が容易
- 静的ファイル配信（StaticFiles）が組み込みで、フロントエンドを同一サーバーで配信可能
- 自動 API ドキュメント生成（OpenAPI/Swagger）

**Alternatives considered**:
- Flask: WebSocket サポートが弱い、async 対応が不十分
- Django: オーバースペック、既存プロジェクトとの統合が煩雑
- Starlette: FastAPI の基盤であり、FastAPI を使うことで型ヒント等の恩恵を得られる

## 2. リアルタイム通信方式

**Decision**: WebSocket

**Rationale**:
- LLM のストリーミングレスポンスをリアルタイムでブラウザに配信するのに最適
- レポート生成の進捗状況をプッシュ配信できる
- FastAPI が WebSocket をネイティブサポート

**Alternatives considered**:
- Server-Sent Events (SSE): サーバーからクライアントへの片方向のみ。双方向通信が必要なチャットには不向き
- ポーリング: リアルタイム性が低く、不要なリクエストが増える

## 3. LLM サービス連携

**Decision**: OCI GenAI Service（oci Python SDK）

**Rationale**:
- インフラが OCI 上で稼働しており、OCI GenAI Service との統合が最も自然
- OCI の認証基盤（Instance Principal / API Key）をそのまま活用可能
- K8s Pod から Instance Principal で認証でき、追加のシークレット管理が不要
- Chat API でマルチターン会話をネイティブサポート

**Alternatives considered**:
- Anthropic Claude API: 外部サービスへの依存が増え、API Key 管理が必要
- OpenAI API: 同上
- ローカル LLM: 推論サーバーの運用負荷が高い

## 4. 会話履歴の永続化

**Decision**: SQLite（aiosqlite で async 対応）

**Rationale**:
- 同時接続 10 ユーザー以下の規模では SQLite で十分
- 追加のデータベースサーバーが不要で、デプロイがシンプル
- ファイルベースのため、K8s の PersistentVolume に配置可能

**Alternatives considered**:
- PostgreSQL: 小規模環境ではオーバースペック、運用負荷が増す
- Redis: 永続化設定が必要で、会話履歴の長期保存に不向き
- ファイルシステム（JSON）: クエリが非効率、同時書き込みで競合リスク

## 5. フロントエンド設計

**Decision**: バニラ HTML/CSS/JavaScript（フレームワークなし）

**Rationale**:
- チャット画面は1画面のみで、SPA フレームワークを導入するほどの複雑さがない
- ビルドステップ不要で、FastAPI の StaticFiles から直接配信可能
- Markdown レンダリングは marked.js ライブラリを CDN から読み込み

**Alternatives considered**:
- React/Vue: ビルドツールチェーン（Node.js, webpack/vite）が必要でプロジェクトの複雑性が増す
- htmx: サーバーサイドレンダリングには良いが、WebSocket 双方向通信との相性が中程度

## 6. Kubernetes デプロイ戦略

**Decision**: 既存 IngressClass を使用した Ingress + ClusterIP Service + Deployment

**Rationale**:
- ユーザーの指定通り、既存 IngressClass を使用
- Deployment + Service + Ingress の標準的な K8s パターン
- SQLite データはPersistentVolume にマウント

**構成**:
- Deployment: reporter-web（uvicorn でFastAPI アプリケーションを起動）
- Service: ClusterIP（ポート 8000）
- Ingress: 既存 IngressClass でパスベースルーティング

## 7. テスト戦略

**Decision**: ローカル（pytest）→ K8s（pytest + Playwright MCP）の2段階

**Rationale**:
- ユーザーの指定通り、ローカルで単体・結合テスト後に K8s デプロイし、K8s 上で結合・E2E テスト
- フロントエンドの E2E テストは Playwright MCP を使用

**テストレイヤー**:
1. ローカル単体テスト: chat_service, llm_client, db（LLM はモック）
2. ローカル結合テスト: FastAPI TestClient で API・WebSocket テスト
3. K8s 結合テスト: デプロイ済み URL に対して httpx でリクエスト
4. K8s E2E テスト: Playwright MCP でブラウザ操作テスト
