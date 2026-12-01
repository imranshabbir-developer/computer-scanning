from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from ddp.api.middleware import SecurityHeadersMiddleware
from ddp.api.routes import dashboard, findings, health, scans, sources
from ddp.core.config import settings
from ddp.core.logging import get_logger, setup_logging
from ddp.storage.database import init_db

setup_logging(settings.log_level)
logger = get_logger(__name__)

DASHBOARD_DIR = Path(__file__).resolve().parents[3] / "apps" / "dashboard"

_docs = "/docs" if settings.is_development else None
_redoc = "/redoc" if settings.is_development else None
_openapi = "/openapi.json" if settings.is_development else None

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url=_docs,
    redoc_url=_redoc,
    openapi_url=_openapi,
)
app.add_middleware(SecurityHeadersMiddleware)
app.include_router(health.router)
app.include_router(sources.router)
app.include_router(scans.router)
app.include_router(findings.router)
app.include_router(dashboard.router)

if DASHBOARD_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(DASHBOARD_DIR / "static")), name="static")
    templates = Jinja2Templates(directory=str(DASHBOARD_DIR / "templates"))
else:
    templates = None


@app.on_event("startup")
def on_startup() -> None:
    settings.temp_path.mkdir(parents=True, exist_ok=True)
    init_db()
    if not settings.ddp_secret_key and not settings.is_development:
        logger.warning("DDP_SECRET_KEY is unset outside development")


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    # Keep useful validation messages; never include body dumps with secrets.
    return JSONResponse(status_code=422, content={"detail": "Invalid request"})


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    if templates is None:
        return HTMLResponse("<h1>DDP API running</h1><p>Dashboard templates missing.</p>")
    return templates.TemplateResponse(
        "index.html",
        {"request": request, "app_name": settings.app_name},
    )


def run() -> None:
    import uvicorn

    uvicorn.run(
        "ddp.api.app:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.app_env == "development",
    )


if __name__ == "__main__":
    run()
