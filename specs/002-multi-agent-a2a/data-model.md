# Data Model: マルチエージェント A2A 連携

**Date**: 2026-03-19
**Feature Branch**: `002-multi-agent-a2a`

## 変更概要

001 のデータモデルを基盤とし、マルチエージェント連携に必要な変更のみを記述する。
既存エンティティ（OciResource, CostEntry, ReconciliationResult, AnomalyType, ServiceCostSummary）は変更なし。

## 新規・変更エンティティ

### 1. DiscoveredAgent（変更）

既存の `DiscoveredAgent` データクラスに Agent Card から取得した役割情報を追加する。

| フィールド | 型 | 必須 | 説明 | 変更 |
|------------|-----|------|------|------|
| `name` | `str` | Yes | エージェント名 | 既存 |
| `namespace` | `str` | Yes | K8s Namespace | 既存 |
| `url` | `str` | Yes | エージェント URL | 既存 |
| `card_path` | `str` | Yes | Agent Card パス | 既存 |
| `description` | `str` | Yes | 説明 | 既存 |
| `port` | `int` | Yes | ポート番号 | 既存 |
| `role` | `AgentRole \| None` | No | エージェントの役割 | **新規** |
| `skills` | `list[str]` | No | スキル ID 一覧 | **新規** |

---

### 2. AgentRole（新規）

エージェントの役割を表す列挙型。

| 値 | 説明 |
|----|------|
| `RESOURCE_SCANNER` | リソース一覧を取得するエージェント |
| `COST_ANALYZER` | コスト情報を取得するエージェント |

---

### 3. FetchResult（新規）

各エージェントからのデータ取得結果を表す。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `agent_name` | `str` | Yes | エージェント名 |
| `role` | `AgentRole` | Yes | エージェントの役割 |
| `success` | `bool` | Yes | 取得成功/失敗 |
| `error_message` | `str \| None` | No | エラー時のメッセージ |

---

### 4. HealthCheckReport（変更）

警告バナー用のフィールドを追加する。

| フィールド | 型 | 必須 | 説明 | 変更 |
|------------|-----|------|------|------|
| （既存フィールド省略） | | | | 既存 |
| `warnings` | `list[str]` | No | 警告メッセージ一覧（デフォルト: 空リスト） | **新規** |

---

## エンティティ関係図

```
DiscoveredAgent ─→ AgentRole で役割識別
        │
        ├─ role=RESOURCE_SCANNER → ResourceScannerClient → OciResource[]
        │                                                      │
        │                                    OCID で結合 ─→ ReconciliationResult
        │                                                      │
        └─ role=COST_ANALYZER → CostAnalyzerClient → CostEntry[]
                                                           │
                                          FetchResult で取得状況を追跡
                                                           │
                                                     HealthCheckReport
                                                     (warnings[] で欠落を表示)
```

## 役割識別ロジック

```
Agent Card 取得
  ├─ name に "resource-scanner" を含む → RESOURCE_SCANNER
  ├─ name に "cost-analyzer" を含む → COST_ANALYZER
  ├─ skills に "list-resources" がある → RESOURCE_SCANNER
  ├─ skills に "cost-report" がある → COST_ANALYZER
  └─ いずれにも一致しない → role = None（未知、警告ログ出力）
```
