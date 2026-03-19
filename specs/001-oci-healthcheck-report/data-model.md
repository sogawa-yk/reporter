# Data Model: OCI ヘルスチェックレポート

**Date**: 2026-03-18
**Feature Branch**: `001-oci-healthcheck-report`

## エンティティ一覧

### 1. OciResource（OCI リソース）

外部エージェントから取得する OCI リソース情報。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `ocid` | `str` | Yes | リソースの OCID（主キー・結合キー） |
| `display_name` | `str` | Yes | リソース表示名 |
| `resource_type` | `str` | Yes | リソース種別（Instance, Vcn 等） |
| `service` | `str` | Yes | サービス名（COMPUTE, DATABASE 等） |
| `lifecycle_state` | `str` | Yes | 状態（RUNNING, STOPPED, TERMINATED 等） |
| `compartment_id` | `str` | Yes | 所属コンパートメント OCID |
| `region` | `str \| None` | No | リージョン |
| `time_created` | `datetime \| None` | No | 作成日時 |
| `tags` | `dict[str, str]` | No | フリーフォームタグ（デフォルト: 空dict） |

**バリデーション**:
- `ocid` は `ocid1.` で始まること
- `lifecycle_state` は既知の状態値であること

**既知の lifecycle_state 値**:
`PROVISIONING`, `RUNNING`, `STOPPING`, `STOPPED`, `TERMINATING`, `TERMINATED`, `AVAILABLE`, `INACTIVE`, `CREATING`, `UPDATING`, `DELETING`, `DELETED`, `FAILED`

---

### 2. CostEntry（コスト情報）

外部エージェントから取得するコスト/課金データ。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `resource_id` | `str \| None` | No | リソースの OCID（結合キー、サービスレベル集計では空） |
| `service` | `str` | Yes | サービス名 |
| `resource_name` | `str \| None` | No | リソース名 |
| `computed_amount` | `Decimal` | Yes | コスト金額 |
| `currency` | `str` | Yes | 通貨コード（USD, JPY 等） |
| `time_usage_started` | `datetime` | Yes | 使用期間開始 |
| `time_usage_ended` | `datetime` | Yes | 使用期間終了 |
| `unit` | `str \| None` | No | 単位（OCPU_HOURS 等） |
| `quantity` | `Decimal \| None` | No | 使用量 |
| `compartment_id` | `str \| None` | No | コンパートメント OCID |
| `sku_name` | `str \| None` | No | SKU 名 |

**バリデーション**:
- `computed_amount` は 0 以上であること
- `time_usage_started` < `time_usage_ended` であること

---

### 3. ReconciliationResult（突合結果）

リソースとコストを OCID で突合した結果の1レコード。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `resource` | `OciResource \| None` | No | 突合されたリソース情報（コストのみの場合は None） |
| `costs` | `list[CostEntry]` | Yes | 該当リソースに紐づくコスト一覧 |
| `total_cost` | `Decimal` | Yes | コスト合計額 |
| `currency` | `str` | Yes | 通貨コード |
| `anomaly` | `AnomalyType \| None` | No | 異常検知結果 |

**算出ルール**:
- `total_cost` = `sum(cost.computed_amount for cost in costs)`
- `anomaly` = `STOPPED_BUT_CHARGED` if resource.lifecycle_state == "STOPPED" and total_cost > 0

---

### 4. AnomalyType（異常種別）

列挙型。

| 値 | 説明 |
|----|------|
| `STOPPED_BUT_CHARGED` | 停止中だが課金が発生している |

MVP では上記1種のみ。将来的に拡張可能。

---

### 5. ServiceCostSummary（サービス別コストサマリー）

コスト上位サービスの表示に使用。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `service` | `str` | Yes | サービス名 |
| `total_cost` | `Decimal` | Yes | サービス合計コスト |
| `currency` | `str` | Yes | 通貨コード |
| `resources` | `list[ReconciliationResult]` | Yes | 配下のリソース突合結果一覧 |

**ソート**: `total_cost` 降順

---

### 6. HealthCheckReport（ヘルスチェックレポート）

最終的なレポート出力の全体構造。

| フィールド | 型 | 必須 | 説明 |
|------------|-----|------|------|
| `generated_at` | `datetime` | Yes | レポート生成日時 |
| `tenant_id` | `str` | Yes | 対象テナンシ OCID |
| `period_start` | `datetime` | Yes | 対象期間開始 |
| `period_end` | `datetime` | Yes | 対象期間終了 |
| `reconciled_items` | `list[ReconciliationResult]` | Yes | 突合結果一覧 |
| `anomalies` | `list[ReconciliationResult]` | Yes | 異常検知されたリソース一覧 |
| `service_summaries` | `list[ServiceCostSummary]` | Yes | サービス別コストサマリー（降順） |
| `unmatched_costs` | `list[CostEntry]` | Yes | リソース情報なしのコスト一覧 |
| `unmatched_resources` | `list[OciResource]` | Yes | コスト情報なしのリソース一覧 |
| `total_cost` | `Decimal` | Yes | 全体合計コスト |
| `currency` | `str` | Yes | 通貨コード |

---

## エンティティ関係図

```
OciResource ──┐
              ├─ OCID で結合 ─→ ReconciliationResult ──→ HealthCheckReport
CostEntry ────┘                        │
                                       ├─ anomaly 検出 ─→ anomalies
                                       └─ service 集約 ─→ ServiceCostSummary
```

## 状態遷移

### リソースの lifecycle_state（参考）

```
主要ライフサイクル:
  PROVISIONING → RUNNING → STOPPING → STOPPED → TERMINATING → TERMINATED

その他の状態:
  CREATING → AVAILABLE → UPDATING → DELETING → DELETED
  INACTIVE
  FAILED（任意の段階で発生しうる）
```

### 異常検知ロジック

```
lifecycle_state == "STOPPED" AND total_cost > 0 → STOPPED_BUT_CHARGED
```
