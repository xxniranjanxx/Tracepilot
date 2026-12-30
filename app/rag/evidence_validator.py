from app.models.troubleshooting import (
    TroubleshootingResponse,
)


class EvidenceValidationError(ValueError):
    """Raised when an LLM cites unavailable evidence."""

    pass


def validate_evidence(
    response: TroubleshootingResponse,
    retrieved_incidents: list[dict],
) -> TroubleshootingResponse:

    valid_evidence_ids = {
        incident["incident_id"]
        for incident in retrieved_incidents
    }

    invalid_evidence_ids = set()

    for cause in response.possible_causes:

        for evidence_id in cause.evidence_ids:

            if evidence_id not in valid_evidence_ids:

                invalid_evidence_ids.add(evidence_id)

    if invalid_evidence_ids:

        raise EvidenceValidationError(
            "Response contains invalid evidence IDs: "
            + ", ".join(sorted(invalid_evidence_ids))
        )

    return response