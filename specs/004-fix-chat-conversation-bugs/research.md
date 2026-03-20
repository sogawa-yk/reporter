# Research: チャット会話バグ修正

**Date**: 2026-03-20 | **Feature**: 004-fix-chat-conversation-bugs

## R-001: OCI GenAI SDK Cohere メッセージクラス

**Decision**: `CohereMessage` 基底クラスの代わりに `CohereUserMessage` / `CohereChatBotMessage` を使用する

**Rationale**:
- OCI GenAI SDK の `CohereMessage` は基底クラスであり、`message` プロパティがSDKスキーマに含まれていない
- `CohereUserMessage` は `role="USER"` を暗黙的に設定し、`message` をスキーマプロパティとして定義
- `CohereChatBotMessage` は `role="CHATBOT"` を暗黙的に設定し、同様に `message` を定義
- コンストラクタに `message=` キーワード引数を渡すことで、`role` の手動設定も不要になる

**Alternatives considered**:
- `CohereMessage` に `__setattr__` でプロパティを動的追加 → SDKシリアライズに依存するため不安定
- API リクエストを直接 dict で構築 → SDK のバリデーション機能が失われる

**Source**: テストレポート BUG-001 分析、OCI SDK ソースコード確認

## R-002: DOMPurify のバンドル方法

**Decision**: DOMPurify の minified ビルド（purify.min.js）をローカルバンドルとして `static/vendor/` に配置する

**Rationale**:
- 既存の Alpine.js / marked.js と同じローカルバンドル方式で一貫性を保つ
- CDN 依存を排除し、オフライン環境やネットワーク制限下でも動作を保証
- DOMPurify はデフォルト設定で十分なセキュリティを提供（`<script>`, イベントハンドラ, `javascript:` URI を除去）

**Alternatives considered**:
- CDN から読み込み → ネットワーク依存、既存パターンと不一致
- marked.js の `sanitize` オプション → 非推奨・削除済み
- 独自サニタイズ実装 → セキュリティリスクが高い、専門ライブラリの方が信頼性が高い

## R-003: DOMPurify 設定

**Decision**: DOMPurify のデフォルト設定を使用する（カスタム ALLOWED_TAGS 不要）

**Rationale**:
- DOMPurify のデフォルトは安全なHTMLタグ（`<p>`, `<h1>`-`<h6>`, `<ul>`, `<ol>`, `<li>`, `<a>`, `<code>`, `<pre>`, `<table>` 等）を許可する
- Markdown から生成される HTML 要素はすべてデフォルトの許可リストに含まれる
- `<script>`, `<iframe>`, `<object>` およびイベントハンドラ属性はデフォルトで除去される
- カスタム設定は制限しすぎるリスクがあり、デフォルトが最適なバランスを提供する
