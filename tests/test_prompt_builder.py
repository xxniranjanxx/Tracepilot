import json
import pytest

from app.llm.prompt_builder import (
    build_troubleshooting_prompt,
    SYSTEM_INSTRUCTIONS,
)


RETRIEVED_INCIDENTS = [
    {
        "incident_id": "SYN-ADV-004",
        "document": "Database service stopped.",
        "distance": 0.4761,
    },
    {
        "incident_id": "SYN-ADV-006",
        "document": "Firewall restrictions.",
        "distance": 0.5001,
    },
]


def extract_payload(prompt):

    payload = prompt.split(
        "INCIDENT ANALYSIS DATA:\n", 1
    )[1]

    payload = payload.rsplit(
        "\n\nGenerate the troubleshooting response.", 1
    )[0]

    return json.loads(payload)


def test_system_instructions():

    prompt = build_troubleshooting_prompt(
        "Database connection failed.",
        RETRIEVED_INCIDENTS,
    )

    assert prompt.startswith(SYSTEM_INSTRUCTIONS)


def test_incident_description():

    description = "Database connection failed."

    prompt = build_troubleshooting_prompt(
        description,
        RETRIEVED_INCIDENTS,
    )

    payload = extract_payload(prompt)

    assert payload["current_incident"] == description


def test_historical_evidence():

    prompt = build_troubleshooting_prompt(
        "Database connection failed.",
        RETRIEVED_INCIDENTS,
    )

    payload = extract_payload(prompt)

    assert payload["historical_evidence"] == [
        {
            "incident_id": "SYN-ADV-004",
            "document": "Database service stopped.",
        },
        {
            "incident_id": "SYN-ADV-006",
            "document": "Firewall restrictions.",
        },
    ]


def test_no_historical_evidence():

    prompt = build_troubleshooting_prompt(
        "Database connection failed.",
        [],
    )

    payload = extract_payload(prompt)

    assert payload["historical_evidence"] == []


def test_exclude_retrieval_scores():

    prompt = build_troubleshooting_prompt(
        "Database connection failed.",
        RETRIEVED_INCIDENTS,
    )

    payload = extract_payload(prompt)

    for evidence in payload["historical_evidence"]:

        assert "distance" not in evidence


@pytest.mark.parametrize("description", ["", "   "])
def test_empty_description(description):

    with pytest.raises(ValueError):

        build_troubleshooting_prompt(
            description,
            RETRIEVED_INCIDENTS,
        )


def test_special_characters():

    description = 'SQL error: "Connection failed"\nRetry failed.'

    prompt = build_troubleshooting_prompt(
        description,
        [],
    )

    payload = extract_payload(prompt)

    assert payload["current_incident"] == description