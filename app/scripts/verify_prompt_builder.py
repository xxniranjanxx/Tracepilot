from app.llm.prompt_builder import (
    build_troubleshooting_prompt,
)


def verify():

    incident_description = (
        "The scheduled automation cannot connect "
        "to the SQL database."
    )

    retrieved_incidents = [
        {
            "incident_id": "SYN-ADV-004",
            "document": (
                "Database connection failed because "
                "the database service stopped."
            ),
            "distance": 0.21,
        },
        {
            "incident_id": "SYN-ADV-006",
            "document": (
                "Database connection blocked by "
                "firewall restrictions."
            ),
            "distance": 0.28,
        },
    ]

    prompt = build_troubleshooting_prompt(
        incident_description=incident_description,
        retrieved_incidents=retrieved_incidents,
    )

    print("===== GENERATED PROMPT =====\n")

    print(prompt)

    assert incident_description in prompt
    assert "SYN-ADV-004" in prompt
    assert "SYN-ADV-006" in prompt
    assert "firewall restrictions" in prompt

    print("\n===== NO EVIDENCE SCENARIO =====\n")

    empty_evidence_prompt = build_troubleshooting_prompt(
        incident_description=incident_description,
        retrieved_incidents=[],
    )

    print(empty_evidence_prompt)

    assert '"historical_evidence": []' in empty_evidence_prompt

    print("\nPrompt builder verification passed!")


if __name__ == "__main__":
    verify()