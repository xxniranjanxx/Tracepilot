# TracePilot — LLM and RAG Evaluation

## 1. Objective

Evaluate whether Retrieval-Augmented Generation (RAG) improves incident troubleshooting compared with a standalone Large Language Model (LLM).

The experiment examines hypothesis ranking, evidence grounding, diagnostic usefulness, uncertainty handling, response latency and operational reliability.

## 2. Experimental Configuration

| Parameter | Value |
|---|---|
| Model | Gemini 3.5 Flash Lite |
| Historical incidents | 10 synthetic records |
| Evaluation cases | 15 |
| Retrieval strategy | Semantic retrieval |
| Embedding model | all-MiniLM-L6-v2 |
| Vector database | ChromaDB |
| Top K | 3 |
| Maximum cosine distance | 0.6 |
| Response validation | Pydantic |
| Citation validation | Retrieved evidence ID matching |

Two configurations were evaluated:

- **Baseline:** LLM-based troubleshooting without historical incident evidence.
- **RAG:** LLM-based troubleshooting augmented with retrieved historical incidents.

Both configurations use the same model, prompt builder, structured response schema and citation validation mechanism.

## 3. Evaluation Dataset

| Category | Cases |
|---|---:|
| Specific incidents | 10 |
| Ambiguous incidents | 2 |
| Unrelated incidents | 2 |
| Previously unseen cause | 1 |
| Total | 15 |

All evaluation incidents and historical records are synthetic.

## 4. Quantitative Results

### Cause Identification

The expected hypothesis was evaluated using semantic equivalence rather than exact string matching.

Nine specific incidents had successful responses from both configurations.

| Metric | Baseline | RAG |
|---|---:|---:|
| Cause Hit@1 | 100% | 100% |
| Cause Hit@3 | 100% | 100% |
| MRR@3 | 1.000 | 1.000 |

RAG also correctly identified the expected cause in the tenth specific incident, for which the baseline response was unavailable.

These results do not demonstrate improved cause identification accuracy from RAG on the paired specific cases.

### Evidence Grounding

| Metric | RAG |
|---|---:|
| Expected evidence retrieval | 10/10 |
| Expected evidence citation | 10/10 |
| Responses passing citation ID validation | 15/15 |
| Invalid citation IDs | 0 |

Citation ID validation establishes that referenced historical incidents were retrieved. It does not establish semantic correctness or confirm the root cause of a current incident.

### Performance and Reliability

| Metric | Baseline | RAG |
|---|---:|---:|
| Planned responses | 15 | 15 |
| Successful responses | 14 | 15 |
| Completion rate | 93.33% | 100% |
| Average successful latency | 2,966.69 ms | 3,240.27 ms |

Overall, 29 of 30 planned responses were collected across 48 recorded attempts.

The remaining 19 attempts failed with LLMUnavailableError.

RAG exhibited approximately 9.22% higher average successful response latency. This difference cannot be attributed exclusively to retrieval overhead.

## 5. Checkpoint and Resume Mechanism

The evaluation framework implements persistent JSON checkpointing to preserve successful responses and retry unsuccessful generations.

| Execution | Cumulative successful responses |
|---|---:|
| Initial run | 18 |
| Resume 1 | 26 |
| Resume 2 | 28 |
| Resume 3 | 29 |

Checkpointing prevented unnecessary repetition of successful generations and allowed the experiment to continue despite intermittent LLM availability failures.

## 6. Qualitative Findings

### 6.1 Evidence Traceability

RAG provides references to historical incidents supporting proposed hypotheses, allowing investigators to inspect the evidence behind recommendations.

### 6.2 Reasoning Beyond Retrieval Ranking

In three specific cases, the expected historical incident was ranked second by semantic retrieval, but the LLM ranked the corresponding hypothesis first.

This demonstrates that hypothesis ranking does not necessarily follow retrieval ranking.

### 6.3 Retrieval Bias

Historical evidence can narrow the range of hypotheses considered by the model.

For an ambiguous SAP automation failure, the baseline considered application version changes, whereas RAG concentrated on authentication and network failures represented in the historical corpus.

### 6.4 Semantic Evidence Limitations

A valid historical incident ID does not guarantee that the associated document fully supports the generated hypothesis.

Future implementations should assess semantic evidence relevance in addition to citation ID validity.

### 6.5 Unseen and Unrelated Incidents

The system demonstrated the ability to generate troubleshooting suggestions without inventing historical citations when relevant evidence was unavailable.

### 6.6 Diagnostic Safety

Some generated recommendations may extend beyond read-only diagnostics into actions that modify system state.

Future diagnostic tools must distinguish between read-only operations, actions requiring human approval and restricted operations.

## 7. Limitations

- Small synthetic evaluation dataset.
- Several incident descriptions contain explicit clues about the expected cause.
- One baseline response remained unavailable.
- Only one successful generation per case and configuration was evaluated.
- Qualitative assessment was AI-assisted and non-blinded.
- Citation validation checks evidence ID membership rather than semantic entailment.
- No live production systems were investigated.
- Response latency is influenced by external LLM service conditions.
- Results do not establish production-level diagnostic accuracy, reliability or safety.

## 8. Architectural Decision

Retain semantic RAG as the default troubleshooting architecture for TracePilot.

The decision is based primarily on historical knowledge integration and evidence traceability rather than demonstrated improvements in cause identification accuracy.

The standalone LLM configuration will be retained as an experimental baseline for future comparisons.

## 9. Future Improvements

- Expand the evaluation dataset.
- Introduce more challenging and ambiguous incidents.
- Evaluate repeated generations and response consistency.
- Implement semantic evidence validation.
- Introduce diagnostic tools for hypothesis verification.
- Implement LangGraph-based agent orchestration.
- Introduce human approval for consequential actions.
- Measure retrieval and generation latency independently.

## 10. Reproducing the Experiment

Run the evaluation:

```powershell
uv run python -m app.scripts.evaluate_llm_comparison --delay 10
```

Resume an interrupted evaluation:

```powershell
uv run python -m app.scripts.evaluate_llm_comparison --delay 10 --resume "data/evaluation/<checkpoint_filename>.json"
```

Run the automated test suite:

```powershell
uv run python -m pytest -v
```

At the completion of this evaluation, TracePilot had 123 passing automated tests.