"""Orchestrates API fetching, transformation, and database persistence."""

import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import PostRecord
from app.services.external_api import PublicPostsClient
from app.services.transform import transform_post

logger = logging.getLogger(__name__)


def sync_posts(db: Session, api_client: PublicPostsClient) -> dict[str, int]:
    """Fetch, validate, transform, and upsert all upstream posts."""
    incoming_posts = api_client.fetch_posts()
    created = 0
    updated = 0

    try:
        for incoming in incoming_posts:
            values = transform_post(incoming)
            record = db.get(PostRecord, values["id"])
            values["fetched_at"] = datetime.now(timezone.utc)

            if record is None:
                db.add(PostRecord(**values))
                created += 1
            else:
                for key, value in values.items():
                    setattr(record, key, value)
                updated += 1

        db.commit()
    except SQLAlchemyError:
        db.rollback()
        logger.exception("Database failure while saving the upstream posts")
        raise
    except Exception:
        db.rollback()
        logger.exception("Unexpected failure while transforming or saving posts")
        raise

    result = {"fetched": len(incoming_posts), "created": created, "updated": updated}
    logger.info(
        "Post sync completed: fetched=%d created=%d updated=%d",
        result["fetched"], result["created"], result["updated"],
    )
    return result


def list_posts(db: Session, limit: int = 50, offset: int = 0) -> list[PostRecord]:
    statement = select(PostRecord).order_by(PostRecord.id).offset(offset).limit(limit)
    return list(db.scalars(statement).all())
