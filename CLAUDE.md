# Language Requirement
**ALL outputs MUST be in Japanese.**

## Active Technologies
- Python 3.11+ + a2a-sdk, httpx, pydantic, typer, jinja2, rich (001-oci-healthcheck-report)
- N/A（ステートレス、レポートは stdout またはファイル出力） (001-oci-healthcheck-report)
- Python 3.11+ + a2a-sdk, httpx, pydantic, pydantic-settings, typer, jinja2, rich (002-multi-agent-a2a)
- Python 3.11+（バックエンド）、HTML/CSS/JavaScript（フロントエンド） + FastAPI, uvicorn, websockets, anthropic（LLM）、既存 reporter モジュール群 (003-web-chat-ui)
- SQLite（会話履歴・レポートスナップショット） (003-web-chat-ui)

## Recent Changes
- 001-oci-healthcheck-report: Added Python 3.11+ + a2a-sdk, httpx, pydantic, typer, jinja2, rich
