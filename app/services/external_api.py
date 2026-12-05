"""HTTP client for the public JSONPlaceholder API."""

import logging

import httpx
from pydantic import TypeAdapter, ValidationError

from app.schemas import ExternalPost

logger = logging.getLogger(__name__)
_POST_LIST_ADAPTER = TypeAdapter(list[ExternalPost])


class ExternalAPIError(Exception):
    """Raised when the upstream API cannot provide valid post data."""


class PublicPostsClient:
    def __init__(
        self,
        base_url: str = "https://jsonplaceholder.typicode.com",
        timeout_seconds: float = 10.0,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._owns_client = http_client is None
        self._client = http_client or httpx.Client(
            base_url=base_url.rstrip("/"),
            timeout=timeout_seconds,
            headers={"Accept": "application/json"},
        )

    def fetch_posts(self) -> list[ExternalPost]:
        """Fetch posts and validate the complete upstream payload."""
        try:
            response = self._client.get("/posts")
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            logger.warning("Upstream API returned HTTP %s", exc.response.status_code)
            raise ExternalAPIError("The upstream API returned an unsuccessful status") from exc
        except httpx.RequestError as exc:
            logger.exception("Could not connect to the upstream API")
            raise ExternalAPIError("Could not connect to the upstream API") from exc

        try:
            payload = response.json()
        except ValueError as exc:
            logger.warning("Upstream API response was not valid JSON")
            raise ExternalAPIError("The upstream API returned invalid JSON") from exc

        try:
            posts = _POST_LIST_ADAPTER.validate_python(payload)
        except ValidationError as exc:
            logger.warning("Upstream API response failed schema validation: %s", exc)
            raise ExternalAPIError("The upstream API returned data in an unexpected format") from exc

        logger.info("Validated %d posts received from upstream API", len(posts))
        return posts

    def close(self) -> None:
        if self._owns_client:
            self._client.close()
