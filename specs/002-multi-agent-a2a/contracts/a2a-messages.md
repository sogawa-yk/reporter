# A2A メッセージコントラクト: 002 変更分

## 変更概要

001 で定義されたメッセージコントラクトを基盤とし、マルチエージェント構成に伴う変更を記述する。

## 1. resource-scanner へのリクエスト

001 で cost-analyzer に送信していたリソース一覧取得リクエストと同一形式。送信先が resource-scanner に変更される。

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

001 の `contracts/a2a-messages.md` セクション1「リソース一覧取得」と同一形式。

## 2. cost-analyzer へのリクエスト

001 で定義されたコスト情報取得リクエストと同一形式。変更なし。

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

### 期待レスポンス

001 の `contracts/a2a-messages.md` セクション2「コスト情報取得」と同一形式（直接形式・breakdown 形式の両方をサポート）。

## 3. Agent Card 期待構造

### resource-scanner

```json
{
  "name": "resource-scanner",
  "description": "OCI リソーススキャンエージェント",
  "url": "http://resource-scanner.{namespace}.svc.cluster.local",
  "capabilities": {},
  "skills": [
    {
      "id": "list-resources",
      "name": "リソース一覧取得",
      "description": "テナンシ内の全リソース一覧を取得する"
    }
  ]
}
```

### cost-analyzer

```json
{
  "name": "cost-analyzer",
  "description": "OCI コスト分析エージェント",
  "url": "http://cost-analyzer.{namespace}.svc.cluster.local",
  "capabilities": {},
  "skills": [
    {
      "id": "cost-report",
      "name": "コスト情報取得",
      "description": "指定期間のコスト情報を取得する"
    }
  ]
}
```

## 4. エラーハンドリングの変更

001 のレスポンス処理ルールを継承する。追加事項:

| 条件 | 処理 |
|------|------|
| resource-scanner 接続失敗 + cost-analyzer 成功 | コストデータのみで部分レポート生成。警告: 「リソース情報を取得できませんでした（resource-scanner 接続エラー）」 |
| resource-scanner 成功 + cost-analyzer 接続失敗 | リソースデータのみで部分レポート生成。警告: 「コスト情報を取得できませんでした（cost-analyzer 接続エラー）」 |
| 両方接続失敗 | エラーメッセージを表示して終了。各エージェントのエラー詳細を個別に提示 |
