## AI-Powered Troubleshooting

TracePilot integrates Gemini with a Retrieval-Augmented Generation (RAG) pipeline to generate structured incident troubleshooting recommendations grounded in historical incident records.

### Capabilities

- Semantic, BM25 and hybrid retrieval using Reciprocal Rank Fusion.
- Persistent vector storage using ChromaDB.
- Structured LLM responses validated with Pydantic.
- Historical evidence citation validation.
- Ranked root-cause hypotheses.
- Diagnostic recommendations and missing information identification.
- LLM error handling and API failure management.
- Resumable evaluation benchmarks.

### Troubleshooting API

**POST /troubleshoot**

Example request:

```json
{
    "incident_description": "The scheduled automation cannot connect to the SQL database.",
    "top_k": 3,
    "max_distance": 0.6
}
```

The response contains an incident summary, possible causes, historical evidence references, diagnostic steps, missing information and limitations.

### Evaluation Results

| Metric | Result |
|---|---:|
| Automated tests | 123 passing |
| LLM benchmark completion | 29/30 |
| Paired specific-case Cause Hit@1 | 100% for both configurations |
| RAG expected evidence retrieval | 100% (10/10) |
| RAG expected evidence citation | 100% (10/10) |
| Invalid citation IDs | 0 |
| Average RAG response latency | 3.24 seconds |

The evaluation uses a small synthetic dataset. RAG improves historical evidence traceability, but improved cause identification accuracy over the standalone LLM baseline was not demonstrated.

See [LLM and RAG Evaluation](docs/llm_evaluation.md) for the complete methodology, findings and limitations.

### LLM Configuration

Copy `.env.example` to `.env` and configure your Gemini API key.

```powershell
Copy-Item .env.example .env
```

Never commit API keys or confidential incident data.

### Current Development Status

Milestone 10 implements the LLM-powered troubleshooting pipeline.

Upcoming development focuses on LangGraph agent orchestration, diagnostic tools, hypothesis verification, evidence-backed root-cause analysis and human-in-the-loop approval.