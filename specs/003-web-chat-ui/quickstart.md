# Quickstart: Web チャットインターフェース

## 前提条件

- Python 3.11+
- Kubernetes クラスタにアクセス可能（kubectl 設定済み）
- 既存 IngressClass が利用可能
- resource-scanner / cost-analyzer エージェントが稼働中
- OCI 認証設定（Instance Principal または API Key）
- OCI GenAI Service が利用可能なコンパートメント

## ローカル開発

### セットアップ

```bash
# インストール（Web 依存含む）
pip install -e ".[web]"

# 環境変数
export REPORTER_TENANT_ID=ocid1.tenancy.oc1..aaaaaa...
export OCI_GENAI_COMPARTMENT_ID=ocid1.compartment.oc1..aaaaaa...
# ローカル: ~/.oci/config を使用、K8s: Instance Principal を使用

# 開発サーバー起動
python -m reporter.web
# → http://localhost:8000 でチャット UI にアクセス
```

### ローカルテスト

```bash
# 単体テスト
pytest tests/unit/test_chat_service.py tests/unit/test_llm_client.py tests/unit/test_db.py -v

# 結合テスト
pytest tests/integration/test_web_api.py tests/integration/test_websocket.py -v
```

## Kubernetes デプロイ

### デプロイ

```bash
# Docker イメージビルド & プッシュ
docker build -t reporter-web:latest .
docker push <registry>/reporter-web:latest

# K8s マニフェスト適用
kubectl apply -f k8s/

# デプロイ確認
kubectl get pods -l app=reporter-web
kubectl get ingress reporter-web
```

### K8s 上テスト

```bash
# K8s 結合テスト（デプロイ済みアプリに対して）
REPORTER_WEB_URL=https://<ingress-host> pytest tests/k8s/ -v

# E2E テスト（Playwright MCP）
REPORTER_WEB_URL=https://<ingress-host> pytest tests/e2e/ -v
```

## 基本的な使い方

1. ブラウザで `http://localhost:8000`（ローカル）または Ingress URL にアクセス
2. チャット画面が表示される
3. 「レポートを生成して」とメッセージを入力して送信
4. 進捗表示後、ヘルスチェックレポートが表示される
5. フォローアップの質問を入力（例:「異常リソースの詳細は？」）

## トラブルシューティング

| 問題 | 対処 |
|------|------|
| チャットに「エージェントが見つかりません」と表示 | `reporter discover` で A2A エージェントの検出状況を確認 |
| LLM 応答がない | OCI 認証設定（~/.oci/config または Instance Principal）と `OCI_GENAI_COMPARTMENT_ID` を確認 |
| WebSocket 接続が切れる | ブラウザのコンソールでエラーを確認。Ingress の WebSocket タイムアウト設定を確認 |
| 会話履歴が表示されない | SQLite ファイルのパーミッションと PersistentVolume のマウント状態を確認 |
