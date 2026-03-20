# Tasks: チャット会話バグ修正

**Input**: Design documents from `/specs/004-fix-chat-conversation-bugs/`
**Prerequisites**: plan.md (required), spec.md (required), research.md, data-model.md

**Tests**: Constitution（II. テスト基準）によりユニットテスト必須。修正箇所に対するテストを含む。

**Organization**: Tasks are grouped by user story to enable independent implementation and testing of each story.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: Which user story this task belongs to (e.g., US1, US2)
- Include exact file paths in descriptions

---

## Phase 1: Setup

**Purpose**: 修正に必要な準備（依存ライブラリの追加）

- [x] T001 DOMPurify の minified ビルドをダウンロードして src/reporter/web/static/vendor/purify.min.js に配置

---

## Phase 2: User Story 1 - 連続会話の実現 (Priority: P1) MVP

**Goal**: 同一会話で2件目以降のメッセージ送信時にも正常な応答が返るようにする（BUG-001 修正）

**Independent Test**: 同一会話内で3件以上のメッセージを送受信し、すべて正常な応答が返ることを確認

### テスト（US1）

- [x] T002 [US1] `_build_cohere_params` が `CohereUserMessage` / `CohereChatBotMessage` を返すことを検証するユニットテストを追加 in tests/unit/test_llm_client.py
- [x] T003 [US1] 空メッセージを含む会話履歴が正しくスキップされることを検証するユニットテストを追加 in tests/unit/test_llm_client.py

### 実装（US1）

- [x] T004 [US1] `_build_cohere_params` メソッドで `CohereMessage()` を `CohereUserMessage()` / `CohereChatBotMessage()` に変更 in src/reporter/web/llm_client.py
- [x] T005 [US1] ユニットテスト実行（T002, T003）で修正を検証
- [x] T006 [US1] ローカルサーバーを起動し、Playwright で連続会話テスト（テストレポートシナリオ1: 一般挨拶・基本会話 4ラリー）を実行して合格を確認
- [x] T007 [US1] Playwright でテストレポートシナリオ2（レポート生成・フォローアップ 4ラリー）を実行して合格を確認

**Checkpoint**: 同一会話で連続会話が動作し、シナリオ1・2がすべて合格

---

## Phase 3: User Story 2 - LLM応答のHTMLサニタイズ (Priority: P2)

**Goal**: アシスタント応答のHTML描画時にXSS攻撃を防止する（BUG-002 修正）

**Independent Test**: スクリプトタグやイベントハンドラを含む応答が安全にレンダリングされることを確認

### 実装（US2）

- [x] T008 [P] [US2] index.html に DOMPurify スクリプトタグ（`<script src="/static/vendor/purify.min.js" defer></script>`）を追加 in src/reporter/web/static/index.html
- [x] T009 [P] [US2] `renderMarkdown` 関数に `DOMPurify.sanitize()` 呼び出しを追加 in src/reporter/web/static/chat.js
- [x] T010 [US2] Playwright でテストレポートシナリオ3（エッジケース・セキュリティ 5ラリー）を実行して合格を確認

**Checkpoint**: XSSスクリプトが除去され、正規Markdownは正常にレンダリングされる

---

## Phase 4: 統合検証・回帰テスト

**Purpose**: 全シナリオの統合検証と回帰テスト

- [x] T011 テストレポート全シナリオ（13ラリー）を一括再実行し、全合格を確認
- [x] T012 テスト結果に基づき docs/chat-test-report.md を更新（修正後の結果を反映）

---

## Dependencies & Execution Order

### Phase Dependencies

- **Phase 1 (Setup)**: 依存なし — 即時開始可能
- **Phase 2 (US1)**: T001 に依存しない（BUG-001 修正は DOMPurify 不要）— Phase 1 と並行可能
- **Phase 3 (US2)**: T001 完了が必要（DOMPurify ライブラリ配置後）
- **Phase 4 (統合検証)**: Phase 2 + Phase 3 完了後

### User Story Dependencies

- **User Story 1 (P1)**: 独立して実装・テスト可能。他のストーリーへの依存なし
- **User Story 2 (P2)**: T001（DOMPurify 配置）に依存。US1 とは独立

### Within Each User Story

- US1: テスト作成（T002-T003）→ 実装（T004）→ テスト実行（T005）→ E2E検証（T006-T007）
- US2: ライブラリ配置（T001）→ 実装（T008-T009、並行可能）→ E2E検証（T010）

### Parallel Opportunities

- T001 と T002-T003 は並行実行可能（異なるファイル）
- T008 と T009 は並行実行可能（異なるファイル）

---

## Parallel Example: Phase 1 + US1 テスト

```bash
# Phase 1 と US1 テスト作成を並行実行:
Task: "DOMPurify を src/reporter/web/static/vendor/purify.min.js に配置"
Task: "ユニットテスト追加 in tests/unit/test_llm_client.py"
```

---

## Implementation Strategy

### 修正・テストループ

1. Phase 1 + Phase 2 テスト作成（並行）
2. Phase 2 実装（T004）→ テスト実行（T005）→ 失敗あれば修正
3. Phase 2 E2E検証（T006-T007）→ 失敗あれば修正に戻る
4. Phase 3 実装（T008-T009）→ E2E検証（T010）→ 失敗あれば修正に戻る
5. Phase 4 統合検証（T011）→ 全合格で完了

### MVP First (User Story 1 Only)

1. T002-T005: BUG-001 修正 + ユニットテスト合格
2. T006-T007: E2Eテスト合格
3. **STOP and VALIDATE**: 連続会話が動作することを確認
4. US2 に進む

---

## Notes

- [P] tasks = different files, no dependencies
- [Story] label maps task to specific user story for traceability
- 修正 → テスト → 失敗あれば修正のループを全シナリオ合格まで繰り返す
- BUG-001（Critical）を先に修正し、BUG-002（Low）は後続で対応
