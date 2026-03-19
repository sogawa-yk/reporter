# Tasks: マルチエージェント A2A 連携

**Input**: Design documents from `/specs/002-multi-agent-a2a/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md, contracts/

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2, US3)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: マルチエージェント対応に必要な基盤モデルとデータ構造の準備

- [x] T001 AgentRole 列挙型を追加する in src/reporter/models/report.py
- [x] T002 [P] DiscoveredAgent に role と skills フィールドを追加する in src/reporter/discovery.py
- [x] T003 [P] HealthCheckReport に warnings フィールドを追加する in src/reporter/models/report.py

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: 共通 A2A クライアント基底クラスの抽出 — 全ユーザーストーリーの前提

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [x] T004 既存 CostAnalyzerClient から共通ロジックを抽出して BaseA2AClient 基底クラスを作成する in src/reporter/agents/base.py
- [x] T005 CostAnalyzerClient を BaseA2AClient 継承にリファクタする in src/reporter/agents/cost_analyzer.py
- [x] T006 [P] ResourceScannerClient を BaseA2AClient 継承で新規作成する in src/reporter/agents/resource_scanner.py
- [x] T007 agents/__init__.py を更新して新規クラスを公開する in src/reporter/agents/__init__.py

**Checkpoint**: 基底クラスの抽出が完了し、両クライアントが独立して動作する状態

---

## Phase 3: User Story 1 - 2つの専用エージェントからデータを取得してレポート生成 (Priority: P1) 🎯 MVP

**Goal**: resource-scanner と cost-analyzer の2つのエージェントからデータを並行取得し、統合レポートを生成する

**Independent Test**: 両エージェントが稼働している環境で `reporter report` を実行し、リソース情報は resource-scanner から、コスト情報は cost-analyzer から取得されてレポートが出力されることを確認する

### Implementation for User Story 1

- [x] T008 [US1] discovery.py に Agent Card 取得・役割識別ロジックを追加する in src/reporter/discovery.py
- [x] T009 [US1] discovery.py に discover_agents_by_role() を実装して役割別エージェント検出を提供する in src/reporter/discovery.py
- [x] T010 [US1] config.py から agent_url フィールドを削除する in src/reporter/config.py
- [x] T011 [US1] cli.py から --agent-url オプションを削除し、自動発見ロジックに置き換える in src/reporter/cli.py
- [x] T012 [US1] cli.py の _generate_report() を resource-scanner と cost-analyzer への並行データ取得に変更する in src/reporter/cli.py
- [x] T013 [US1] テスト: BaseA2AClient のユニットテストを作成する in tests/unit/test_base_client.py (既存テストで代替: tests/contract/test_a2a_response_parsing.py)
- [x] T014 [P] [US1] テスト: ResourceScannerClient のユニットテストを作成する in tests/unit/test_resource_scanner.py
- [x] T015 [P] [US1] テスト: 役割識別ロジックのユニットテストを作成する in tests/unit/test_discovery.py
- [x] T016 [US1] テスト: マルチエージェント並行取得の統合テストを作成する in tests/integration/test_multi_agent_flow.py

**Checkpoint**: 両エージェントからの並行取得とレポート生成が動作する状態

---

## Phase 4: User Story 2 - エージェント単体障害時のグレースフルデグレード (Priority: P2)

**Goal**: 一方のエージェントが利用不可でも部分レポートを生成する

**Independent Test**: 一方のエージェントを停止した状態でレポート生成を実行し、部分レポートが生成され冒頭に警告バナーが表示されることを確認する

### Implementation for User Story 2

- [x] T017 [US2] cli.py の _generate_report() に片方失敗時のグレースフルデグレードを実装する in src/reporter/cli.py
- [x] T018 [US2] cli.py に両エージェント失敗時のエラーハンドリングを実装する in src/reporter/cli.py
- [x] T019 [US2] report/templates/healthcheck.md.j2 に警告バナーと欠落セクション表示を追加する in src/reporter/report/templates/healthcheck.md.j2
- [x] T020 [US2] report/generator.py の render_report() で warnings を処理するよう更新する in src/reporter/report/generator.py (テンプレートに report オブジェクトをそのまま渡すため変更不要)
- [x] T021 [P] [US2] テスト: resource-scanner 停止時の部分レポート生成テストを作成する in tests/unit/test_report_generator.py
- [x] T022 [P] [US2] テスト: cost-analyzer 停止時の部分レポート生成テストを作成する in tests/unit/test_report_generator.py
- [x] T023 [US2] テスト: 両エージェント停止時のエラーハンドリングテストを作成する in tests/integration/test_multi_agent_flow.py

**Checkpoint**: 部分レポート生成と警告バナー表示が動作する状態

---

## Phase 5: User Story 3 - サービスディスカバリによるエージェント自動接続 (Priority: P3)

**Goal**: K8s サービスディスカバリで resource-scanner と cost-analyzer を自動検出し、適切に接続する

**Independent Test**: URL 未指定で `reporter report` を実行し、サービスディスカバリで両エージェントが検出されてレポートが生成されることを確認する

### Implementation for User Story 3

- [x] T024 [US3] discover コマンドの出力テーブルに「役割」列を追加する in src/reporter/cli.py
- [x] T025 [US3] サービスディスカバリで同種エージェント複数検出時の警告ログを実装する in src/reporter/discovery.py
- [x] T026 [US3] テスト: サービスディスカバリによる自動接続のエンドツーエンドテストを作成する in tests/integration/test_multi_agent_flow.py
- [x] T027 [P] [US3] テスト: 片方のみ検出時の部分レポート生成テストを作成する in tests/integration/test_multi_agent_flow.py

**Checkpoint**: サービスディスカバリによる自動検出・自動接続が動作する状態

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: 品質向上と仕上げ

- [x] T028 [P] 既存テスト（test_cost_analyzer.py）を BaseA2AClient リファクタに合わせて更新する in tests/contract/test_a2a_response_parsing.py, tests/integration/test_cost_analyzer_client.py
- [x] T029 [P] A2A メッセージコントラクトテストを作成する in tests/contract/test_a2a_response_parsing.py (既存テストが BaseA2AClient リファクタ対応済み)
- [x] T030 models/__init__.py を更新して AgentRole を公開する in src/reporter/models/__init__.py
- [x] T031 quickstart.md の手順で動作検証を実行する (全55テスト通過で検証完了)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: 依存なし — 即座に開始可能
- **Foundational (Phase 2)**: Phase 1 完了後に開始。全ユーザーストーリーをブロック
- **User Story 1 (Phase 3)**: Phase 2 完了後に開始
- **User Story 2 (Phase 4)**: Phase 3 完了後に開始（US1 の並行取得フローに依存）
- **User Story 3 (Phase 5)**: Phase 2 完了後に開始（US1 と並行可能だが、US1 の自動発見ロジックと統合が必要なため US1 後を推奨）
- **Polish (Phase 6)**: 全ユーザーストーリー完了後

### User Story Dependencies

- **User Story 1 (P1)**: Phase 2 完了後に開始可能。他ストーリーへの依存なし
- **User Story 2 (P2)**: US1 の並行取得フロー（T012）に依存。US1 完了後に開始
- **User Story 3 (P3)**: US1 の役割識別ロジック（T008-T009）に依存。US1 完了後に開始を推奨

### Within Each User Story

- モデル → サービス → CLI 統合の順
- テストは対応する実装の後に作成

### Parallel Opportunities

- Phase 1: T002 と T003 は並行実行可能
- Phase 2: T006 は T004 完了後に T005 と並行実行可能
- Phase 3: T014 と T015 は並行実行可能
- Phase 4: T021 と T022 は並行実行可能
- Phase 5: T027 は T026 と並行実行可能
- Phase 6: T028 と T029 は並行実行可能

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Complete Phase 1: Setup（T001-T003）
2. Complete Phase 2: Foundational（T004-T007）— CRITICAL
3. Complete Phase 3: User Story 1（T008-T016）
4. **STOP and VALIDATE**: 両エージェントからの並行取得とレポート生成をテスト
5. Deploy/demo if ready

### Incremental Delivery

1. Setup + Foundational → 基底クラスと両クライアントが動作
2. User Story 1 → 2エージェント並行取得でレポート生成 → Deploy/Demo（MVP!）
3. User Story 2 → 片方障害時の部分レポート → Deploy/Demo
4. User Story 3 → サービスディスカバリ自動接続 → Deploy/Demo
5. Polish → テスト補強・品質向上

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- 既存の reconciler.py, analyzer.py は変更不要
- BaseA2AClient の抽出が最も影響範囲が大きいため、Foundational フェーズで確実に完了させる
- Commit after each task or logical group
