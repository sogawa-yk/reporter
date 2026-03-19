# Quickstart: マルチエージェント A2A 連携

## 前提条件

- Python 3.11+
- Kubernetes クラスタにアクセス可能（kubectl 設定済み）
- resource-scanner と cost-analyzer が A2A 対応で稼働中
- 各 Service に `a2a.protocol/enabled=true` ラベルが付与済み

## セットアップ

```bash
# インストール
pip install -e .

# エージェントの検出確認
reporter discover
```

## 基本的な使い方

```bash
# サービスディスカバリで自動接続してレポート生成
reporter report --tenant-id ocid1.tenancy.oc1..aaaaaa...

# ファイルに出力
reporter report --tenant-id ocid1.tenancy.oc1..aaaaaa... -o report.md

# 集計期間を7日に変更
reporter report --tenant-id ocid1.tenancy.oc1..aaaaaa... --period-days 7
```

## K8s Service の準備

各エージェントの Service に以下のラベルとアノテーションを設定する:

```yaml
apiVersion: v1
kind: Service
metadata:
  name: resource-scanner
  labels:
    a2a.protocol/enabled: "true"
  annotations:
    a2a.protocol/description: "OCI リソーススキャンエージェント"
spec:
  ports:
    - name: a2a
      port: 9999
  selector:
    app: resource-scanner
---
apiVersion: v1
kind: Service
metadata:
  name: cost-analyzer
  labels:
    a2a.protocol/enabled: "true"
  annotations:
    a2a.protocol/description: "OCI コスト分析エージェント"
spec:
  ports:
    - name: a2a
      port: 9999
  selector:
    app: cost-analyzer
```

## トラブルシューティング

| 問題 | 対処 |
|------|------|
| エージェントが見つからない | `reporter discover` で検出状況を確認。Service に `a2a.protocol/enabled=true` ラベルがあるか確認 |
| 部分レポートが生成される | レポート冒頭の警告バナーで欠落データを確認。該当エージェントの稼働状況を確認 |
| Agent Card 取得に失敗 | エージェントの `/.well-known/agent-card.json` にアクセスできるか確認 |
