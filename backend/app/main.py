"""FastAPI application entry point."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, history, interview, meta
from app.core.config import get_settings
from app.db.session import init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

settings = get_settings()

PLACEHOLDER_SECRET = "change-this-to-a-long-random-string"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.secret_key == PLACEHOLDER_SECRET:
        if settings.app_env.lower() == "production":
            raise RuntimeError("SECRET_KEY is still the placeholder. Set a real key before running in production.")
        logger.warning(
            "SECRET_KEY is still the placeholder, so anyone could forge login tokens. "
            'Generate one with: python -c "import secrets; print(secrets.token_hex(32))"'
        )
    init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.5.0",
    description=(
        "Interview preparation API. Phase 5: login, saved history and progress. "
        "Uses a pretrained model. No fine-tuned model or RAG yet."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router)
app.include_router(auth.router)
app.include_router(interview.router)
app.include_router(history.router)