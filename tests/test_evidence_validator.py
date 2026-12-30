import pytest

from app.models.troubleshooting import (
    PossibleCause,
    TroubleshootingResponse,
)

from app.rag.evidence_validator import (
    validate_evidence,
    EvidenceValidationError,
)


RETRIEVED_INCIDENTS = [
    {
        "incident_id": "SYN-ADV-004",
        "document": "Database service stopped.",
    },
    {
        "incident_id": "SYN-ADV-006",
        "document": "Firewall restrictions.",
    },
]


def create_response(
    evidence_ids: list[str],
) -> TroubleshootingResponse:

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


def test_valid_evidence():

    response = create_response(
        ["SYN-ADV-006"]
    )

    result = validate_evidence(
        response,
        RETRIEVED_INCIDENTS,
    )

    assert result == response


def test_multiple_valid_evidence_ids():

    response = create_response(
        ["SYN-ADV-004", "SYN-ADV-006"]
    )

    result = validate_evidence(
        response,
        RETRIEVED_INCIDENTS,
    )

    assert result == response


def test_invalid_evidence():

    response = create_response(
        ["SYN-FAKE-999"]
    )

    with pytest.raises(
        EvidenceValidationError,
        match="SYN-FAKE-999",
    ):

        validate_evidence(
            response,
            RETRIEVED_INCIDENTS,
        )


def test_mixed_valid_and_invalid_evidence():

    response = create_response(
        ["SYN-ADV-006", "SYN-FAKE-999"]
    )

    with pytest.raises(EvidenceValidationError):

        validate_evidence(
            response,
            RETRIEVED_INCIDENTS,
        )


def test_hypothesis_without_evidence():

    response = create_response([])

    result = validate_evidence(
        response,
        RETRIEVED_INCIDENTS,
    )

    assert result == response


def test_no_retrieved_incidents():

    response = create_response([])

    result = validate_evidence(
        response,
        [],
    )

    assert result == response


def test_citation_without_retrieved_incidents():

    response = create_response(
        ["SYN-ADV-006"]
    )

    with pytest.raises(EvidenceValidationError):

        validate_evidence(
            response,
            [],
        )


def test_existing_but_not_retrieved_incident():

    response = create_response(
        ["SYN-ADV-001"]
    )

    with pytest.raises(EvidenceValidationError):

        validate_evidence(
            response,
            RETRIEVED_INCIDENTS,
        )