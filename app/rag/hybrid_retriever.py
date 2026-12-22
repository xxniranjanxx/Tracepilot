from app.rag.retriever import retrieve_incidents
from app.rag.keyword_retriever import retrieve_keyword_incidents


def retrieve_hybrid_incidents(
    query: str,
    top_k: int = 3,
    candidate_k: int = 10,
    rrf_k: int = 60,
    max_distance: float | None = None,
) -> list[dict]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    if candidate_k < top_k:
        raise ValueError("candidate_k must be at least top_k.")

    if rrf_k < 1:
        raise ValueError("rrf_k must be at least 1.")

    # Retrieve semantic candidates.
    semantic_results = retrieve_incidents(
        query=query,
        top_k=candidate_k,
        max_distance=max_distance,
    )

    # Retrieve keyword candidates.
    keyword_results = retrieve_keyword_incidents(
        query=query,
        top_k=candidate_k,
    )

    combined_results = {}

    # Calculate semantic rank contributions.
    for rank, result in enumerate(
        semantic_results,
        start=1,
    ):
        incident_id = result["incident_id"]

        combined_results[incident_id] = {
            "incident_id": incident_id,
            "document": result["document"],
            "metadata": result["metadata"],
            "semantic_rank": rank,
            "keyword_rank": None,
            "distance": result["distance"],
            "bm25_score": None,
            "rrf_score": 1 / (rrf_k + rank),
        }

    # Calculate keyword rank contributions.
    for rank, result in enumerate(
        keyword_results,
        start=1,
    ):
        incident_id = result["incident_id"]

        if incident_id not in combined_results:
            combined_results[incident_id] = {
                "incident_id": incident_id,
                "document": result["document"],
                "metadata": result["metadata"],
                "semantic_rank": None,
                "keyword_rank": None,
                "distance": None,
                "bm25_score": None,
                "rrf_score": 0.0,
            }

        combined_results[incident_id]["keyword_rank"] = rank

        combined_results[incident_id]["bm25_score"] = (
            result["bm25_score"]
        )

        combined_results[incident_id]["rrf_score"] += (
            1 / (rrf_k + rank)
        )

    # Sort by combined RRF score.
    ranked_results = sorted(
        combined_results.values(),
        key=lambda result: result["rrf_score"],
        reverse=True,
    )

    return ranked_results[:top_k]