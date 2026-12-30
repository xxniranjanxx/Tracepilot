import argparse
import json
import time

from datetime import datetime, timezone
from pathlib import Path

import chromadb

from app.llm.baseline import analyse_incident_baseline
from app.llm.client import (
    generate_structured_response,
    get_model_name,
)
from app.llm.exceptions import LLMError
from app.llm.prompt_builder import build_troubleshooting_prompt

from app.rag import retriever
from app.rag.evidence_validator import (
    validate_evidence,
    EvidenceValidationError,
)

from app.scripts.evaluate_retrieval_advanced import INCIDENTS
from app.scripts.llm_evaluation_dataset import EVALUATION_CASES


TOP_K = 3
MAX_DISTANCE = 0.6

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RESULTS_DIR = PROJECT_ROOT / "data" / "evaluation"


def evaluate_case(case, method):

    retrieved_incidents = []
    response = None
    validation_passed = None
    error_type = None

    start_time = time.perf_counter()

    try:

        if method == "baseline":

            response = analyse_incident_baseline(
                case["description"]
            )

        elif method == "rag":

            retrieved_incidents = retriever.retrieve_incidents(
                query=case["description"],
                top_k=TOP_K,
                max_distance=MAX_DISTANCE,
            )

            prompt = build_troubleshooting_prompt(
                incident_description=case["description"],
                retrieved_incidents=retrieved_incidents,
            )

            response = generate_structured_response(prompt)

            validate_evidence(
                response=response,
                retrieved_incidents=retrieved_incidents,
            )

        else:

            raise ValueError("Unknown evaluation method.")

        validation_passed = True

    except EvidenceValidationError as exc:

        validation_passed = False
        error_type = type(exc).__name__

    except LLMError as exc:

        error_type = type(exc).__name__

    latency_ms = (
        time.perf_counter() - start_time
    ) * 1000

    retrieved_ids = [
        incident["incident_id"]
        for incident in retrieved_incidents
    ]

    cited_ids = []

    if response is not None:

        cited_ids = sorted({
            evidence_id
            for cause in response.possible_causes
            for evidence_id in cause.evidence_ids
        })

    invalid_citation_ids = sorted(
        set(cited_ids) - set(retrieved_ids)
    )

    expected_evidence_id = case["expected_evidence_id"]

    expected_evidence_retrieved = None
    expected_evidence_cited = None

    if expected_evidence_id is not None and method == "rag":

        expected_evidence_retrieved = (
            expected_evidence_id in retrieved_ids
        )

        if response is not None:

            expected_evidence_cited = (
                expected_evidence_id in cited_ids
            )

    return {
        "case_id": case["case_id"],
        "category": case["category"],
        "method": method,
        "description": case["description"],
        "expected_cause": case["expected_cause"],
        "expected_evidence_id": expected_evidence_id,
        "retrieved_ids": retrieved_ids,
        "retrieved_incidents": retrieved_incidents,
        "cited_ids": cited_ids,
        "invalid_citation_ids": invalid_citation_ids,
        "expected_evidence_retrieved": expected_evidence_retrieved,
        "expected_evidence_cited": expected_evidence_cited,
        "validation_passed": validation_passed,
        "latency_ms": round(latency_ms, 2),
        "success": error_type is None,
        "error_type": error_type,
        "response": (
            response.model_dump()
            if response is not None
            else None
        ),
    }

def get_latest_results(results):

    latest = {}

    for result in results:

        key = (
            result["case_id"],
            result["method"],
        )

        latest[key] = result

    return list(latest.values())


def get_completed_cases(results):

    return {
        (
            result["case_id"],
            result["method"],
        )
        for result in results
        if result["success"]
    }


def load_checkpoint(output_path):

    payload = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    if payload["model"] != get_model_name():
        raise ValueError("Checkpoint model does not match.")

    if payload["top_k"] != TOP_K:
        raise ValueError("Checkpoint top_k does not match.")

    if payload["max_distance"] != MAX_DISTANCE:
        raise ValueError("Checkpoint max_distance does not match.")

    return payload["results"]

def print_summary(results):

    print("\n===== EVALUATION SUMMARY =====")

    for method in ["baseline", "rag"]:

        method_results = [
            result
            for result in results
            if result["method"] == method
        ]

        successful = [
            result
            for result in method_results
            if result["success"]
        ]

        failed = [
            result
            for result in method_results
            if not result["success"]
        ]

        validated = [
            result
            for result in method_results
            if result["validation_passed"] is not None
        ]

        valid = [
            result
            for result in validated
            if result["validation_passed"]
        ]

        average_latency = (
            sum(
                result["latency_ms"]
                for result in successful
            ) / len(successful)
            if successful
            else None
        )

        print(f"\nMethod: {method.upper()}")
        print(f"Total cases: {len(method_results)}")
        print(f"Successful: {len(successful)}")
        print(f"Failed: {len(failed)}")

        print(
            f"Responses passing evidence validation: "
            f"{len(valid)}/{len(validated)}"
        )

        if average_latency is not None:

            print(
                f"Average successful latency: "
                f"{average_latency:.2f} ms"
            )

        if method == "rag":

            evidence_cases = [
                result
                for result in method_results
                if result["expected_evidence_id"] is not None
            ]

            retrieved_count = sum(
                result["expected_evidence_retrieved"] is True
                for result in evidence_cases
            )

            citation_cases = [
                result
                for result in evidence_cases
                if result["expected_evidence_cited"] is not None
            ]

            cited_count = sum(
                result["expected_evidence_cited"] is True
                for result in citation_cases
            )

            print(
                f"Expected evidence retrieved: "
                f"{retrieved_count}/{len(evidence_cases)}"
            )

            print(
                f"Expected evidence cited: "
                f"{cited_count}/{len(citation_cases)}"
            )


def save_results(results, output_path):

    payload = {
        "model": get_model_name(),
        "top_k": TOP_K,
        "max_distance": MAX_DISTANCE,
        "results": results,
    }

    temporary_path = output_path.with_suffix(".tmp")

    temporary_path.write_text(
        json.dumps(
            payload,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    temporary_path.replace(output_path)


def evaluate(limit=None, delay=3.0, resume=None):

    RESULTS_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    if resume is not None:

        output_path = Path(resume).resolve()

        results = load_checkpoint(output_path)

        print(f"Resuming from: {output_path}")

    else:

        timestamp = datetime.now(timezone.utc).strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        output_path = (
            RESULTS_DIR
            / f"llm_comparison_{timestamp}.json"
        )

        results = []

    cases = (
        EVALUATION_CASES[:limit]
        if limit is not None
        else EVALUATION_CASES
    )

    completed_cases = get_completed_cases(results)

    chroma_client = chromadb.EphemeralClient()

    collection = chroma_client.create_collection(
        name="llm_comparison_evaluation",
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

        retriever.retrieve_incidents(
            query="Database connection failure",
            top_k=3,
        )

        planned_keys = {
            (case["case_id"], method)
            for case in cases
            for method in ["baseline", "rag"]
        }

        already_completed = (
            planned_keys & completed_cases
        )

        print(f"Model: {get_model_name()}")
        print(f"Historical incidents: {collection.count()}")
        print(f"Evaluation cases: {len(cases)}")
        print(f"Planned generations: {len(planned_keys)}")
        print(f"Already completed: {len(already_completed)}")
        print(
            f"Remaining generations: "
            f"{len(planned_keys - completed_cases)}"
        )

        calls_this_run = 0

        for index, case in enumerate(cases):

            print(
                f"\n===== {case['case_id']} "
                f"({case['category']}) ====="
            )

            print(case["description"])

            methods = (
                ["baseline", "rag"]
                if index % 2 == 0
                else ["rag", "baseline"]
            )

            for method in methods:

                key = (case["case_id"], method)

                if key in completed_cases:

                    print(
                        f"\nMethod: {method.upper()} "
                        f"- SKIPPED (already successful)"
                    )

                    continue

                if calls_this_run > 0:
                    time.sleep(delay)

                result = evaluate_case(case, method)

                calls_this_run += 1

                result["attempt"] = 1 + sum(
                    previous["case_id"] == case["case_id"]
                    and previous["method"] == method
                    for previous in results
                )

                result["attempted_at"] = (
                    datetime.now(timezone.utc).isoformat()
                )

                results.append(result)

                if result["success"]:
                    completed_cases.add(key)

                print(f"\nMethod: {method.upper()}")
                print(f"Attempt: {result['attempt']}")
                print(f"Success: {result['success']}")
                print(f"Latency: {result['latency_ms']} ms")
                print(f"Retrieved IDs: {result['retrieved_ids']}")
                print(f"Cited IDs: {result['cited_ids']}")

                if result["response"] is not None:

                    print("Possible causes:")

                    for rank, cause in enumerate(
                        result["response"]["possible_causes"],
                        start=1,
                    ):

                        print(f"{rank}. {cause['cause']}")

                if result["error_type"]:

                    print(f"Error: {result['error_type']}")

                save_results(results, output_path)

        scoped_results = [
            result
            for result in results
            if (
                result["case_id"],
                result["method"],
            ) in planned_keys
        ]

        latest_results = get_latest_results(
            scoped_results
        )

        print_summary(latest_results)

        total_attempts = len(scoped_results)

        successful_attempts = sum(
            result["success"]
            for result in scoped_results
        )

        print("\n===== ATTEMPT HISTORY =====")

        print(f"Calls made this run: {calls_this_run}")
        print(f"Total recorded attempts: {total_attempts}")
        print(f"Successful attempts: {successful_attempts}")

        print(
            f"Failed attempts: "
            f"{total_attempts - successful_attempts}"
        )

        if total_attempts:

            success_rate = (
                successful_attempts / total_attempts
            ) * 100

            print(
                f"Attempt success rate: "
                f"{success_rate:.2f}%"
            )

        print(f"\nResults saved to: {output_path}")

    finally:

        retriever.get_incident_collection = (
            original_get_collection
        )

        chroma_client.delete_collection(
            name="llm_comparison_evaluation"
        )

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
    )

    parser.add_argument(
        "--delay",
        type=float,
        default=3.0,
    )

    parser.add_argument(
        "--resume",
        type=str,
        default=None,
        help="Path to an existing evaluation checkpoint.",
    )

    args = parser.parse_args()

    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1.")

    if args.delay < 0:
        parser.error("--delay cannot be negative.")

    evaluate(
        limit=args.limit,
        delay=args.delay,
        resume=args.resume,
    )