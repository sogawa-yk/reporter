# Implementation Plan: マルチエージェント A2A 連携

**Branch**: `002-multi-agent-a2a` | **Date**: 2026-03-19 | **Spec**: [spec.md](./spec.md)
**Input**: Feature specification from `/specs/002-multi-agent-a2a/spec.md`

## Summary

現在単一エージェント（cost-analyzer）に依存しているデータ取得を、resource-scanner と cost-analyzer の2つの専用エージェントに分離する。Kubernetes サービスディスカバリで自動検出し、Agent Card の `name` / `skills` で役割を識別して自動接続する。片方のエージェントが利用不可でも部分レポートを生成するグレースフルデグレードを実装する。

## Technical Context

**Language/Version**: Python 3.11+
**Primary Dependencies**: a2a-sdk, httpx, pydantic, pydantic-settings, typer, jinja2, rich
**Storage**: N/A（ステートレス、レポートは stdout またはファイル出力）
**Testing**: pytest, pytest-asyncio, respx, pytest-cov
**Target Platform**: Linux（Kubernetes クラスタ内）
**Project Type**: CLI
**Performance Goals**: 2エージェント並行取得により単一エージェント時と同等のレスポンス時間を維持
**Constraints**: エージェント通信タイムアウト 120秒、リトライ 1回（001 から継承）
**Scale/Scope**: 単一テナント、2エージェント構成

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| 原則 | 判定 | 根拠 |
|------|------|------|
| I. コード品質 | PASS | 既存の CostAnalyzerClient を ResourceScannerClient と CostAnalyzerClient に分割し、共通ロジックは基底クラスに抽出。単一責任を維持。 |
| II. テスト基準 | PASS | 各エージェントクライアント・サービスディスカバリ・部分レポートのユニットテストを作成。外部依存は respx でモック。 |
| III. ユーザー体験の一貫性 | PASS | CLI の `--agent-url` を廃止しサービスディスカバリに一本化。エラーメッセージはエージェント名を含め具体的に。日本語テキスト。 |
| IV. パフォーマンス要件 | PASS | 2エージェントへの並行リクエスト（asyncio.gather）により総所要時間は増加しない。プログレス表示は既存の rich.status を継続使用。 |

## Project Structure

### Documentation (this feature)

```text
specs/002-multi-agent-a2a/
├── plan.md              # This file
├── research.md          # Phase 0 output
├── data-model.md        # Phase 1 output
├── quickstart.md        # Phase 1 output
├── contracts/           # Phase 1 output
│   ├── cli.md
│   └── a2a-messages.md
└── tasks.md             # Phase 2 output (/speckit.tasks command)
```

### Source Code (repository root)

```text
src/reporter/
├── __init__.py
├── __main__.py
├── cli.py                   # CLI 定義（--agent-url 廃止、自動発見に変更）
├── config.py                # 設定管理（agent_url 廃止）
├── discovery.py             # サービスディスカバリ（Agent Card 取得・役割識別を追加）
├── reconciler.py            # OCID 突合ロジック（変更なし）
├── analyzer.py              # 異常検知・集計（変更なし）
├── models/
│   ├── __init__.py
│   ├── resource.py          # OciResource（変更なし）
│   ├── cost.py              # CostEntry（変更なし）
│   └── report.py            # HealthCheckReport（警告バナー対応を追加）
├── agents/
│   ├── __init__.py
│   ├── base.py              # A2A 共通クライアント基底クラス（新規）
│   ├── cost_analyzer.py     # cost-analyzer クライアント（base.py から継承にリファクタ）
│   └── resource_scanner.py  # resource-scanner クライアント（新規）
└── report/
    ├── __init__.py
    ├── generator.py         # レポート生成（警告バナー対応を追加）
    └── templates/
        └── healthcheck.md.j2  # テンプレート（警告バナー・欠落セクション対応を追加）

tests/
├── unit/
│   ├── test_base_client.py       # 基底クライアントのテスト
│   ├── test_cost_analyzer.py     # cost-analyzer クライアントのテスト（既存を拡張）
│   ├── test_resource_scanner.py  # resource-scanner クライアントのテスト（新規）
│   ├── test_discovery.py         # サービスディスカバリのテスト（既存を拡張）
│   └── test_report_generator.py  # 部分レポート生成のテスト
├── integration/
│   └── test_multi_agent_flow.py  # マルチエージェント統合テスト
└── contract/
    └── test_a2a_contracts.py     # A2A メッセージコントラクトのテスト
```

**Structure Decision**: 既存の 001 プロジェクト構造を維持し、`agents/base.py`（共通 A2A クライアント）と `agents/resource_scanner.py`（resource-scanner クライアント）を追加。既存の `cost_analyzer.py` は基底クラスからの継承にリファクタ。

## Complexity Tracking

> 違反なし — 追加の正当化は不要
