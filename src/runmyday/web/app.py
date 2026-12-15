import logging
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from runmyday.clock import Clock
from runmyday.config import Settings
from runmyday.service import generate_briefing

logger = logging.getLogger(__name__)
STATIC = Path(__file__).resolve().parent / "static"


def create_app(settings: Settings | None = None, clock: Clock | None = None) -> FastAPI:
    active = settings or Settings()
    app = FastAPI(title="Run my day", description="A read-only morning briefing.")
    app.state.settings = active
    app.state.clock = clock

    @app.get("/api/health")
    def health() -> dict:
        return {"status": "ok", "sample_data": active.uses_sample_data()}

    @app.get("/api/briefing")
    def briefing() -> JSONResponse:
        try:
            body = generate_briefing(active, clock=clock)
        except Exception:
            logger.exception("Briefing failed")
            raise HTTPException(
                status_code=500, detail="The briefing could not be prepared."
            ) from None
        return JSONResponse(
            body.model_dump(mode="json"),
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")
    return app
