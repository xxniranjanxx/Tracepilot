import chromadb

from app.rag import retriever
from app.rag.pipeline import analyse_incident
from app.scripts.evaluate_retrieval_advanced import INCIDENTS


def verify():

    client = chromadb.EphemeralClient()

    collection = client.create_collection(
        name="rag_pipeline_verification",
        configuration={
            "hnsw": {"space": "cosine"}
        },
    )

    original_get_collection = (
        retriever.get_incident_collection
    )

    try:

        collection.add(
            ids=[
                incident_id
                for incident_id, document in INCIDENTS
            ],
            documents=[
                document
                for incident_id, document in INCIDENTS
            ],
        )

        retriever.get_incident_collection = (
            lambda: collection
        )

        print(
            f"Indexed historical incidents: "
            f"{collection.count()}"
        )

        incident_description = (
            "The scheduled automation cannot connect "
            "to the SQL database. Network security "
            "rules may be blocking the database port."
        )

        print("\n===== CURRENT INCIDENT =====\n")

        print(incident_description)

        print("\n===== RETRIEVED EVIDENCE =====\n")

        retrieved_incidents = retriever.retrieve_incidents(
            query=incident_description,
            top_k=3,
            max_distance=0.6,
        )

        for incident in retrieved_incidents:

            print(
                f"Incident ID: {incident['incident_id']}"
            )

            print(
                f"Document: {incident['document']}"
            )

            print(
                f"Distance: {incident['distance']:.4f}"
            )

            print()

        assert retrieved_incidents

        print("\n===== RUNNING RAG PIPELINE =====\n")

        response = analyse_incident(
            incident_description=incident_description,
        )

        print(response.model_dump_json(indent=4))

        print("\n===== EVIDENCE CITATIONS =====\n")

        for cause in response.possible_causes:

            print(f"Cause: {cause.cause}")
            print(f"Evidence: {cause.evidence_ids}")
            print()

        assert response.incident_summary.strip()
        assert response.possible_causes
        assert response.diagnostic_steps

        print("\nRAG pipeline verification passed!")

    finally:

        retriever.get_incident_collection = (
            original_get_collection
        )

        client.delete_collection(
            name="rag_pipeline_verification"
        )


if __name__ == "__main__":
    verify()