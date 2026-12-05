import httpx
import pytest

from app.services.external_api import ExternalAPIError, PublicPostsClient


def test_public_client_fetches_and_validates_posts():
    payload = [{"userId": 4, "id": 12, "title": "API title", "body": "API body"}]
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json=payload)
    )
    http_client = httpx.Client(base_url="https://example.test", transport=transport)
    client = PublicPostsClient(http_client=http_client)

    posts = client.fetch_posts()

    assert len(posts) == 1
    assert posts[0].id == 12
    assert posts[0].user_id == 4
    http_client.close()


def test_public_client_rejects_invalid_payload():
    payload = [{"id": "not-an-integer", "userId": 4, "title": "Title", "body": "Body"}]
    transport = httpx.MockTransport(
        lambda request: httpx.Response(200, json=payload)
    )
    http_client = httpx.Client(base_url="https://example.test", transport=transport)
    client = PublicPostsClient(http_client=http_client)

    with pytest.raises(ExternalAPIError, match="unexpected format"):
        client.fetch_posts()

    http_client.close()


def test_public_client_handles_upstream_http_error():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(503, json={"error": "unavailable"})
    )
    http_client = httpx.Client(base_url="https://example.test", transport=transport)
    client = PublicPostsClient(http_client=http_client)

    with pytest.raises(ExternalAPIError, match="unsuccessful status"):
        client.fetch_posts()

    http_client.close()
