"""Tests for the semantic product search service."""

import pytest

# scikit-learn is an optional extra (``pip install -e .[extras]``).
pytest.importorskip("sklearn", reason="extras not installed")

from app.services.semantic_search import SemanticSearch  # noqa: E402


@pytest.fixture
def products() -> list[dict]:
    return [
        {
            "id": "prod-1",
            "title": "Organic Cotton T-Shirt",
            "description": "Soft white cotton t-shirt for everyday wear.",
        },
        {
            "id": "prod-2",
            "title": "Leather Chelsea Boots",
            "description": "Brown leather ankle boots with elastic side panels.",
        },
        {
            "id": "prod-3",
            "title": "Silk Evening Dress",
            "description": "Navy blue silk dress for formal occasions.",
        },
    ]


def test_search_returns_relevant_top_result(products: list[dict]) -> None:
    search = SemanticSearch()
    search.index(products)

    results = search.search("cotton t-shirt", top_k=5)

    assert len(results) == 3
    assert results[0]["id"] == "prod-1"
    assert 0.0 <= results[0]["score"] <= 1.0
    assert results[0]["score"] > 0.0
    # scores are sorted descending
    assert all(results[i]["score"] >= results[i + 1]["score"] for i in range(len(results) - 1))


def test_search_returns_id_and_score_only(products: list[dict]) -> None:
    search = SemanticSearch()
    search.index(products)
    results = search.search("leather boots", top_k=1)
    assert len(results) == 1
    assert set(results[0].keys()) == {"id", "score"}
    assert results[0]["id"] == "prod-2"
