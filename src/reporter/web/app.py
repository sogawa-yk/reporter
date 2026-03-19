"""FastAPI アプリケーション定義."""

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from reporter.web.db import ChatDB

logger = logging.getLogger(__name__)

STATIC_DIR = Path(__file__).parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """アプリケーションライフサイクル管理."""
    db = ChatDB()
    await db.initialize()
    app.state.db = db
    logger.info("reporter-web を起動しました")
    yield
    logger.info("reporter-web を停止しました")


def create_app() -> FastAPI:
    """FastAPI アプリケーションを作成する."""
    app = FastAPI(
        title="Reporter Web Chat",
        description="OCI ヘルスチェックレポート チャットインターフェース",
        version="0.1.0",
        lifespan=lifespan,
    )

    from reporter.web.routes import router
    from reporter.web.ws import ws_router

    app.include_router(router, prefix="/api")
    app.include_router(ws_router)

    app.mount("/", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")

    return app
