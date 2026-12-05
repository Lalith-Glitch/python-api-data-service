from app.schemas import ExternalPost
from app.services.transform import transform_post


def test_transform_normalizes_text_and_derives_fields():
    post = ExternalPost(
        id=10,
        userId=3,
        title="  A   sample\n title ",
        body="  This   body\ncontains   five words.  ",
    )

    transformed = transform_post(post)

    assert transformed["title"] == "A sample title"
    assert transformed["body"] == "This body contains five words."
    assert transformed["word_count"] == 5
    assert transformed["summary"] == transformed["body"]
    assert transformed["source"] == "jsonplaceholder"


def test_transform_truncates_long_summary():
    post = ExternalPost(id=11, userId=3, title="Long", body="word " * 100)

    transformed = transform_post(post)

    assert len(transformed["summary"]) <= 160
    assert transformed["summary"].endswith("…")
