# Implementation Plan: OCI ヘルスチェックレポート

**Branch**: `001-oci-healthcheck-report` | **Date**: 2026-03-18 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/001-oci-healthcheck-report/spec.md`

## Summary

OCI 環境のリソース情報とコスト情報を A2A プロトコル経由で cost-analyzer エージェントから取得し、OCID をキーに突合して統合ヘルスチェックレポートを生成する Python CLI ツール。異常検知（停止中×課金あり）とコスト上位サービス分析を含む。

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: a2a-sdk, httpx, pydantic, typer, jinja2, rich
**Storage**: N/A（ステートレス、レポートは stdout またはファイル出力）
**Testing**: pytest, pytest-asyncio, respx, pytest-cov
**Target Platform**: Linux（Kubernetes Pod またはローカル実行）
**Project Type**: CLI ツール
**Performance Goals**: 単一レポート生成が 30 秒以内（外部エージェント応答時間除く）
**Constraints**: Constitution 準拠（p95 200ms は内部処理のみ適用、外部 I/O 除外）
**Scale/Scope**: 単一テナント、MVP、オンデマンド実行

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

### I. コード品質 ✅

| 原則 | 対応 |
|------|------|
| 単一責任 | モジュール分割: agents/, reconciler, analyzer, report/ |
| 関数50行以内 | 各処理を小さな関数に分割 |
| マジックナンバー排除 | config.py で定数管理 |
| 命名統一 | snake_case（Python 標準）、日本語コメント |
| 重複排除 | A2A クライアントの共通処理を基底に集約 |

### II. テスト基準 ✅

| 原則 | 対応 |
|------|------|
| ユニットテスト必須 | 全モジュールに対応テスト |
| ストーリー別テストシナリオ | P1/P2/P3 それぞれに integration テスト |
| 外部依存最小化 | respx で A2A 通信をモック |
| カバレッジ 80%+ | pytest-cov で計測 |
| 結合テスト | A2A クライアントの通信境界でテスト |
| テスト名明確化 | 日本語でテスト対象の振る舞いを記述 |

### III. ユーザー体験の一貫性 ✅

| 原則 | 対応 |
|------|------|
| 出力フォーマット統一 | Jinja2 テンプレートで Markdown 統一出力 |
| エラーメッセージ具体的 | 次のアクション指示を含むメッセージ設計 |
| 日本語テキスト | 全出力・エラーメッセージを日本語で |
| 最小ステップ操作 | `reporter report` 1コマンドで完了 |

### IV. パフォーマンス要件 ✅

| 原則 | 対応 |
|------|------|
| p95 200ms | 内部処理（突合・レポート生成）に適用。外部 I/O は対象外 |
| メモリ線形以下 | リソース・コストデータのストリーム処理は MVP では不要（データ量が限定的） |
| プログレス表示 | rich で外部エージェント通信中のスピナー表示 |
| N+1 排除 | 一括取得→メモリ内 JOIN パターン |

### ゲート結果: **PASS** — 違反なし

---

### Phase 1 再チェック ✅

設計完了後の再評価。データモデル・コントラクト・プロジェクト構造がすべて Constitution 原則に適合。

## Project Structure

### Documentation (this feature)

```text
specs/001-oci-healthcheck-report/
├── plan.md              # 本ファイル
├── research.md          # Phase 0: 技術リサーチ
├── data-model.md        # Phase 1: データモデル定義
├── quickstart.md        # Phase 1: 開発クイックスタート
├── contracts/
│   ├── cli.md           # Phase 1: CLI コントラクト
│   └── a2a-messages.md  # Phase 1: A2A メッセージコントラクト
└── tasks.md             # Phase 2: タスク一覧（/speckit.tasks で生成）
```

### Source Code (repository root)

```text
src/reporter/
├── __init__.py
├── __main__.py              # python -m reporter エントリポイント
├── cli.py                   # CLI 定義（typer）
├── config.py                # 設定管理（pydantic-settings）
├── models/
│   ├── __init__.py
│   ├── resource.py          # OciResource モデル
│   ├── cost.py              # CostEntry モデル
│   └── report.py            # HealthCheckReport, ReconciliationResult, ServiceCostSummary
├── agents/
│   ├── __init__.py
│   └── cost_analyzer.py     # A2A クライアント（cost-analyzer 接続）
├── reconciler.py             # OCID 突合ロジック
├── analyzer.py               # 異常検知・コストサービス集計
└── report/
    ├── __init__.py
    ├── generator.py          # レポート生成オーケストレーション
    └── templates/
        └── healthcheck.md.j2 # Jinja2 レポートテンプレート

tests/
├── conftest.py               # 共通フィクスチャ
├── unit/
│   ├── test_reconciler.py    # 突合ロジックテスト
│   ├── test_analyzer.py      # 異常検知・集計テスト
│   └── test_report_generator.py  # レポート生成テスト
├── integration/
│   └── test_cost_analyzer_client.py  # A2A クライアント結合テスト
└── contract/
    └── test_a2a_response_parsing.py  # A2A レスポンスパーステスト

pyproject.toml                # プロジェクト設定・依存定義
```

**Structure Decision**: Python src レイアウトを採用。CLI ツールとしてインストール可能な構成。単一プロジェクトで十分な規模のため、モノレポ構成は不採用。

## Complexity Tracking

> 違反なし — このセクションは空。
