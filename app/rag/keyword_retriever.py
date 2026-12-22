import re

from rank_bm25 import BM25Okapi

from app.rag.vector_store import get_incident_collection


STOP_WORDS = {
    "a", "an", "the",
    "is", "are", "was", "were",
    "be", "been", "being",
    "of", "to", "in", "on", "at",
    "by", "for", "with", "from",
    "and", "or", "as",
    "it", "its", "this", "that",
    "these", "those",
    "has", "have", "had",
    "does", "do", "did",
    "because", "due",
}


def tokenize(text: str) -> list[str]:

    tokens = re.findall(r"\w+", text.lower())

    return [
        token
        for token in tokens
        if token not in STOP_WORDS
    ]


def retrieve_keyword_incidents(
    query: str,
    top_k: int = 3,
) -> list[dict]:

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    tokenized_query = tokenize(query)

    if not tokenized_query:
        return []

    collection = get_incident_collection()

    if collection.count() == 0:
        return []

    records = collection.get(
        include=["documents", "metadatas"],
    )

    documents = records["documents"]
    incident_ids = records["ids"]
    metadatas = records["metadatas"]

    tokenized_documents = [
        tokenize(document)
        for document in documents
    ]

    if not any(tokenized_documents):
        return []

    bm25 = BM25Okapi(tokenized_documents)

    scores = bm25.get_scores(tokenized_query)

    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True,
    )

    retrieved_incidents = []

    for index in ranked_indices:

        if scores[index] <= 0:
            continue

        retrieved_incidents.append(
            {
                "incident_id": incident_ids[index],
                "document": documents[index],
                "metadata": metadatas[index],
                "bm25_score": float(scores[index]),
            }
        )

        if len(retrieved_incidents) == top_k:
            break

    return retrieved_incidents