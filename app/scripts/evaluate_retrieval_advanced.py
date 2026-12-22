import chromadb

from app.rag import retriever


TOP_K = 3

INCIDENTS = [
    ("SYN-ADV-001", "SAP login failed because the user password expired."),
    ("SYN-ADV-002", "SAP login failed due to network connectivity issues."),
    ("SYN-ADV-003", "SAP user account locked after repeated failed login attempts."),
    ("SYN-ADV-004", "Database connection failed because the database service stopped."),
    ("SYN-ADV-005", "Database authentication failed due to incorrect credentials."),
    ("SYN-ADV-006", "Database connection blocked by firewall restrictions."),
    ("SYN-ADV-007", "Excel automation failed because the required worksheet was missing."),
    ("SYN-ADV-008", "Excel automation failed because another process locked the workbook."),
    ("SYN-ADV-009", "API request returned HTTP 401 because the OAuth token expired."),
    ("SYN-ADV-010", "API request returned HTTP 429 because the rate limit was exceeded."),
]

QUERIES = [
    ("SAP asks the user to change their outdated password.", "SYN-ADV-001"),
    ("The SAP server is unreachable from the client machine.", "SYN-ADV-002"),
    ("Too many unsuccessful sign-in attempts disabled SAP access.", "SYN-ADV-003"),
    ("The SQL server process is no longer running.", "SYN-ADV-004"),
    ("SQL server rejects the supplied username and password.", "SYN-ADV-005"),
    ("Network security rules prevent access to the SQL port.", "SYN-ADV-006"),
    ("The spreadsheet does not contain the expected tab.", "SYN-ADV-007"),
    ("The workbook cannot be edited because another program is using it.", "SYN-ADV-008"),
    ("The access token is no longer valid and the endpoint returns 401.", "SYN-ADV-009"),
    ("Too many requests were sent to the endpoint, resulting in 429.", "SYN-ADV-010"),
]


def evaluate():
    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="advanced_evaluation",
        configuration={"hnsw": {"space": "cosine"}},
    )

    collection.add(
        ids=[incident[0] for incident in INCIDENTS],
        documents=[incident[1] for incident in INCIDENTS],
    )

    # Temporarily use the benchmark collection in our retriever.
    original_collection = retriever.get_incident_collection
    retriever.get_incident_collection = lambda: collection

    hits = 0
    reciprocal_ranks = []

    try:
        for query, expected_id in QUERIES:

            results = retriever.retrieve_incidents(
                query=query,
                top_k=TOP_K,
            )

            retrieved_ids = [
                result["incident_id"] for result in results
            ]

            print(f"\nQuery: {query}")
            print(f"Expected: {expected_id}")

            for rank, result in enumerate(results, start=1):
                print(
                    f"Rank {rank}: "
                    f"{result['incident_id']} | "
                    f"Distance: {result['distance']:.4f}"
                )

            if expected_id in retrieved_ids:
                rank = retrieved_ids.index(expected_id) + 1
                hits += 1
                reciprocal_ranks.append(1 / rank)
            else:
                reciprocal_ranks.append(0)

            print("-" * 60)

        print("\n===== ADVANCED EVALUATION =====")
        print(f"Total queries: {len(QUERIES)}")
        print(f"Successful hits: {hits}")
        print(f"Hit@3: {hits / len(QUERIES):.2%}")
        print(f"MRR@3: {sum(reciprocal_ranks) / len(QUERIES):.4f}")

    finally:
        retriever.get_incident_collection = original_collection
        client.delete_collection(name="advanced_evaluation")


if __name__ == "__main__":
    evaluate()