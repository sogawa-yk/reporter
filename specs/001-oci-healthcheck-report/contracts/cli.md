# CLI コントラクト: reporter

## コマンド体系

### `reporter report`

統合ヘルスチェックレポートを生成する。

```
reporter report [OPTIONS]
```

**オプション**:

| オプション | 短縮 | 型 | 必須 | デフォルト | 説明 |
|-----------|------|-----|------|-----------|------|
| `--agent-url` | `-a` | TEXT | No | 環境変数 `REPORTER_AGENT_URL`、未設定時は K8s サービスディスカバリで自動検出 | cost-analyzer エージェントの base URL |
| `--tenant-id` | `-t` | TEXT | No | 環境変数 `REPORTER_TENANT_ID` | 対象テナンシ OCID |
| `--period-days` | `-p` | INT | No | `30` | コスト集計期間（日数） |
| `--api-key` | `-k` | TEXT | No | 環境変数 `REPORTER_API_KEY`、未設定時は K8s Secret `mini-a2a-auth` から取得 | A2A API キー |
| `--output` | `-o` | PATH | No | stdout | レポート出力先ファイルパス |

**環境変数**:

| 変数名 | 説明 |
|--------|------|
| `REPORTER_AGENT_URL` | cost-analyzer エージェントの base URL（例: `http://cost-analyzer.default.svc.cluster.local`） |
| `REPORTER_TENANT_ID` | 対象テナンシ OCID |
| `REPORTER_PERIOD_DAYS` | コスト集計期間（日数）デフォルト: 30 |
| `REPORTER_API_KEY` | A2A API キー |
| `REPORTER_LOG_LEVEL` | ログレベル（DEBUG, INFO, WARNING, ERROR）デフォルト: INFO |

**エージェント URL の解決順序**:

1. `--agent-url` CLI オプション
2. `REPORTER_AGENT_URL` 環境変数
3. Kubernetes サービスディスカバリ（ラベル `a2a.protocol/enabled=true` を持つ Service を検索）

**API キーの解決順序**:

1. `--api-key` CLI オプション
2. `REPORTER_API_KEY` 環境変数
3. Kubernetes Secret `mini-a2a-auth` の `api-key` キー

**出力**: Markdown 形式のヘルスチェックレポート（stdout またはファイル）

**終了コード**:

| コード | 意味 |
|--------|------|
| `0` | 正常終了 |
| `1` | エージェント通信エラー |
| `2` | 設定エラー（必須パラメータ不足等） |

---

### `reporter discover`

Kubernetes クラスタ内の A2A エージェントを一覧表示する。

```
reporter discover
```

**出力**: 検出された A2A エージェントのテーブル（名前、Namespace、URL、説明）

**検出条件**: Service に `a2a.protocol/enabled=true` ラベルが付与されていること

---

**使用例**:

```bash
# K8s サービスディスカバリ + Secret を使用して自動実行
reporter report --tenant-id ocid1.tenancy.oc1..aaaaaa...

# 環境変数を設定して実行
export REPORTER_AGENT_URL=http://cost-analyzer.default.svc.cluster.local
export REPORTER_TENANT_ID=ocid1.tenancy.oc1..aaaaaa...
reporter report

# オプション指定で実行
reporter report --agent-url http://localhost:9999 --tenant-id ocid1.tenancy.oc1..aaaaaa... --period-days 7

# API キーを指定
reporter report -a http://localhost:9999 -t ocid1.tenancy.oc1..aaaaaa... -k my-api-key

# ファイルに出力
reporter report -o report.md

# エージェントを検出
reporter discover
```
