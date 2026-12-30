from unittest.mock import MagicMock

import pytest

from app.rag import pipeline

from app.models.troubleshooting import (
    PossibleCause,
    TroubleshootingResponse,
)

from app.rag.evidence_validator import (
    EvidenceValidationError,
)

from app.llm.exceptions import (
    LLMUnavailableError,
    LLMRateLimitError,
    LLMResponseError,
)


RETRIEVED_INCIDENTS = [
    {
        "incident_id": "SYN-ADV-006",
        "document": "Database connection blocked by firewall.",
        "distance": 0.2,
    }
]


def create_response(evidence_ids):

    return TroubleshootingResponse(
        incident_summary="Database connection failed.",
        possible_causes=[
            PossibleCause(
                cause="Firewall restrictions",
                reasoning="Network traffic may be blocked.",
                evidence_ids=evidence_ids,
            )
        ],
        diagnostic_steps=[],
        missing_information=[],
        limitations=[],
    )


@pytest.fixture
def mock_dependencies(monkeypatch):

    mock_retriever = MagicMock(
        return_value=RETRIEVED_INCIDENTS
    )

    mock_llm = MagicMock(
        return_value=create_response(
            ["SYN-ADV-006"]
        )
    )

    monkeypatch.setattr(
        pipeline,
        "retrieve_incidents",
        mock_retriever,
    )

    monkeypatch.setattr(
        pipeline,
        "generate_structured_response",
        mock_llm,
    )

    return mock_retriever, mock_llm


def test_successful_pipeline(mock_dependencies):

    mock_retriever, mock_llm = mock_dependencies

    response = pipeline.analyse_incident(
        "Database connection failed."
    )

    assert isinstance(
        response,
        TroubleshootingResponse,
    )

    assert response.possible_causes[0].evidence_ids == [
        "SYN-ADV-006"
    ]

    mock_retriever.assert_called_once()
    mock_llm.assert_called_once()


def test_retrieval_parameters(mock_dependencies):

    mock_retriever, _ = mock_dependencies

    pipeline.analyse_incident(
        "Database connection failed.",
        top_k=5,
        max_distance=0.4,
    )

    mock_retriever.assert_called_once_with(
        query="Database connection failed.",
        top_k=5,
        max_distance=0.4,
    )


def test_prompt_contains_evidence(mock_dependencies):

    _, mock_llm = mock_dependencies

    pipeline.analyse_incident(
        "Database connection failed."
    )

    prompt = mock_llm.call_args.args[0]

    assert "SYN-ADV-006" in prompt
    assert "Database connection blocked by firewall." in prompt
    assert "Database connection failed." in prompt


def test_invalid_citation(mock_dependencies):

    _, mock_llm = mock_dependencies

    mock_llm.return_value = create_response(
        ["SYN-FAKE-999"]
    )

    with pytest.raises(EvidenceValidationError):

        pipeline.analyse_incident(
            "Database connection failed."
        )


def test_no_retrieved_evidence(mock_dependencies):

    mock_retriever, mock_llm = mock_dependencies

    mock_retriever.return_value = []

    mock_llm.return_value = create_response([])

    response = pipeline.analyse_incident(
        "Unknown automation failure."
    )

    assert response.possible_causes[0].evidence_ids == []


def test_citation_without_evidence(mock_dependencies):

    mock_retriever, mock_llm = mock_dependencies

    mock_retriever.return_value = []

    mock_llm.return_value = create_response(
        ["SYN-ADV-006"]
    )

    with pytest.raises(EvidenceValidationError):

        pipeline.analyse_incident(
            "Unknown automation failure."
        )


@pytest.mark.parametrize(
    "error_type",
    [
        LLMUnavailableError,
        LLMRateLimitError,
        LLMResponseError,
    ],
)
def test_llm_failure(mock_dependencies, error_type):

    _, mock_llm = mock_dependencies

    mock_llm.side_effect = error_type(
        "Simulated LLM failure."
    )

    with pytest.raises(error_type):

        pipeline.analyse_incident(
            "Database connection failed."
        )


def test_empty_incident(mock_dependencies):

    mock_retriever, mock_llm = mock_dependencies

    with pytest.raises(ValueError):

        pipeline.analyse_incident("   ")

    mock_retriever.assert_not_called()
    mock_llm.assert_not_called()


def test_retrieval_failure(mock_dependencies):

    mock_retriever, mock_llm = mock_dependencies

    mock_retriever.side_effect = RuntimeError(
        "Vector database unavailable."
    )

    with pytest.raises(
        RuntimeError,
        match="Vector database unavailable",
    ):

        pipeline.analyse_incident(
            "Database connection failed."
        )

    mock_llm.assert_not_called()