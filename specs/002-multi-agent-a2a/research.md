# Research: マルチエージェント A2A 連携

**Date**: 2026-03-19
**Feature Branch**: `002-multi-agent-a2a`

## 1. Agent Card による役割識別

**Decision**: Agent Card の `name` フィールドと `skills` 一覧を組み合わせてエージェントの役割を識別する

**Rationale**:
- A2A プロトコルでは Agent Card が標準的なエージェント情報の提供手段
- `name` フィールド（例: `"resource-scanner"`, `"cost-analyzer"`）による名前マッチングが最もシンプル
- `skills` 一覧のスキル ID（例: `"list-resources"`, `"cost-report"`）でフォールバック判定が可能
- Service 名やアノテーションに依存せず、A2A プロトコル自体の情報で完結する

**Alternatives considered**:
- K8s Service 名でのマッチング: 命名規則に依存し、Service 名変更時に破綻する
- K8s アノテーションでの識別: A2A プロトコル外の仕組みに依存する

**識別ロジック**:
1. `name` フィールドに `"resource-scanner"` を含む → リソース取得用
2. `name` フィールドに `"cost-analyzer"` を含む → コスト取得用
3. `skills` に `"list-resources"` スキルがある → リソース取得用
4. `skills` に `"cost-report"` スキルがある → コスト取得用
5. いずれにも一致しない → 未知のエージェントとして警告ログ出力、スキップ

## 2. 共通 A2A クライアントの設計

**Decision**: 既存の `CostAnalyzerClient` から共通ロジックを `BaseA2AClient` に抽出し、各エージェント固有のクライアントを派生クラスとして実装する

**Rationale**:
- `_send_message`, `_send_message_with_retry`, `_extract_data`, `_find_data_part` 等のメソッドはエージェント共通
- 差異はリクエストメッセージのテキストとレスポンスのパースロジックのみ
- DRY 原則に従い、重複コードを排除する

**Alternatives considered**:
- 単一の汎用クライアント: パース処理が複雑になり、単一責任の原則に反する
- 完全に独立した2つのクライアント: 共通コードの重複が大きい

## 3. CLI オプション変更の影響

**Decision**: `--agent-url` / `-a` オプションを廃止し、サービスディスカバリによる自動接続に一本化する

**Rationale**:
- clarify セッションで確定済み: 自動発見・自動接続を基本方針とする
- 既存の `discover` サブコマンドで検出結果を確認可能
- 環境変数 `REPORTER_AGENT_URL` も廃止

**影響範囲**:
- `cli.py`: `--agent-url` オプション削除、`_discover_agent_url()` のロジックを `_discover_agents_by_role()` に置換
- `config.py`: `agent_url` フィールド削除

## 4. 並行データ取得の設計

**Decision**: `asyncio.gather` で両エージェントに同時リクエストし、`return_exceptions=True` で片方のエラーを許容する

**Rationale**:
- 既存コードで既に `asyncio.gather` による並行取得を実装済み
- `return_exceptions=True` により、片方の例外がもう一方をキャンセルしない
- 各結果を個別に検査し、成功したデータのみでレポート生成を進める

**Alternatives considered**:
- 逐次取得: 単純だが総所要時間が倍になる
- `asyncio.TaskGroup`: Python 3.11+ で利用可能だが、1つの例外で全タスクがキャンセルされるため不適切

## 5. 部分レポートの表示設計

**Decision**: レポート冒頭に警告バナーを表示し、欠落セクションは「データ取得不可」と明示して空で残す

**Rationale**:
- clarify セッションで確定済み
- レポートの構造が一貫し、何が欠落しているかが一目でわかる
- Jinja2 テンプレートの条件分岐で実装可能

**HealthCheckReport への影響**:
- `warnings: list[str]` フィールドを追加し、警告メッセージを格納
- テンプレートで `{% if report.warnings %}` で警告バナーを出力
