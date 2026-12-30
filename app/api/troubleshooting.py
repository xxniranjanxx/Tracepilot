import logging

from fastapi import APIRouter, HTTPException

from app.models.troubleshooting import (
    TroubleshootingRequest,
    TroubleshootingResponse,
)

from app.rag.pipeline import analyse_incident

from app.rag.evidence_validator import (
    EvidenceValidationError,
)

from app.llm.exceptions import (
    LLMConfigurationError,
    LLMAuthenticationError,
    LLMRateLimitError,
    LLMUnavailableError,
    LLMRequestError,
    LLMResponseError,
)


logger = logging.getLogger(__name__)

router = APIRouter(
    tags=["Troubleshooting"],
)


@router.post(
    "/troubleshoot",
    response_model=TroubleshootingResponse,
)
def troubleshoot(
    request: TroubleshootingRequest,
) -> TroubleshootingResponse:

    try:

        return analyse_incident(
            incident_description=request.incident_description,
            top_k=request.top_k,
            max_distance=request.max_distance,
        )

    except (
        LLMConfigurationError,
        LLMAuthenticationError,
    ):

        raise HTTPException(
            status_code=500,
            detail="AI service configuration error.",
        )

    except LLMRateLimitError:

        raise HTTPException(
            status_code=429,
            detail="AI service rate limit exceeded. Try again later.",
        )

    except LLMUnavailableError:

        raise HTTPException(
            status_code=503,
            detail="AI service temporarily unavailable. Try again later.",
        )

    except (
        LLMRequestError,
        LLMResponseError,
    ):

        raise HTTPException(
            status_code=502,
            detail="Unable to obtain a valid AI response.",
        )

    except EvidenceValidationError:

        raise HTTPException(
            status_code=502,
            detail="AI response failed evidence validation.",
        )

    except Exception as exc:

        logger.error(
            "Unexpected troubleshooting failure: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=500,
            detail="An unexpected troubleshooting error occurred.",
        )