from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas import ExternalPost


class FakePostsClient:
    def __init__(self, posts: list[ExternalPost] | None = None, error: Exception | None = None):
        self.posts = posts or [
            ExternalPost(id=1, userId=7, title="  Hello   World ", body="A small test body."),
            ExternalPost(id=2, userId=8, title="Second post", body="Another body for testing."),
        ]
        self.error = error

    def fetch_posts(self) -> list[ExternalPost]:
        if self.error:
            raise self.error
        return self.posts


def make_test_client(database_path, api_client=None) -> TestClient:
    app = create_app(
        database_url=f"sqlite:///{database_path}",
        api_client=api_client or FakePostsClient(),
    )
    return TestClient(app)


@pytest.fixture

def test_client(tmp_path) -> Iterator[TestClient]:
    client = make_test_client(tmp_path / "test.db")
    with client:
        yield client
