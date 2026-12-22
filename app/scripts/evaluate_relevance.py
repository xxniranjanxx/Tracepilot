import chromadb

from app.rag import retriever
from app.scripts.evaluate_retrieval_advanced import INCIDENTS


QUERIES = {
    "Specific": [
        "SAP account locked after repeated failed login attempts.",
        "The API returned HTTP 429 due to too many requests.",
        "The Excel workbook is locked by another application.",
    ],
    "Ambiguous": [
        "SAP is not working.",
        "The database connection failed.",
        "The automation stopped working.",
    ],
    "Unrelated": [
        "The office printer has run out of toner.",
        "The employee needs to replace a damaged keyboard.",
        "The laptop battery is not charging.",
    ],
}


def evaluate():
    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="relevance_evaluation",
        configuration={"hnsw": {"space": "cosine"}},
    )

    collection.add(
        ids=[incident[0] for incident in INCIDENTS],
        documents=[incident[1] for incident in INCIDENTS],
    )

    original_collection = retriever.get_incident_collection
    retriever.get_incident_collection = lambda: collection

    try:
        for category, queries in QUERIES.items():

            print(f"\n========== {category.upper()} ==========")

            for query in queries:

                results = retriever.retrieve_incidents(
                    query=query,
                    top_k=3,
                )

                print(f"\nQuery: {query}")

                for rank, result in enumerate(results, start=1):
                    print(
                        f"Rank {rank}: "
                        f"{result['incident_id']} | "
                        f"Distance: {result['distance']:.4f}"
                    )

                if len(results) >= 2:
                    distance_gap = (
                        results[1]["distance"]
                        - results[0]["distance"]
                    )

                    print(
                        f"Top result distance: "
                        f"{results[0]['distance']:.4f}"
                    )

                    print(f"Distance gap: {distance_gap:.4f}")

                # Retrieve incidents with distance filtering.
                filtered_results = retriever.retrieve_incidents(
                    query=query,
                    top_k=3,
                    max_distance=0.6,
                )

                print(f"Results before filtering: {len(results)}")
                print(f"Results after filtering: {len(filtered_results)}")

                if not filtered_results:
                    print(
                        "No sufficiently similar historical "
                        "incidents found."
                    )
                else:
                    print("Accepted incidents:")

                    for result in filtered_results:
                        print(
                            f"  {result['incident_id']} | "
                            f"Distance: {result['distance']:.4f}"
                        )

                print("-" * 60)

    finally:
        retriever.get_incident_collection = original_collection
        client.delete_collection(name="relevance_evaluation")


if __name__ == "__main__":
    evaluate()