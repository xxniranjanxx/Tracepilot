from app.llm.client import generate_structured_response


def verify():

    prompt = """
    You are an IT incident troubleshooting assistant.

    Incident:
    A scheduled automation failed because it could
    not connect to a SQL database.

    Generate three possible causes and three
    diagnostic steps.

    Identify missing information and limitations.

    Do not claim that any root cause is confirmed.

    No historical incident evidence has been provided.
    All evidence_ids lists must be empty.

    Recommend diagnostic actions only.
    Do not execute any actions.
    """

    response = generate_structured_response(prompt)

    print("\n===== STRUCTURED LLM RESPONSE =====\n")

    print(response.model_dump_json(indent=4))

    print("\n===== INDIVIDUAL FIELD ACCESS =====\n")

    print(f"Summary: {response.incident_summary}")

    print("\nPossible causes:")

    for index, cause in enumerate(
        response.possible_causes,
        start=1,
    ):
        print(f"{index}. {cause.cause}")

    print("\nDiagnostic steps:")

    for index, step in enumerate(
        response.diagnostic_steps,
        start=1,
    ):
        print(f"{index}. {step.action}")

    print(f"\nResponse type: {type(response).__name__}")

    assert response.incident_summary.strip()
    assert len(response.possible_causes) == 3
    assert len(response.diagnostic_steps) == 3

    assert all(
        not cause.evidence_ids
        for cause in response.possible_causes
    )

    print("\nStructured LLM verification passed!")


if __name__ == "__main__":
    verify()