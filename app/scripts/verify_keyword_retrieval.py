import chromadb

from app.rag import keyword_retriever
from app.scripts.evaluate_retrieval_advanced import INCIDENTS


def verify():

    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="keyword_verification",
    )

    collection.add(
        ids=[incident[0] for incident in INCIDENTS],
        documents=[incident[1] for incident in INCIDENTS],
    )

    original_collection = (
        keyword_retriever.get_incident_collection
    )

    keyword_retriever.get_incident_collection = (
        lambda: collection
    )

    queries = [
        "API returned HTTP 429",
        "SAP password expired",
        "Database firewall restrictions",
        "Printer toner",
    ]

    try:
        for query in queries:

            print(f"\nQuery: {query}")

            results = (
                keyword_retriever.retrieve_keyword_incidents(
                    query=query,
                    top_k=3,
                )
            )

            if not results:
                print("No keyword matches found.")

            for rank, result in enumerate(results, start=1):
                print(
                    f"Rank {rank}: "
                    f"{result['incident_id']} | "
                    f"BM25 score: {result['bm25_score']:.4f}"
                )

            print("-" * 60)

    finally:
        keyword_retriever.get_incident_collection = (
            original_collection
        )

        client.delete_collection(
            name="keyword_verification",
        )


if __name__ == "__main__":
    verify()