from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.api import troubleshooting

from app.models.troubleshooting import (
    TroubleshootingResponse,
    PossibleCause,
    DiagnosticStep,
)

from app.llm.exceptions import (
    LLMConfigurationError,
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMUnavailableError,
    LLMRequestError,
    LLMResponseError,
)

from app.rag.evidence_validator import (
    EvidenceValidationError,
)


VALID_REQUEST = {
    "incident_description": "Database connection failed.",
    "top_k": 3,
    "max_distance": 0.6,
}


@pytest.fixture
def api_client():

    with TestClient(app) as client:
        yield client


@pytest.fixture
def mock_pipeline(monkeypatch):

    response = TroubleshootingResponse(
        incident_summary="Database connection failed.",
        possible_causes=[
            PossibleCause(
                cause="Firewall restrictions",
                reasoning="Network traffic may be blocked.",
                evidence_ids=["SYN-ADV-006"],
            )
        ],
        diagnostic_steps=[
            DiagnosticStep(
                action="Test database port connectivity.",
                purpose="Check network accessibility.",
                expected_outcome="Determine whether the port is reachable.",
            )
        ],
        missing_information=["Database error code"],
        limitations=["No live system access"],
    )

    mock = MagicMock(return_value=response)

    monkeypatch.setattr(
        troubleshooting,
        "analyse_incident",
        mock,
    )

    return mock


def test_successful_troubleshooting(
    api_client,
    mock_pipeline,
):

    response = api_client.post(
        "/troubleshoot",
        json=VALID_REQUEST,
    )

    assert response.status_code == 200

    data = response.json()

    assert data["incident_summary"] == (
        "Database connection failed."
    )

    assert data["possible_causes"][0]["evidence_ids"] == [
        "SYN-ADV-006"
    ]

    assert len(data["diagnostic_steps"]) == 1

    mock_pipeline.assert_called_once_with(
        incident_description="Database connection failed.",
        top_k=3,
        max_distance=0.6,
    )


def test_default_parameters(
    api_client,
    mock_pipeline,
):

    response = api_client.post(
        "/troubleshoot",
        json={
            "incident_description": "Database connection failed."
        },
    )

    assert response.status_code == 200

    mock_pipeline.assert_called_once_with(
        incident_description="Database connection failed.",
        top_k=3,
        max_distance=0.6,
    )


def test_strip_whitespace(
    api_client,
    mock_pipeline,
):

    response = api_client.post(
        "/troubleshoot",
        json={
            "incident_description": "  Database failure.  "
        },
    )

    assert response.status_code == 200

    mock_pipeline.assert_called_once_with(
        incident_description="Database failure.",
        top_k=3,
        max_distance=0.6,
    )


@pytest.mark.parametrize(
    "invalid_fields",
    [
        {"incident_description": ""},
        {"incident_description": "   "},
        {"incident_description": "x" * 10001},
        {"top_k": 0},
        {"top_k": 11},
        {"max_distance": -0.1},
        {"max_distance": 2.1},
        {"unexpected_field": "invalid"},
    ],
)
def test_invalid_request(
    api_client,
    mock_pipeline,
    invalid_fields,
):

    payload = {
        **VALID_REQUEST,
        **invalid_fields,
    }

    response = api_client.post(
        "/troubleshoot",
        json=payload,
    )

    assert response.status_code == 422

    mock_pipeline.assert_not_called()


def test_missing_incident_description(
    api_client,
    mock_pipeline,
):

    response = api_client.post(
        "/troubleshoot",
        json={"top_k": 3},
    )

    assert response.status_code == 422

    mock_pipeline.assert_not_called()


@pytest.mark.parametrize(
    "error_type, expected_status, expected_detail",
    [
        (
            LLMConfigurationError,
            500,
            "AI service configuration error.",
        ),
        (
            LLMAuthenticationError,
            500,
            "AI service configuration error.",
        ),
        (
            LLMRateLimitError,
            429,
            "AI service rate limit exceeded. Try again later.",
        ),
        (
            LLMUnavailableError,
            503,
            "AI service temporarily unavailable. Try again later.",
        ),
        (
            LLMRequestError,
            502,
            "Unable to obtain a valid AI response.",
        ),
        (
            LLMResponseError,
            502,
            "Unable to obtain a valid AI response.",
        ),
        (
            EvidenceValidationError,
            502,
            "AI response failed evidence validation.",
        ),
        (
            RuntimeError,
            500,
            "An unexpected troubleshooting error occurred.",
        ),
    ],
)
def test_error_handling(
    api_client,
    mock_pipeline,
    error_type,
    expected_status,
    expected_detail,
):

    mock_pipeline.side_effect = error_type(
        "Simulated internal error."
    )

    response = api_client.post(
        "/troubleshoot",
        json=VALID_REQUEST,
    )

    assert response.status_code == expected_status

    assert response.json() == {
        "detail": expected_detail
    }

    mock_pipeline.assert_called_once()