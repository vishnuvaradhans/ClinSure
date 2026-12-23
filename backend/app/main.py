import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.body_limit import RequestBodyLimitMiddleware

from app.config.settings import CORS_ORIGINS, PROJECT_VERSION
from app.config.image_quality import MAX_REQUEST_BYTES
from app.routes.api import router
from app.routes.voice import router as voice_router
from app.routes.cases import router as cases_router
from app.services.case_store import StoreError, initialize
from app.services.demo_seed import seed_demo


@asynccontextmanager
async def lifespan(app):
    try:
        initialize()
        if os.getenv("CLINSURE_SEED_DEMO", "true").lower() == "true":
            seed_demo()
    except StoreError:
        logging.getLogger(__name__).warning("Demo database unavailable; screening remains available without persistence.")
    yield


app = FastAPI(title="ClinSure", version=PROJECT_VERSION, lifespan=lifespan, description="Phase 8 integrated prototype: reviewed voice input and read-aloud around the existing deterministic safety pipeline, local audit and mock follow-up. Not clinically validated; no diagnosis or production healthcare compliance.")
app.add_middleware(RequestBodyLimitMiddleware, max_body_size=MAX_REQUEST_BYTES)
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type"],
)
app.include_router(router)
app.include_router(cases_router)
app.include_router(voice_router)


@app.exception_handler(StoreError)
async def storage_error(request: Request, exc: StoreError):
    return JSONResponse(status_code=exc.status, content={"detail": {"code": exc.code}})


@app.middleware("http")
async def no_store(request: Request, call_next):
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/", tags=["Infrastructure"])
def project_info() -> dict[str, str]:
    return {"name": "ClinSure", "status": "running", "version": PROJECT_VERSION}


@app.exception_handler(Exception)
async def unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logging.getLogger(__name__).error("Unhandled API error: %s", type(exc).__name__)
    return JSONResponse(status_code=500, content={"detail": "An unexpected server error occurred."})
