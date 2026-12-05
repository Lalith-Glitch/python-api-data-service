from app.services.external_api import ExternalAPIError

from tests.conftest import FakePostsClient, make_test_client


def test_health_endpoint(test_client):
    response = test_client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}


def test_sync_then_list_and_get_posts(test_client):
    sync_response = test_client.post("/sync")
    assert sync_response.status_code == 200
    assert sync_response.json()["fetched"] == 2
    assert sync_response.json()["created"] == 2
    assert sync_response.json()["updated"] == 0

    list_response = test_client.get("/posts")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 2
    assert list_response.json()[0]["title"] == "Hello World"
    assert list_response.json()[0]["word_count"] == 4

    detail_response = test_client.get("/posts/1")
    assert detail_response.status_code == 200
    assert detail_response.json()["id"] == 1


def test_sync_is_idempotent_for_existing_posts(test_client):
    first = test_client.post("/sync").json()
    second = test_client.post("/sync").json()

    assert first["created"] == 2
    assert second["created"] == 0
    assert second["updated"] == 2


def test_missing_post_returns_404(test_client):
    response = test_client.get("/posts/999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Post not found"


def test_sync_returns_502_when_upstream_fails(tmp_path):
    client = make_test_client(
        tmp_path / "upstream-error.db",
        api_client=FakePostsClient(error=ExternalAPIError("upstream offline")),
    )
    with client:
        response = client.post("/sync")

    assert response.status_code == 502
    assert "upstream API" in response.json()["detail"]


def test_posts_pagination(test_client):
    test_client.post("/sync")

    response = test_client.get("/posts?limit=1&offset=1")

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == 2
