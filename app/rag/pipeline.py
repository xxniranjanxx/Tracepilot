from app.rag.retriever import retrieve_incidents
from app.llm.prompt_builder import build_troubleshooting_prompt
from app.llm.client import generate_structured_response
from app.models.troubleshooting import TroubleshootingResponse
from app.rag.evidence_validator import validate_evidence


def analyse_incident(
    incident_description: str,
    top_k: int = 3,
    max_distance: float = 0.6,
) -> TroubleshootingResponse:

    if not incident_description.strip():
        raise ValueError(
            "Incident description cannot be empty."
        )

    # Step 1: Retrieve historical evidence
    retrieved_incidents = retrieve_incidents(
        query=incident_description,
        top_k=top_k,
        max_distance=max_distance,
    )

    # Step 2: Construct the prompt
    prompt = build_troubleshooting_prompt(
        incident_description=incident_description,
        retrieved_incidents=retrieved_incidents,
    )

    # Step 3: Generate and validate the response
    response = generate_structured_response(prompt)

    # Step 4: Validate evidence citations
    validated_response = validate_evidence(
        response=response,
        retrieved_incidents=retrieved_incidents,
    )

    return validated_response