import os

import httpx
from dotenv import load_dotenv
from google import genai
from google.genai import types, errors
from pydantic import ValidationError

from app.models.troubleshooting import TroubleshootingResponse

from app.llm.exceptions import (
    LLMConfigurationError,
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMUnavailableError,
    LLMRequestError,
    LLMResponseError,
)


load_dotenv()


def get_llm_client() -> genai.Client:

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key or not api_key.strip():
        raise LLMConfigurationError(
            "GEMINI_API_KEY is not configured."
        )

    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(
            timeout=30000,
        ),
    )


def get_model_name() -> str:

    return os.getenv(
        "GEMINI_MODEL",
        "gemini-3.5-flash-lite",
    )


def _generate_content(
    prompt: str,
    config: types.GenerateContentConfig | None = None,
) -> str:

    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    try:

        with get_llm_client() as client:

            response = client.models.generate_content(
                model=get_model_name(),
                contents=prompt,
                config=config,
            )

    except errors.APIError as exc:

        if exc.code in (401, 403):
            raise LLMAuthenticationError(
                "LLM authentication or permission failed."
            ) from exc

        if exc.code == 429:
            raise LLMRateLimitError(
                "LLM API rate limit exceeded."
            ) from exc

        if exc.code in (408, 500, 502, 503, 504):
            raise LLMUnavailableError(
                "LLM service is temporarily unavailable."
            ) from exc

        raise LLMRequestError(
            f"LLM request failed with status {exc.code}."
        ) from exc

    except httpx.TimeoutException as exc:

        raise LLMUnavailableError(
            "LLM request timed out."
        ) from exc

    except httpx.RequestError as exc:

        raise LLMUnavailableError(
            "Unable to connect to the LLM service."
        ) from exc

    if not response.text or not response.text.strip():

        raise LLMResponseError(
            "The LLM returned an empty response."
        )

    return response.text


def generate_response(prompt: str) -> str:

    return _generate_content(prompt)


def generate_structured_response(
    prompt: str,
) -> TroubleshootingResponse:

    response_text = _generate_content(
        prompt=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=TroubleshootingResponse,
        ),
    )

    try:

        return TroubleshootingResponse.model_validate_json(
            response_text
        )

    except ValidationError as exc:

        raise LLMResponseError(
            "The LLM returned an invalid structured response."
        ) from exc