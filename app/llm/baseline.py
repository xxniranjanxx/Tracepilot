from app.llm.client import generate_structured_response
from app.llm.prompt_builder import build_troubleshooting_prompt
from app.models.troubleshooting import TroubleshootingResponse
from app.rag.evidence_validator import validate_evidence


def analyse_incident_baseline(
    incident_description: str,
) -> TroubleshootingResponse:

    if not incident_description.strip():
        raise ValueError("Incident description cannot be empty.")

    retrieved_incidents = []

    prompt = build_troubleshooting_prompt(
        incident_description=incident_description,
        retrieved_incidents=retrieved_incidents,
    )

    response = generate_structured_response(prompt)

    return validate_evidence(
        response=response,
        retrieved_incidents=retrieved_incidents,
    )