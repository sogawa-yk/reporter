# Tasks: OCI ヘルスチェックレポート

**Input**: Design documents from `/specs/001-oci-healthcheck-report/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Tests**: Constitution（テスト基準 Section II）により、ユニットテスト・結合テストを含む。

**Organization**: タスクはユーザーストーリーごとにグループ化。各ストーリーは独立して実装・テスト可能。

## Format: `[ID] [P?] [Story] Description`

- **[P]**: 並列実行可能（異なるファイル、依存なし）
- **[Story]**: 所属ユーザーストーリー（US1, US2, US3）
- ファイルパスは実装計画に基づく絶対パス

---

## Phase 1: Setup（プロジェクト初期化）

**Purpose**: プロジェクト構造の作成と依存関係の設定

- [x] T001 pyproject.toml を作成し、プロジェクトメタデータと依存関係（a2a-sdk, httpx, pydantic, pydantic-settings, typer, jinja2, rich）および開発用依存（pytest, pytest-asyncio, respx, pytest-cov, ruff, mypy）を定義する in pyproject.toml
- [x] T002 src/reporter/ ディレクトリ構造を作成し、__init__.py と __main__.py を配置する in src/reporter/__init__.py, src/reporter/__main__.py
- [x] T003 [P] ruff と mypy の設定を pyproject.toml に追加する in pyproject.toml
- [x] T004 [P] tests/ ディレクトリ構造（unit/, integration/, contract/）と conftest.py を作成する in tests/conftest.py

---

## Phase 2: Foundational（基盤構築）

**Purpose**: 全ユーザーストーリーが依存する共通基盤。このフェーズ完了前にストーリー実装は開始不可。

**⚠️ CRITICAL**: 全ユーザーストーリーのブロッキング前提条件

- [x] T005 pydantic-settings を使用した設定管理クラス（ReporterConfig: agent_url, tenant_id, period_days, log_level）を実装する in src/reporter/config.py
- [x] T006 [P] OciResource Pydantic モデルを data-model.md に基づいて実装する（OCID バリデーション含む） in src/reporter/models/resource.py
- [x] T007 [P] CostEntry Pydantic モデルを data-model.md に基づいて実装する（computed_amount >= 0、期間バリデーション含む） in src/reporter/models/cost.py
- [x] T008 [P] AnomalyType 列挙型を実装する in src/reporter/models/report.py
- [x] T009 A2A クライアントラッパー（CostAnalyzerClient）を実装する: Agent Card 取得、リソース一覧取得メッセージ送信、コスト情報取得メッセージ送信、レスポンスパース（DataPart → OciResource/CostEntry リスト変換）、エラーハンドリング（FAILED/INPUT_REQUIRED/タイムアウト→リトライ1回）を含む in src/reporter/agents/cost_analyzer.py
- [x] T010 [P] A2A レスポンスパースの契約テストを実装する: 正常レスポンス（DataPart）のパース、FAILED 状態のエラー抽出、INPUT_REQUIRED 状態の処理 in tests/contract/test_a2a_response_parsing.py
- [x] T011 [P] A2A クライアント結合テストを respx でモックして実装する: Agent Card 取得、メッセージ送信→レスポンス受信、通信エラー時のリトライとエラーメッセージ in tests/integration/test_cost_analyzer_client.py
- [x] T012 typer を使用した CLI スケルトン（reporter report コマンド）を実装する: --agent-url, --tenant-id, --period-days, --output オプション、環境変数フォールバック、設定バリデーション（必須パラメータ不足時の終了コード2） in src/reporter/cli.py

**Checkpoint**: 基盤完了 — A2A 通信・設定管理・データモデルが利用可能。ユーザーストーリー実装を開始可能。

---

## Phase 3: User Story 1 - リソース・コスト突合レポートの生成 (Priority: P1) 🎯 MVP

**Goal**: OCI リソースとコスト情報を OCID で突合し、統合ヘルスチェックレポートを Markdown 形式で生成する

**Independent Test**: `reporter report` を実行し、出力レポートにリソース情報とコスト情報が突合された状態で含まれていることを確認する

### テスト（User Story 1）

> **先にテストを書き、FAIL を確認してから実装する**

- [x] T013 [P] [US1] reconciler の単体テストを実装する: OCID 一致の突合、コスト情報なしリソースの処理、リソース情報なしコストの処理、空データの処理 in tests/unit/test_reconciler.py
- [x] T014 [P] [US1] レポート生成の単体テストを実装する: Markdown 出力にリソース名・状態・コスト・期間が含まれること、空レポートの正常生成 in tests/unit/test_report_generator.py

### 実装（User Story 1）

- [x] T015 [P] [US1] ReconciliationResult Pydantic モデルを実装する（total_cost 算出ロジック含む） in src/reporter/models/report.py
- [x] T016 [P] [US1] HealthCheckReport Pydantic モデルを実装する（generated_at, tenant_id, period_start, period_end, reconciled_items, unmatched_costs, unmatched_resources, total_cost, currency） in src/reporter/models/report.py
- [x] T017 [US1] OCID 突合ロジック（reconcile 関数）を実装する: リソースリストとコストリストを受け取り、OCID で JOIN し、ReconciliationResult リスト・unmatched_costs・unmatched_resources を返す in src/reporter/reconciler.py
- [x] T018 [US1] Jinja2 レポートテンプレート（ヘッダー、突合結果テーブル、突合不可リソース/コスト一覧）を作成する in src/reporter/report/templates/healthcheck.md.j2
- [x] T019 [US1] レポート生成オーケストレーション（generate_report 関数）を実装する: HealthCheckReport → Jinja2 テンプレート → Markdown 文字列変換 in src/reporter/report/generator.py
- [x] T020 [US1] CLI の report コマンドにメインフローを統合する: A2A でリソース・コスト取得（asyncio.gather で並行）→ reconcile → generate_report → stdout/ファイル出力、rich スピナーでプログレス表示 in src/reporter/cli.py

**Checkpoint**: User Story 1 完了 — `reporter report` で突合レポートが生成可能。MVP として独立動作。

---

## Phase 4: User Story 2 - 異常検知: 停止中なのに課金されているリソース (Priority: P2)

**Goal**: STOPPED 状態かつ課金ありのリソースを自動検出し、レポートの異常セクションに表示する

**Independent Test**: STOPPED × 課金ありのリソースが存在する環境でレポートを生成し、異常として検出・表示されることを確認する

### テスト（User Story 2）

- [x] T021 [P] [US2] 異常検知ロジックの単体テストを実装する: STOPPED+課金あり→STOPPED_BUT_CHARGED、RUNNING+課金あり→異常なし、STOPPED+課金なし→異常なし、全正常時→空リスト in tests/unit/test_analyzer.py

### 実装（User Story 2）

- [x] T022 [US2] 異常検知関数（detect_anomalies）を実装する: ReconciliationResult リストから STOPPED × total_cost > 0 のアイテムを抽出し anomaly フィールドを設定して返す in src/reporter/analyzer.py
- [x] T023 [US2] Jinja2 テンプレートに異常検知セクションを追加する: 異常リソースのテーブル（リソース名、状態、コスト、異常種別）、異常なし時の「異常リソースなし」メッセージ in src/reporter/report/templates/healthcheck.md.j2
- [x] T024 [US2] CLI のメインフローに異常検知を統合する: reconcile 後に detect_anomalies を実行し、結果を HealthCheckReport.anomalies に設定する in src/reporter/cli.py

**Checkpoint**: User Story 2 完了 — 停止中×課金ありリソースが自動検出されレポートに表示。

---

## Phase 5: User Story 3 - コスト上位サービスのリソース一覧表示 (Priority: P3)

**Goal**: コスト降順でサービスを一覧表示し、各サービスに属するリソースの状態と個別コストを表示する

**Independent Test**: 複数サービスにコストが発生している環境でレポートを生成し、コスト降順でサービスとリソース一覧が表示されることを確認する

### テスト（User Story 3）

- [x] T025 [P] [US3] サービス別コスト集計の単体テストを実装する: 複数サービスのコスト降順ソート、サービスごとのリソース一覧、単一サービスのみの場合 in tests/unit/test_analyzer.py

### 実装（User Story 3）

- [x] T026 [P] [US3] ServiceCostSummary Pydantic モデルを実装する in src/reporter/models/report.py
- [x] T027 [US3] サービス別コスト集計関数（aggregate_by_service）を実装する: ReconciliationResult リストをサービスごとにグループ化し、total_cost 降順で ServiceCostSummary リストを返す in src/reporter/analyzer.py
- [x] T028 [US3] Jinja2 テンプレートにコスト上位サービスセクションを追加する: サービス別テーブル（サービス名、合計コスト、配下リソース名・状態・個別コスト） in src/reporter/report/templates/healthcheck.md.j2
- [x] T029 [US3] CLI のメインフローにサービス集計を統合する: reconcile 後に aggregate_by_service を実行し、結果を HealthCheckReport.service_summaries に設定する in src/reporter/cli.py

**Checkpoint**: User Story 3 完了 — コスト上位サービスとリソース構成がレポートに表示。

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 全ストーリーにまたがる改善と品質向上

- [x] T030 [P] エッジケース対応: 対象テナントにリソースが一つも存在しない場合の空レポート生成を検証・実装する in src/reporter/reconciler.py
- [x] T031 [P] エッジケース対応: 外部エージェント通信タイムアウト時のリトライ（1回）とエラーメッセージ（次のアクション指示含む）を検証する in src/reporter/agents/cost_analyzer.py
- [x] T032 models/__init__.py にモジュール公開インターフェース（re-export）を整理する in src/reporter/models/__init__.py
- [x] T033 全モジュールに対して ruff check / ruff format / mypy を実行し、警告ゼロを確認する
- [x] T034 pytest --cov でカバレッジを計測し、新規コード 80% 以上を確認する
- [x] T035 quickstart.md の手順に従ってエンドツーエンドの動作検証を実施する

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 依存なし — 即座に開始可能
- **Foundational (Phase 2)**: Setup 完了が前提 — 全ユーザーストーリーをブロック
- **User Story 1 (Phase 3)**: Foundational 完了が前提 — 他ストーリーに依存しない
- **User Story 2 (Phase 4)**: Foundational 完了が前提 — US1 の reconciler.py を利用するが独立テスト可能
- **User Story 3 (Phase 5)**: Foundational 完了が前提 — US1 の reconciler.py を利用するが独立テスト可能
- **Polish (Phase 6)**: 全ユーザーストーリー完了が前提

### User Story Dependencies

- **US1 (P1)**: Foundational 完了後に開始可能。他ストーリーに依存しない
- **US2 (P2)**: Foundational 完了後に開始可能。US1 の ReconciliationResult モデルと reconciler を使用するが、これらは Foundational 相当のため Phase 3 で先行実装
- **US3 (P3)**: Foundational 完了後に開始可能。US1 と同様の依存関係

### Within Each User Story

- テストを先に書き FAIL を確認
- モデル → ロジック → テンプレート → CLI 統合の順
- ストーリー完了後にチェックポイントで検証

### Parallel Opportunities

**Phase 1 内**: T003, T004 は並列実行可能
**Phase 2 内**: T006, T007, T008 は並列実行可能 / T010, T011 は並列実行可能
**Phase 3 内**: T013, T014 は並列実行可能 / T015, T016 は並列実行可能
**Phase 4-5**: US2 と US3 は US1 完了後に並列実行可能

---

## Parallel Example: User Story 1

```bash
# テストを並列で作成:
Task: "reconciler の単体テスト in tests/unit/test_reconciler.py"         # T013
Task: "レポート生成の単体テスト in tests/unit/test_report_generator.py"   # T014

# モデルを並列で作成:
Task: "ReconciliationResult モデル in src/reporter/models/report.py"     # T015
Task: "HealthCheckReport モデル in src/reporter/models/report.py"        # T016
```

---

## Implementation Strategy

### MVP First（User Story 1 のみ）

1. Phase 1: Setup 完了
2. Phase 2: Foundational 完了（CRITICAL — 全ストーリーをブロック）
3. Phase 3: User Story 1 完了
4. **STOP and VALIDATE**: `reporter report` で突合レポートが正しく生成されることを確認
5. MVP としてデプロイ/デモ可能

### Incremental Delivery

1. Setup + Foundational → 基盤完了
2. User Story 1 → 独立テスト → デプロイ/デモ（**MVP!**）
3. User Story 2 → 独立テスト → デプロイ/デモ（異常検知追加）
4. User Story 3 → 独立テスト → デプロイ/デモ（コスト分析追加）
5. 各ストーリーは前のストーリーを壊さずに価値を追加

---

## Notes

- [P] タスク = 異なるファイル、依存なし
- [Story] ラベルはトレーサビリティのために各タスクをユーザーストーリーに紐づけ
- 各ユーザーストーリーは独立して完了・テスト可能
- テストは先に書いて FAIL を確認してから実装
- 各タスクまたは論理グループごとにコミット
- チェックポイントでストーリーを独立検証
