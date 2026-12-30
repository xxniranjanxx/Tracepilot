import json
from unittest.mock import MagicMock

import httpx
import pytest
from google.genai import errors

from app.llm import client
from app.llm.exceptions import (
    LLMConfigurationError,
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMUnavailableError,
    LLMRequestError,
    LLMResponseError,
)
from app.models.troubleshooting import TroubleshootingResponse


@pytest.fixture
def mock_generate_content(monkeypatch):

    mock_client = MagicMock()

    mock_client.__enter__.return_value = mock_client

    monkeypatch.setattr(
        client,
        "get_llm_client",
        lambda: mock_client,
    )

    return mock_client.models.generate_content


def test_missing_api_key(monkeypatch):

    monkeypatch.delenv(
        "GEMINI_API_KEY",
        raising=False,
    )

    with pytest.raises(LLMConfigurationError):

        client.get_llm_client()


def test_empty_prompt():

    with pytest.raises(ValueError):

        client.generate_response("   ")


def test_successful_text_response(mock_generate_content):

    mock_generate_content.return_value.text = (
        "Check database connectivity."
    )

    response = client.generate_response(
        "Analyse database failure."
    )

    assert response == "Check database connectivity."

    mock_generate_content.assert_called_once()


def test_empty_response(mock_generate_content):

    mock_generate_content.return_value.text = ""

    with pytest.raises(LLMResponseError):

        client.generate_response("Analyse incident.")


def test_successful_structured_response(
    mock_generate_content,
):

    payload = {
        "incident_summary": "Database connection failed.",
        "possible_causes": [],
        "diagnostic_steps": [],
        "missing_information": [],
        "limitations": [],
    }

    mock_generate_content.return_value.text = (
        json.dumps(payload)
    )

    response = client.generate_structured_response(
        "Analyse incident."
    )

    assert isinstance(
        response,
        TroubleshootingResponse,
    )

    assert response.incident_summary == (
        "Database connection failed."
    )


def test_invalid_json(mock_generate_content):

    mock_generate_content.return_value.text = (
        "This is not JSON."
    )

    with pytest.raises(LLMResponseError):

        client.generate_structured_response(
            "Analyse incident."
        )


def test_invalid_schema(mock_generate_content):

    mock_generate_content.return_value.text = (
        '{"unexpected_field": "invalid"}'
    )

    with pytest.raises(LLMResponseError):

        client.generate_structured_response(
            "Analyse incident."
        )


@pytest.mark.parametrize(
    "status_code, expected_exception",
    [
        (401, LLMAuthenticationError),
        (403, LLMAuthenticationError),
        (404, LLMRequestError),
        (429, LLMRateLimitError),
        (500, LLMUnavailableError),
        (503, LLMUnavailableError),
    ],
)
def test_api_error_translation(
    mock_generate_content,
    status_code,
    expected_exception,
):

    mock_generate_content.side_effect = errors.APIError(
        status_code,
        {
            "error": {
                "code": status_code,
                "message": "Simulated API error",
            }
        },
        None,
    )

    with pytest.raises(expected_exception):

        client.generate_response("Analyse incident.")


def test_request_timeout(mock_generate_content):

    mock_generate_content.side_effect = (
        httpx.ReadTimeout("Simulated timeout")
    )

    with pytest.raises(
        LLMUnavailableError,
        match="timed out",
    ):

        client.generate_response("Analyse incident.")


def test_connection_error(mock_generate_content):

    mock_generate_content.side_effect = (
        httpx.ConnectError("Simulated connection failure")
    )

    with pytest.raises(
        LLMUnavailableError,
        match="Unable to connect",
    ):

        client.generate_response("Analyse incident.")