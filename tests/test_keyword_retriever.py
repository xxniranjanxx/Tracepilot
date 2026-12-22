import pytest

from app.rag import keyword_retriever


class FakeCollection:

    def count(self):
        return 5

    def get(self, include):
        return {
            "ids": [
                "SYN-001",
                "SYN-002",
                "SYN-003",
                "SYN-004",
                "SYN-005",
            ],
            "documents": [
                "SAP login failed because password expired",
                "API returned HTTP 401 authentication error",
                "API returned HTTP 429 rate limit exceeded",
                "Database connection blocked by firewall",
                "Excel workbook locked by another process",
            ],
            "metadatas": [
                {"priority": "High"},
                {"priority": "High"},
                {"priority": "Medium"},
                {"priority": "High"},
                {"priority": "Low"},
            ],
        }


@pytest.fixture
def mock_collection(monkeypatch):
    collection = FakeCollection()

    monkeypatch.setattr(
        keyword_retriever,
        "get_incident_collection",
        lambda: collection,
    )

    return collection


def test_tokenize():
    result = keyword_retriever.tokenize(
        "API failed: HTTP 429!"
    )

    assert result == [
        "api",
        "failed",
        "http",
        "429",
    ]


def test_keyword_retrieval(mock_collection):
    results = keyword_retriever.retrieve_keyword_incidents(
        query="API HTTP 429",
    )

    assert len(results) > 0
    assert results[0]["incident_id"] == "SYN-003"
    assert results[0]["bm25_score"] > 0
    assert results[0]["metadata"]["priority"] == "Medium"


def test_keyword_top_k(mock_collection):
    results = keyword_retriever.retrieve_keyword_incidents(
        query="API HTTP",
        top_k=1,
    )

    assert len(results) == 1


def test_no_keyword_matches(mock_collection):
    results = keyword_retriever.retrieve_keyword_incidents(
        query="Printer toner",
    )

    assert results == []


def test_empty_collection(mock_collection, monkeypatch):
    monkeypatch.setattr(
        mock_collection,
        "count",
        lambda: 0,
    )

    results = keyword_retriever.retrieve_keyword_incidents(
        query="SAP login",
    )

    assert results == []


def test_empty_query():
    with pytest.raises(ValueError):
        keyword_retriever.retrieve_keyword_incidents(
            query="",
        )


def test_invalid_top_k():
    with pytest.raises(ValueError):
        keyword_retriever.retrieve_keyword_incidents(
            query="SAP login",
            top_k=0,
        )


def test_punctuation_only_query():
    results = keyword_retriever.retrieve_keyword_incidents(
        query="!!!",
    )

    assert results == []

def test_stop_word_removal():

    result = keyword_retriever.tokenize(
        "The API is returning an HTTP 429 error"
    )

    assert result == [
        "api",
        "returning",
        "http",
        "429",
        "error",
    ]


def test_preserve_negation():

    result = keyword_retriever.tokenize(
        "The database is not responding"
    )

    assert result == [
        "database",
        "not",
        "responding",
    ]


def test_stop_words_only_query():

    results = keyword_retriever.retrieve_keyword_incidents(
        query="the is a",
    )

    assert results == []