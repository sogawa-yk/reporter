# A2A エージェント Kubernetes サービスディスカバリ仕様

本ドキュメントは、Kubernetes クラスタ上で A2A（Agent-to-Agent）対応エージェントを自動発見可能にするためのラベル・アノテーション規約を定義します。

この規約に従うことで、reporter をはじめとする A2A クライアントが **設定なしで** クラスタ内の全エージェントを自動検出し、利用できるようになります。

## 対象読者

- A2A 対応エージェントを Kubernetes 上にデプロイする開発者
- エージェントの Helm Chart や Kustomize マニフェストを管理する運用担当者

---

## 認証

A2A エージェント間の通信には **API キー認証** を使用します。

### Kubernetes Secret: `mini-a2a-auth`

全エージェントは共通の Kubernetes Secret `mini-a2a-auth` に格納された API キーで認証します。

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: mini-a2a-auth
type: Opaque
data:
  api-key: <base64 エンコードされた API キー>
```

### エージェント側の実装要件

1. **リクエストヘッダー `x-api-key` で API キーを受け取ること**
2. API キーが不正または未指定の場合は `401 Unauthorized` を返すこと
3. Secret をコンテナにマウントまたは環境変数で注入すること

#### Secret の利用方法（Deployment マニフェスト例）

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: my-agent
spec:
  template:
    spec:
      containers:
        - name: my-agent
          env:
            - name: A2A_API_KEY
              valueFrom:
                secretKeyRef:
                  name: mini-a2a-auth
                  key: api-key
```

### reporter 側の動作

reporter は以下の優先順位で API キーを取得します:

1. `--api-key` CLI オプション
2. `REPORTER_API_KEY` 環境変数
3. Kubernetes Secret `mini-a2a-auth` から自動取得（`kubectl get secret`）

取得した API キーは `x-api-key` ヘッダーとして全 A2A リクエストに付与されます。

---

## 必須要件

### 1. Service ラベル

以下のラベルを Kubernetes Service に付与してください。

| ラベルキー | 値 | 必須 | 説明 |
|-----------|-----|------|------|
| `a2a.protocol/enabled` | `"true"` | **必須** | A2A 対応サービスであることを示す。ディスカバリの検索条件に使用 |
| `a2a.protocol/version` | `"0.3"` | **必須** | A2A プロトコルバージョン（メジャー.マイナー） |

### 2. Service アノテーション

以下のアノテーションを Kubernetes Service に付与してください。

| アノテーションキー | 値の例 | 必須 | 説明 |
|-------------------|--------|------|------|
| `a2a.protocol/agent-card-path` | `/a2a/.well-known/agent-card.json` | 任意 | Agent Card のパス。省略時は `/.well-known/agent-card.json` |
| `a2a.protocol/transport` | `JSONRPC` | 任意 | 優先トランスポート。省略時は `JSONRPC` |
| `a2a.protocol/description` | `OCI コスト分析エージェント` | 推奨 | エージェントの簡潔な説明（日本語可） |

### 3. Agent Card エンドポイント

サービスは以下のいずれかのパスで Agent Card を HTTP GET で返す必要があります。

```
GET /.well-known/agent-card.json
GET /{カスタムパス}  ← a2a.protocol/agent-card-path で指定した場合
```

レスポンスは [A2A Agent Card 仕様](https://a2a-protocol.org/latest/specification/) に準拠した JSON です。

### 4. ポート

Service のポートに `a2a` という名前を付けることを推奨します。

```yaml
ports:
  - name: a2a
    port: 8080
    targetPort: 8080
```

ポート名が `a2a` でない場合、reporter は Service の最初のポートを使用します。

---

## Service マニフェスト例

### 最小構成

```yaml
apiVersion: v1
kind: Service
metadata:
  name: cost-analyzer
  labels:
    app: cost-analyzer
    a2a.protocol/enabled: "true"
    a2a.protocol/version: "0.3"
spec:
  selector:
    app: cost-analyzer
  ports:
    - name: a2a
      port: 8080
      targetPort: 8080
```

### 全項目指定

```yaml
apiVersion: v1
kind: Service
metadata:
  name: resource-scanner
  labels:
    app: resource-scanner
    a2a.protocol/enabled: "true"
    a2a.protocol/version: "0.3"
  annotations:
    a2a.protocol/agent-card-path: "/.well-known/agent-card.json"
    a2a.protocol/transport: "JSONRPC"
    a2a.protocol/description: "OCI リソーススキャンエージェント"
spec:
  selector:
    app: resource-scanner
  ports:
    - name: a2a
      port: 8080
      targetPort: 8080
```

---

## ディスカバリの仕組み

reporter は以下の手順でエージェントを自動検出します。

```
1. kubectl get svc -l a2a.protocol/enabled=true（全 namespace）
     ↓
2. 各 Service から接続情報を構築
   - URL: http://{name}.{namespace}.svc.cluster.local:{port}
   - Agent Card パス: アノテーション or デフォルト
     ↓
3. Agent Card を HTTP GET で取得
     ↓
4. Agent Card の skills[] からスキル一覧を把握
     ↓
5. タスクに応じて適切なエージェントを選択・呼び出し
```

---

## エージェント開発者向けチェックリスト

新しい A2A エージェントをクラスタにデプロイする際、以下を確認してください。

- [ ] Service に `a2a.protocol/enabled: "true"` ラベルを付与した
- [ ] Service に `a2a.protocol/version: "0.3"` ラベルを付与した
- [ ] Agent Card エンドポイント（`/.well-known/agent-card.json`）が HTTP GET で応答する
- [ ] Agent Card に `name`, `description`, `skills[]` が含まれている
- [ ] 各 skill に `id`, `name`, `description`, `tags[]` が定義されている
- [ ] A2A メッセージ送信（`message/send`）に対して JSON-RPC 2.0 形式で応答する
- [ ] レスポンスの DataPart に構造化データを含めている（テキストのみは非推奨）
- [ ] `x-api-key` ヘッダーによる API キー認証を実装した
- [ ] Deployment で Secret `mini-a2a-auth` を環境変数としてマウントした
- [ ] API キー未指定時に `401 Unauthorized` を返すことを確認した

---

## Agent Card の要件

A2A プロトコル仕様に準拠した Agent Card を返してください。reporter が利用する主要フィールド:

```json
{
  "name": "エージェント名",
  "description": "エージェントの説明",
  "url": "http://localhost:8080/a2a",
  "version": "1.0.0",
  "protocolVersion": "0.3.0",
  "defaultInputModes": ["text", "data"],
  "defaultOutputModes": ["text", "data"],
  "capabilities": {},
  "skills": [
    {
      "id": "skill-id",
      "name": "スキル名",
      "description": "スキルの説明",
      "tags": ["tag1", "tag2"],
      "inputModes": ["text"],
      "outputModes": ["data"]
    }
  ]
}
```

**注意**: `url` フィールドにはコンテナ内のローカルアドレス（例: `http://localhost:8080/a2a`）を設定して構いません。reporter は Kubernetes Service の DNS 名を使用してアクセスし、`url` のパス部分（`/a2a`）のみを利用します。

---

## レスポンス形式の推奨事項

reporter がデータを効果的に活用するために、以下の形式を推奨します。

### DataPart を使用する

テキストのみのレスポンスではなく、構造化データを `DataPart` で返してください。

```json
{
  "kind": "data",
  "data": {
    "type": "レスポンス種別を示す文字列",
    "data": { ... }
  }
}
```

### エラー時は FAILED 状態 + メッセージ

```json
{
  "status": {
    "state": "failed",
    "message": {
      "parts": [
        {
          "kind": "data",
          "data": {
            "error_type": "エラー種別",
            "message": "ユーザー向けエラーメッセージ",
            "guidance": "次のアクションの指示"
          }
        }
      ]
    }
  }
}
```

---

## 既存エージェントの移行

既にデプロイ済みの A2A エージェント（例: cost-analyzer）に本規約を適用するには、Service にラベルを追加するだけです。

```bash
kubectl label svc cost-analyzer \
  a2a.protocol/enabled=true \
  a2a.protocol/version=0.3
```

アノテーションの追加（Agent Card パスがデフォルトと異なる場合）:

```bash
kubectl annotate svc cost-analyzer \
  a2a.protocol/agent-card-path="/.well-known/agent-card.json"
```

---

## FAQ

**Q: 複数の namespace にエージェントがある場合は？**
reporter は全 namespace を検索します。RBAC で `list services` 権限が必要です。

**Q: Agent Card のパスが `/.well-known/agent-card.json` でない場合は？**
`a2a.protocol/agent-card-path` アノテーションでカスタムパスを指定してください。

**Q: エージェントが一時的にダウンしている場合は？**
Agent Card の取得に失敗したエージェントはスキップされ、利用可能なエージェントのみが使用されます。

**Q: 認証はどう設定すれば良い？**
全エージェントが共通の Kubernetes Secret `mini-a2a-auth` を参照します。エージェントは `x-api-key` ヘッダーで API キーを受け取り、検証してください。reporter は自動で Secret から API キーを取得してリクエストに付与します。詳細は本ドキュメントの「認証」セクションを参照してください。
