from pydantic import BaseModel, Field, ConfigDict

class PossibleCause(BaseModel):

    cause: str = Field(
        description="A possible root cause of the incident."
    )

    reasoning: str = Field(
        description="Why this cause could explain the incident."
    )

    evidence_ids: list[str] = Field(
        description=(
            "IDs of historical incidents supporting this "
            "hypothesis. Empty if no evidence is available."
        )
    )


class DiagnosticStep(BaseModel):

    action: str = Field(
        description="A recommended diagnostic action."
    )

    purpose: str = Field(
        description="What this diagnostic action investigates."
    )

    expected_outcome: str = Field(
        description="What the investigator should look for."
    )


class TroubleshootingResponse(BaseModel):

    incident_summary: str = Field(
        description="A concise summary of the reported incident."
    )

    possible_causes: list[PossibleCause] = Field(
        description="Potential root causes, not confirmed causes."
    )

    diagnostic_steps: list[DiagnosticStep] = Field(
        description="Recommended steps to investigate the incident."
    )

    missing_information: list[str] = Field(
        description="Additional information needed for diagnosis."
    )

    limitations: list[str] = Field(
        description="Uncertainties and limitations of the analysis."
    )

class TroubleshootingRequest(BaseModel):

    model_config = ConfigDict(
        str_strip_whitespace=True,
        extra="forbid",
    )

    incident_description: str = Field(
        min_length=1,
        max_length=10000,
        description="Description of the incident to investigate.",
    )

    top_k: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum number of historical incidents to retrieve.",
    )

    max_distance: float = Field(
        default=0.6,
        ge=0,
        le=2,
        description="Maximum acceptable cosine distance.",
    )