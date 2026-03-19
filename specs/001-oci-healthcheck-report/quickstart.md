# Quickstart: OCI ヘルスチェックレポート

## 前提条件

- Python 3.11+
- uv（パッケージマネージャ）
- cost-analyzer エージェントが A2A 対応で稼働中（Kubernetes またはローカル）

## セットアップ

```bash
# リポジトリクローン
git clone <repo-url> && cd reporter

# 依存インストール
uv sync

# 環境変数設定
export REPORTER_AGENT_URL=http://cost-analyzer.default.svc.cluster.local
export REPORTER_TENANT_ID=ocid1.tenancy.oc1..your-tenant-ocid
```

## 実行

```bash
# レポート生成（stdout に出力）
uv run reporter report

# 期間指定（直近7日）
uv run reporter report --period-days 7

# ファイルに出力
uv run reporter report -o healthcheck-report.md
```

## 開発

```bash
# 開発用依存含めてインストール
uv sync --all-extras

# テスト実行
uv run pytest

# カバレッジ付きテスト
uv run pytest --cov=reporter --cov-report=term-missing

# リンター
uv run ruff check src/
uv run ruff format src/

# 型チェック
uv run mypy src/
```

## プロジェクト構成

```
src/reporter/
├── __init__.py
├── __main__.py          # python -m reporter エントリポイント
├── cli.py               # CLI 定義（typer）
├── config.py            # 設定管理（pydantic-settings）
├── models/
│   ├── __init__.py
│   ├── resource.py      # OciResource
│   ├── cost.py          # CostEntry
│   └── report.py        # HealthCheckReport, ReconciliationResult 等
├── agents/
│   ├── __init__.py
│   └── cost_analyzer.py # A2A クライアント（cost-analyzer 接続）
├── reconciler.py         # OCID 突合ロジック
├── analyzer.py           # 異常検知・サービス集計
└── report/
    ├── __init__.py
    ├── generator.py      # レポート生成オーケストレーション
    └── templates/
        └── healthcheck.md.j2  # Jinja2 テンプレート
```
