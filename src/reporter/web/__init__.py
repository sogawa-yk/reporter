"""Web チャットインターフェース."""

import logging
import os

import uvicorn

from reporter.web.app import create_app

__all__ = ["create_app"]


def main() -> None:
    """Web サーバーを起動する."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    host = os.environ.get("WEB_LISTEN_HOST", "0.0.0.0")
    port = int(os.environ.get("WEB_LISTEN_PORT", "8000"))
    app = create_app()
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    main()
