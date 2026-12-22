import time

import chromadb

from app.rag import retriever
from app.rag import keyword_retriever
from app.rag.hybrid_retriever import retrieve_hybrid_incidents

from app.scripts.evaluate_retrieval_advanced import (
    INCIDENTS,
    QUERIES,
)


TOP_K = 3
MAX_DISTANCE = 0.6


UNSEEN_QUERIES = [
    (
        "SAP requires a password reset because it is outdated.",
        "SYN-ADV-001",
    ),
    (
        "Network connectivity problems prevent access to SAP.",
        "SYN-ADV-002",
    ),
    (
        "Multiple incorrect passwords caused the SAP account to be disabled.",
        "SYN-ADV-003",
    ),
    (
        "The database engine has shut down unexpectedly.",
        "SYN-ADV-004",
    ),
    (
        "Database login rejected because the credentials are invalid.",
        "SYN-ADV-005",
    ),
    (
        "Firewall rules are blocking incoming database traffic.",
        "SYN-ADV-006",
    ),
    (
        "The required Excel sheet cannot be found in the file.",
        "SYN-ADV-007",
    ),
    (
        "Excel reports that the file is already in use.",
        "SYN-ADV-008",
    ),
    (
        "HTTP 401 returned after the OAuth access token expired.",
        "SYN-ADV-009",
    ),
    (
        "The endpoint rejected requests because of throttling.",
        "SYN-ADV-010",
    ),
]


UNRELATED_QUERIES = [
    "The office printer has run out of toner.",
    "The employee needs to replace a damaged keyboard.",
    "The laptop battery is not charging.",
    "The computer monitor has a cracked screen.",
    "The office air conditioning is not working.",
    "The employee lost their security access card.",
    "The mouse scroll wheel is damaged.",
    "The laptop webcam produces a blurry image.",
]


def semantic_search(query):
    return retriever.retrieve_incidents(
        query=query,
        top_k=TOP_K,
        max_distance=MAX_DISTANCE,
    )


def keyword_search(query):
    return keyword_retriever.retrieve_keyword_incidents(
        query=query,
        top_k=TOP_K,
    )


def hybrid_search(query):
    return retrieve_hybrid_incidents(
        query=query,
        top_k=TOP_K,
        candidate_k=5,
        max_distance=MAX_DISTANCE,
    )


METHODS = {
    "Semantic": semantic_search,
    "BM25": keyword_search,
    "Hybrid": hybrid_search,
}


def evaluate_method(search_function, queries):

    hit_at_1 = 0
    hit_at_3 = 0
    reciprocal_ranks = []
    latencies = []

    for query, expected_id in queries:

        start_time = time.perf_counter()

        results = search_function(query)

        elapsed_ms = (
            time.perf_counter() - start_time
        ) * 1000

        latencies.append(elapsed_ms)

        retrieved_ids = [
            result["incident_id"]
            for result in results
        ]

        if expected_id in retrieved_ids:

            rank = retrieved_ids.index(expected_id) + 1

            hit_at_3 += 1
            reciprocal_ranks.append(1 / rank)

            if rank == 1:
                hit_at_1 += 1

        else:
            reciprocal_ranks.append(0)

    total = len(queries)

    return {
        "hit_at_1": hit_at_1 / total,
        "hit_at_3": hit_at_3 / total,
        "mrr": sum(reciprocal_ranks) / total,
        "latency_ms": sum(latencies) / total,
    }


def evaluate_rejection(search_function):

    rejected = 0

    for query in UNRELATED_QUERIES:

        results = search_function(query)

        if not results:
            rejected += 1

    return rejected / len(UNRELATED_QUERIES)


def print_comparison(title, queries):

    print(f"\n========== {title} ==========")
    print(f"Total queries: {len(queries)}\n")

    print(
        f"{'Method':<12}"
        f"{'Hit@1':>10}"
        f"{'Hit@3':>10}"
        f"{'MRR@3':>10}"
        f"{'Latency(ms)':>15}"
    )

    print("-" * 57)

    for name, search_function in METHODS.items():

        metrics = evaluate_method(
            search_function,
            queries,
        )

        print(
            f"{name:<12}"
            f"{metrics['hit_at_1']:>10.2%}"
            f"{metrics['hit_at_3']:>10.2%}"
            f"{metrics['mrr']:>10.4f}"
            f"{metrics['latency_ms']:>15.2f}"
        )


def evaluate():

    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="comparative_evaluation",
        configuration={"hnsw": {"space": "cosine"}},
    )

    collection.add(
        ids=[incident[0] for incident in INCIDENTS],
        documents=[incident[1] for incident in INCIDENTS],
    )

    original_semantic_collection = (
        retriever.get_incident_collection
    )

    original_keyword_collection = (
        keyword_retriever.get_incident_collection
    )

    retriever.get_incident_collection = lambda: collection

    keyword_retriever.get_incident_collection = (
        lambda: collection
    )

    try:

        # Warm up each retrieval method before timing.
        for search_function in METHODS.values():
            search_function("SAP login failure")

        print_comparison(
            "ORIGINAL BENCHMARK",
            QUERIES,
        )

        print_comparison(
            "UNSEEN QUERIES",
            UNSEEN_QUERIES,
        )

        print("\n========== UNRELATED QUERY REJECTION ==========")

        print(f"Total queries: {len(UNRELATED_QUERIES)}\n")

        for name, search_function in METHODS.items():

            rejection_rate = evaluate_rejection(
                search_function
            )

            print(f"{name:<12}: {rejection_rate:.2%}")

    finally:

        retriever.get_incident_collection = (
            original_semantic_collection
        )

        keyword_retriever.get_incident_collection = (
            original_keyword_collection
        )

        client.delete_collection(
            name="comparative_evaluation",
        )


if __name__ == "__main__":
    evaluate()