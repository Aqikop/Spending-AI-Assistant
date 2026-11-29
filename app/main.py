# app/main.py
"""create_app: router, AI error handlers, static mount of frontend/dist."""

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.domain.errors import AIRequiredError, AIUnavailableError, NotFoundError
from app.domain.models import ErrorOut

DIST = Path(__file__).resolve().parents[1] / "frontend" / "dist"


def _error(code: str, exc: Exception, default: str) -> JSONResponse:
    body = ErrorOut(code=code, message=str(exc) or default)  # type: ignore[arg-type]
    return JSONResponse(status_code=503, content=body.model_dump())


def create_app() -> FastAPI:
    app = FastAPI(title="MoMo Spending Assistant")
    app.include_router(router)

    @app.exception_handler(AIUnavailableError)
    async def _ai_unavailable(_: Request, exc: AIUnavailableError) -> JSONResponse:
        return _error("AI_UNAVAILABLE", exc, "AI unavailable, try again")

    @app.exception_handler(AIRequiredError)
    async def _ai_required(_: Request, exc: AIRequiredError) -> JSONResponse:
        return _error("AI_REQUIRED", exc, "AI required for this transaction")

    @app.exception_handler(NotFoundError)
    async def _not_found(_: Request, exc: NotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    # Mounted last: API routes and /docs are matched first.
    if DIST.is_dir():
        app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")
    return app


app = create_app()