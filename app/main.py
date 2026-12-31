import logging
import time
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes import router
from app.config import Settings
from app.db import build_database, initialize_database
from app.models import Tenant
from app.security import hash_api_key

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("relayops")


def create_app(settings: Settings | None = None) -> FastAPI:
    config = settings or Settings.from_env()
    engine, session_factory = build_database(config.database_url)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        initialize_database(engine)
        if config.bootstrap_api_key:
            session = session_factory()
            try:
                digest = hash_api_key(config.bootstrap_api_key)
                tenant = session.query(Tenant).filter(Tenant.api_key_hash == digest).first()
                if tenant is None:
                    session.add(Tenant(name=config.demo_tenant_name, api_key_hash=digest))
                    session.commit()
            finally:
                session.close()
        yield
        engine.dispose()

    application = FastAPI(
        title="RelayOps API", version="0.1.0",
        description="Tenant-aware event intake, AI-assisted triage, and approval workflows.",
        lifespan=lifespan,
    )
    application.state.settings = config
    application.state.session_factory = session_factory
    application.state.metrics = {"requests": 0, "errors": 0, "duration_ms_total": 0.0}

    @application.middleware("http")
    async def request_context(request: Request, call_next):
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        started = time.perf_counter()
        try:
            response = await call_next(request)
            application.state.metrics["requests"] += 1
            if response.status_code >= 500:
                application.state.metrics["errors"] += 1
            response.headers["X-Request-ID"] = request_id
            return response
        except Exception:
            application.state.metrics["requests"] += 1
            application.state.metrics["errors"] += 1
            logger.exception("request_failed request_id=%s", request_id)
            return JSONResponse(
                status_code=500, content={"detail": "Internal server error", "request_id": request_id},
                headers={"X-Request-ID": request_id},
            )
        finally:
            application.state.metrics["duration_ms_total"] += (
                time.perf_counter() - started
            ) * 1000

    @application.get("/health/live", include_in_schema=False)
    def live():
        return {"status": "ok"}

    @application.get("/health/ready", include_in_schema=False)
    def ready():
        session = session_factory()
        try:
            session.execute(text("SELECT 1"))
            return {"status": "ready", "database": "ok"}
        except Exception:
            return JSONResponse(status_code=503, content={"status": "not_ready"})
        finally:
            session.close()

    @application.get("/metrics", include_in_schema=False, response_class=PlainTextResponse)
    def metrics():
        values = application.state.metrics
        average = values["duration_ms_total"] / values["requests"] if values["requests"] else 0
        return (
            "# HELP relayops_http_requests_total Total HTTP requests handled\n"
            "# TYPE relayops_http_requests_total counter\n"
            f"relayops_http_requests_total {values['requests']}\n"
            "# HELP relayops_http_errors_total HTTP 5xx responses\n"
            "# TYPE relayops_http_errors_total counter\n"
            f"relayops_http_errors_total {values['errors']}\n"
            "# HELP relayops_http_request_duration_ms_avg Average request duration\n"
            "# TYPE relayops_http_request_duration_ms_avg gauge\n"
            f"relayops_http_request_duration_ms_avg {average:.3f}\n"
        )

    application.include_router(router)
    application.mount("/", StaticFiles(directory=Path(__file__).parent / "static", html=True),
                      name="dashboard")
    return application


app = create_app()
