# Research: OCI ヘルスチェックレポート

**Date**: 2026-03-18
**Feature Branch**: `001-oci-healthcheck-report`

## 1. A2A プロトコル（Agent-to-Agent）

### Decision: A2A SDK (`a2a-sdk`) を使用して外部エージェントと通信する

**Rationale**:
- A2A は Google 発のオープンプロトコル（Linux Foundation 管理、v0.3.x）で、エージェント間通信の標準規格
- JSON-RPC 2.0 over HTTP ベースで、Kubernetes 環境との親和性が高い
- Python SDK が PyPI で公開済み（`a2a-sdk`）、httpx ベースの非同期クライアントを提供

**Alternatives considered**:
- 直接 REST API 呼び出し: A2A の標準化された発見・通信パターンを利用できない
- gRPC: A2A SDK が HTTP バインディングを提供しており、追加の複雑さが不要
- MCP (Model Context Protocol): エージェント間通信ではなくツール・コンテキスト提供向け。用途が異なる

### A2A コアコンセプト

| 概念 | 説明 |
|------|------|
| Agent Card | エージェントのメタデータ（名前、URL、スキル、認証）。`/.well-known/agent-card.json` で公開 |
| Task | 作業単位。状態: WORKING → COMPLETED / FAILED / CANCELED / REJECTED |
| Message | クライアント⇔エージェント間の通信ターン。role: user / agent |
| Artifact | タスクの出力物。TextPart / FilePart / DataPart で構成 |
| Part | コンテンツ単位。TextPart（テキスト）、DataPart（JSON構造化データ）、FilePart（ファイル参照） |

### A2A クライアント実装パターン

```python
from a2a.client import A2ACardResolver, A2AClient
from a2a.protocol import SendMessageRequest, MessageSendParams
from uuid import uuid4
import httpx

async with httpx.AsyncClient() as httpx_client:
    # 1. Agent Card 取得
    resolver = A2ACardResolver(httpx_client=httpx_client, base_url=base_url)
    agent_card = await resolver.resolve()

    # 2. クライアント生成
    client = A2AClient(httpx_client=httpx_client, agent_card=agent_card)

    # 3. メッセージ送信
    request = SendMessageRequest(
        id=str(uuid4()),
        params=MessageSendParams(message={
            'role': 'user',
            'parts': [{'kind': 'text', 'text': '...'}],
            'messageId': uuid4().hex,
        })
    )
    response = await client.send_message(request)
```

### Kubernetes 上のディスカバリ

- 内部 DNS: `http://cost-analyzer.{namespace}.svc.cluster.local/.well-known/agent-card.json`
- 設定で base_url を注入（環境変数 or ConfigMap）

---

## 2. 実装言語・ツールチェイン

### Decision: Python 3.11+ / uv / pyproject.toml

**Rationale**:
- ユーザー指定: Python
- `uv` は高速な依存管理ツール（PEP 621 準拠、lockfile対応）
- `pyproject.toml` で依存・ビルド・ツール設定を一元管理

**Alternatives considered**:
- Poetry: 成熟しているが独自形式の lock ファイル。`uv` の方が標準準拠
- pip + requirements.txt: lockfile がなく再現性に課題

---

## 3. 非同期アーキテクチャ

### Decision: async ベース（I/O 部分）、CLI エントリポイントのみ sync

**Rationale**:
- A2A 通信は HTTP ベースで I/O バウンド
- リソース取得とコスト取得を `asyncio.gather()` で並行実行可能
- httpx.AsyncClient が A2A SDK のデフォルト

**パターン**:
```
CLI (sync) → asyncio.run() → gather(fetch_resources, fetch_costs) → reconcile (sync) → generate_report (sync)
```

---

## 4. OCI データ構造

### リソース情報（外部エージェント経由で取得）

| フィールド | 説明 |
|------------|------|
| `identifier` (OCID) | 一意識別子（結合キー） |
| `display_name` | 表示名 |
| `resource_type` | 種別（Instance, Vcn, AutonomousDatabase 等） |
| `compartment_id` | コンパートメント OCID |
| `lifecycle_state` | 状態（RUNNING, STOPPED, TERMINATED 等） |
| `time_created` | 作成日時 |
| `defined_tags` / `freeform_tags` | タグ情報 |

### コスト情報（外部エージェント経由で取得）

| フィールド | 説明 |
|------------|------|
| `resource_id` | リソースの OCID（結合キー） |
| `service` | サービス名（COMPUTE, DATABASE 等） |
| `resource_name` | リソース名 |
| `computed_amount` | コスト金額 |
| `currency` | 通貨コード |
| `time_usage_started` / `time_usage_ended` | 使用期間 |
| `unit` | 単位（OCPU_HOURS, GB_HOURS 等） |
| `compartment_id` | コンパートメント OCID |
| `sku_name` | SKU 名 |

### OCID による結合

- **主キー**: Resource の `identifier` ⇔ Cost の `resource_id`
- **注意**: 一部のコスト行は `resource_id` が空（サービスレベル集計）
- **削除済みリソース**: コストに OCID は残るが Resource Search には出ない → 「リソース情報なし」として表示

---

## 5. 外部エージェント構成

### Decision: cost-analyzer サービス（A2A 対応、Kubernetes 上で稼働中）を利用

**Rationale**:
- ユーザーから提供された情報: `cost-analyzer` が A2A 機能を持って Kubernetes 上で動作中
- MVP ではこのエージェントにリソース情報とコスト情報の両方の取得を委譲する
- 将来的にエージェントが分離される可能性があるが、MVP では単一エージェントで対応

---

## 6. CLI フレームワーク

### Decision: typer を使用

**Rationale**:
- click ベースで型ヒントから CLI を自動生成
- 最小限のボイラープレートで CLI を構築可能
- rich との統合でターミナル出力が充実

**Alternatives considered**:
- argparse: 標準ライブラリだがボイラープレートが多い
- click: typer の基盤。typer の方が簡潔

---

## 7. レポート生成

### Decision: Jinja2 テンプレート → Markdown 出力

**Rationale**:
- テンプレートとロジックの分離により保守性が高い
- Markdown は後から HTML/PDF に変換可能
- 仕様要件: 「ユーザーが容易に読める構造化テキスト形式」に合致

**Alternatives considered**:
- f-string 直接: テンプレートが複雑化すると保守困難
- rich Table: ターミナル表示には良いがファイル出力には不向き

---

## 8. テスト戦略

### Decision: pytest + pytest-asyncio + respx

**Rationale**:
- pytest: Python のデファクト標準テストフレームワーク
- pytest-asyncio: async テスト対応
- respx: httpx のモックライブラリ（A2A 通信テストに使用）

**テスト構成**:
- `unit/`: 各モジュールの単体テスト（reconciler、report 生成等）
- `integration/`: A2A クライアントの結合テスト（モックサーバー使用）
- `contract/`: A2A レスポンス形式の契約テスト
