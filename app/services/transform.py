"""Pure transformation functions for normalizing incoming post records."""

import re

from app.schemas import ExternalPost

SOURCE_NAME = "jsonplaceholder"
SUMMARY_LENGTH = 160


def normalize_whitespace(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def transform_post(post: ExternalPost) -> dict:
    """Normalize text and derive summary and word-count fields."""
    title = normalize_whitespace(post.title)
    body = normalize_whitespace(post.body)
    summary = body if len(body) <= SUMMARY_LENGTH else body[: SUMMARY_LENGTH - 1].rstrip() + "…"

    return {
        "id": post.id,
        "user_id": post.user_id,
        "title": title,
        "body": body,
        "summary": summary,
        "word_count": len(body.split()),
        "source": SOURCE_NAME,
    }
