# A2A メッセージコントラクト: reporter → cost-analyzer

reporter が cost-analyzer エージェントに送信するメッセージと、期待するレスポンスの形式。

## 1. リソース一覧取得

### リクエスト（TextPart）

```json
{
  "role": "user",
  "parts": [
    {
      "kind": "text",
      "text": "テナンシ内の全リソース一覧を取得してください"
    }
  ],
  "messageId": "<uuid>"
}
```

### 期待レスポンス（DataPart）

Task 状態: `COMPLETED`、Artifact に DataPart として以下を含む:

```json
{
  "kind": "data",
  "data": {
    "type": "resource_list",
    "resources": [
      {
        "ocid": "ocid1.instance.oc1.ap-tokyo-1.xxxxx",
        "display_name": "web-server-01",
        "resource_type": "Instance",
        "service": "COMPUTE",
        "lifecycle_state": "RUNNING",
        "compartment_id": "ocid1.compartment.oc1..xxxxx",
        "region": "ap-tokyo-1",
        "time_created": "2025-01-15T10:30:00Z",
        "tags": {"env": "production"}
      }
    ]
  }
}
```

## 2. コスト情報取得

### リクエスト（TextPart）

```json
{
  "role": "user",
  "parts": [
    {
      "kind": "text",
      "text": "{start_date}から{end_date}のサービス別コストを教えて"
    }
  ],
  "messageId": "<uuid>"
}
```

日付形式: `YYYY-MM-DD`（例: `2026-02-16から2026-03-18のサービス別コストを教えて`）

### 期待レスポンス（DataPart）

Task 状態: `COMPLETED`、Artifact または status.message に DataPart として以下のいずれかの形式を含む。

#### 形式1: 直接形式（リソース単位の詳細コスト）

```json
{
  "kind": "data",
  "data": {
    "type": "cost_report",
    "costs": [
      {
        "resource_id": "ocid1.instance.oc1.ap-tokyo-1.xxxxx",
        "service": "COMPUTE",
        "resource_name": "web-server-01",
        "computed_amount": 150.00,
        "currency": "USD",
        "time_usage_started": "2026-02-16T00:00:00Z",
        "time_usage_ended": "2026-03-18T00:00:00Z",
        "unit": "OCPU_HOURS",
        "quantity": 720.0,
        "compartment_id": "ocid1.compartment.oc1..xxxxx",
        "sku_name": "B91962 - VM.Standard.E4.Flex - OCPU per hour"
      }
    ]
  }
}
```

#### 形式2: breakdown 形式（サービス単位の集計コスト）

```json
{
  "kind": "data",
  "data": {
    "data": {
      "items": [
        {
          "service": "COMPUTE",
          "amount": 150.00,
          "percentage": 45.5
        }
      ],
      "currency": "JPY"
    }
  }
}
```

breakdown 形式の場合、`resource_id` は None となり、期間はリクエストで指定した期間が使用される。

## 3. エラーレスポンス

Task 状態: `FAILED`、Message に TextPart として以下を含む:

```json
{
  "role": "agent",
  "parts": [
    {
      "kind": "text",
      "text": "エラー: テナンシへのアクセス権限がありません。IAMポリシーを確認してください。"
    }
  ]
}
```

## 4. レスポンス処理ルール

| 条件 | 処理 |
|------|------|
| Task 状態 = `COMPLETED` + DataPart あり（artifacts または status.message） | 正常パース |
| Task 状態 = `COMPLETED` + TextPart のみ | エラーとして処理（DataPart 形式が必要） |
| Task 状態 = `FAILED` | エラーメッセージを抽出してユーザーに提示 |
| Task 状態 = `INPUT_REQUIRED` | 追加入力が必要な旨をユーザーに提示 |
| Task 状態 = `CANCELED` / `REJECTED` | タスク拒否としてエラーを報告 |
| レスポンスが Message 型 + DataPart あり | 正常パース |
| レスポンスが Message 型 + TextPart のみ | エラーとして処理 |
| 通信タイムアウト / 接続エラー | 1回リトライ後、エラーを報告 |

## 5. Agent Card 期待構造

```json
{
  "name": "cost-analyzer",
  "description": "OCI リソース・コスト分析エージェント",
  "url": "http://cost-analyzer.{namespace}.svc.cluster.local",
  "capabilities": {},
  "skills": [
    {
      "id": "list-resources",
      "name": "リソース一覧取得",
      "description": "テナンシ内の全リソース一覧を取得する"
    },
    {
      "id": "cost-report",
      "name": "コスト情報取得",
      "description": "指定期間のコスト情報を取得する"
    }
  ]
}
```
