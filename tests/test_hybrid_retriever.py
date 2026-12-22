import pytest

from app.rag import hybrid_retriever


@pytest.fixture
def mock_retrievers(monkeypatch):

    semantic_results = [
        {
            "incident_id": "SYN-001",
            "document": "SAP password expired",
            "metadata": {"priority": "High"},
            "distance": 0.2,
        },
        {
            "incident_id": "SYN-002",
            "document": "SAP network failure",
            "metadata": {"priority": "High"},
            "distance": 0.3,
        },
    ]

    keyword_results = [
        {
            "incident_id": "SYN-002",
            "document": "SAP network failure",
            "metadata": {"priority": "High"},
            "bm25_score": 4.5,
        },
        {
            "incident_id": "SYN-003",
            "document": "SAP account locked",
            "metadata": {"priority": "Medium"},
            "bm25_score": 2.1,
        },
    ]

    monkeypatch.setattr(
        hybrid_retriever,
        "retrieve_incidents",
        lambda **kwargs: semantic_results,
    )

    monkeypatch.setattr(
        hybrid_retriever,
        "retrieve_keyword_incidents",
        lambda **kwargs: keyword_results,
    )


def test_hybrid_ranking(mock_retrievers):

    results = hybrid_retriever.retrieve_hybrid_incidents(
        query="SAP network failure",
    )

    assert results[0]["incident_id"] == "SYN-002"


def test_hybrid_deduplication(mock_retrievers):

    results = hybrid_retriever.retrieve_hybrid_incidents(
        query="SAP failure",
    )

    ids = [
        result["incident_id"]
        for result in results
    ]

    assert len(ids) == len(set(ids))
    assert len(ids) == 3


def test_rrf_score(mock_retrievers):

    results = hybrid_retriever.retrieve_hybrid_incidents(
        query="SAP network failure",
        rrf_k=60,
    )

    expected_score = 1 / 62 + 1 / 61

    assert results[0]["rrf_score"] == pytest.approx(
        expected_score
    )


def test_preserve_retrieval_information(mock_retrievers):

    results = hybrid_retriever.retrieve_hybrid_incidents(
        query="SAP network failure",
    )

    first_result = results[0]

    assert first_result["semantic_rank"] == 2
    assert first_result["keyword_rank"] == 1
    assert first_result["distance"] == 0.3
    assert first_result["bm25_score"] == 4.5


def test_hybrid_top_k(mock_retrievers):

    results = hybrid_retriever.retrieve_hybrid_incidents(
        query="SAP failure",
        top_k=1,
    )

    assert len(results) == 1


def test_empty_hybrid_results(monkeypatch):

    monkeypatch.setattr(
        hybrid_retriever,
        "retrieve_incidents",
        lambda **kwargs: [],
    )

    monkeypatch.setattr(
        hybrid_retriever,
        "retrieve_keyword_incidents",
        lambda **kwargs: [],
    )

    results = hybrid_retriever.retrieve_hybrid_incidents(
        query="Printer toner",
    )

    assert results == []


@pytest.mark.parametrize(
    "kwargs",
    [
        {"query": ""},
        {"query": "SAP", "top_k": 0},
        {"query": "SAP", "top_k": 3, "candidate_k": 2},
        {"query": "SAP", "rrf_k": 0},
    ],
)
def test_invalid_hybrid_parameters(kwargs):

    with pytest.raises(ValueError):
        hybrid_retriever.retrieve_hybrid_incidents(
            **kwargs
        )