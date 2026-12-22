import chromadb

from app.rag import retriever
from app.rag import keyword_retriever
from app.rag.hybrid_retriever import retrieve_hybrid_incidents

from app.scripts.evaluate_retrieval_advanced import INCIDENTS


def verify():

    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="hybrid_verification",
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

    queries = [
        "The SAP server is unreachable from the client machine.",
        "API returned HTTP 429",
        "Database firewall restrictions",
        "The spreadsheet does not contain the expected tab.",
        "Printer toner",
    ]

    try:
        for query in queries:

            print(f"\nQuery: {query}")

            results = retrieve_hybrid_incidents(
                query=query,
                top_k=3,
                candidate_k=5,
                max_distance=0.6,
            )

            if not results:
                print("No matching incidents found.")

            for rank, result in enumerate(results, start=1):

                print(f"\nRank {rank}: {result['incident_id']}")

                print(
                    f"Semantic rank: {result['semantic_rank']}"
                )

                print(
                    f"Keyword rank: {result['keyword_rank']}"
                )

                print(
                    f"Cosine distance: {result['distance']}"
                )

                print(
                    f"BM25 score: {result['bm25_score']}"
                )

                print(
                    f"RRF score: {result['rrf_score']:.6f}"
                )

            print("-" * 60)

    finally:
        retriever.get_incident_collection = (
            original_semantic_collection
        )

        keyword_retriever.get_incident_collection = (
            original_keyword_collection
        )

        client.delete_collection(
            name="hybrid_verification",
        )


if __name__ == "__main__":
    verify()