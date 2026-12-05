"""FastAPI application entry point."""

from contextlib import asynccontextmanager
import logging
from typing import AsyncIterator

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import Settings
from app.database import Base, build_engine, build_session_factory, get_db
from app.logging_config import configure_logging
from app.models import PostRecord  # noqa: F401 - ensures model metadata is registered
from app.schemas import HealthResponse, PostResponse, SyncResponse
from app.services.external_api import ExternalAPIError, PublicPostsClient
from app.services.ingestion import list_posts, sync_posts

logger = logging.getLogger(__name__)


def create_app(
    database_url: str | None = None,
    api_client: PublicPostsClient | None = None,
    settings: Settings | None = None,
) -> FastAPI:
    """Application factory; dependencies can be replaced easily in tests."""
    resolved_settings = settings or Settings.from_env()
    configure_logging(resolved_settings.log_level)

    resolved_database_url = database_url or resolved_settings.database_url
    engine = build_engine(resolved_database_url)
    session_factory = build_session_factory(engine)
    resolved_api_client = api_client or PublicPostsClient(
        base_url=resolved_settings.upstream_api_base_url,
        timeout_seconds=resolved_settings.upstream_timeout_seconds,
    )

    @asynccontextmanager
    async def lifespan(application: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(bind=engine)
        logger.info("Database initialized")
        yield
        close = getattr(resolved_api_client, "close", None)
        if callable(close):
            close()
        engine.dispose()
        logger.info("Application resources closed")

    application = FastAPI(
        title="Public Posts Data Service",
        description=(
            "Fetches public posts, validates and normalizes them, stores them in SQLite, "
            "and serves the stored data through a small REST API."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    application.state.engine = engine
    application.state.session_factory = session_factory
    application.state.api_client = resolved_api_client

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    def health_check(db: Session = Depends(get_db)) -> HealthResponse:
        db.execute(text("SELECT 1"))
        return HealthResponse(status="ok", database="connected")

    @application.post("/sync", response_model=SyncResponse, tags=["ingestion"])
    def synchronize_posts(
        request: Request,
        db: Session = Depends(get_db),
    ) -> SyncResponse:
        try:
            result = sync_posts(db, request.app.state.api_client)
        except ExternalAPIError as exc:
            logger.error("Post synchronization failed because of upstream API error: %s", exc)
            raise HTTPException(
                status_code=502,
                detail="Unable to retrieve valid data from the upstream API",
            ) from exc

        return SyncResponse(**result, message="Posts synchronized successfully")

    @application.get("/posts", response_model=list[PostResponse], tags=["posts"])
    def get_posts(
        limit: int = Query(default=50, ge=1, le=200),
        offset: int = Query(default=0, ge=0),
        db: Session = Depends(get_db),
    ) -> list[PostRecord]:
        return list_posts(db, limit=limit, offset=offset)

    @application.get("/posts/{post_id}", response_model=PostResponse, tags=["posts"])
    def get_post(post_id: int, db: Session = Depends(get_db)) -> PostRecord:
        record = db.get(PostRecord, post_id)
        if record is None:
            raise HTTPException(status_code=404, detail="Post not found")
        return record

    @application.exception_handler(SQLAlchemyError)
    async def database_error_handler(_request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.exception("Unhandled database error", exc_info=exc)
        return JSONResponse(
            status_code=500,
            content={"detail": "A database operation failed"},
        )

    return application


app = create_app()
