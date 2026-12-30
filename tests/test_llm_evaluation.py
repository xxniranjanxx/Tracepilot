import json

import pytest

from app.scripts import evaluate_llm_comparison as evaluation


def make_result(case_id, method, success):

    return {
        "case_id": case_id,
        "method": method,
        "success": success,
    }


def test_latest_results():

    results = [
        make_result("EVAL-001", "baseline", False),
        make_result("EVAL-001", "rag", True),
        make_result("EVAL-001", "baseline", True),
    ]

    latest = evaluation.get_latest_results(results)

    assert len(latest) == 2

    assert all(result["success"] for result in latest)


def test_completed_cases():

    results = [
        make_result("EVAL-001", "baseline", False),
        make_result("EVAL-001", "rag", True),
        make_result("EVAL-002", "baseline", True),
    ]

    completed = evaluation.get_completed_cases(results)

    assert completed == {
        ("EVAL-001", "rag"),
        ("EVAL-002", "baseline"),
    }


def test_completed_cases_after_retry():

    results = [
        make_result("EVAL-001", "baseline", False),
        make_result("EVAL-001", "baseline", True),
    ]

    completed = evaluation.get_completed_cases(results)

    assert completed == {
        ("EVAL-001", "baseline")
    }


def test_empty_results():

    assert evaluation.get_latest_results([]) == []

    assert evaluation.get_completed_cases([]) == set()


def test_save_and_load_checkpoint(tmp_path):

    output_path = tmp_path / "checkpoint.json"

    results = [
        make_result("EVAL-001", "baseline", True)
    ]

    evaluation.save_results(results, output_path)

    assert output_path.exists()

    loaded = evaluation.load_checkpoint(output_path)

    assert loaded == results


def test_checkpoint_preserves_attempt_history(tmp_path):

    output_path = tmp_path / "checkpoint.json"

    results = [
        make_result("EVAL-001", "baseline", False)
    ]

    evaluation.save_results(results, output_path)

    results.append(
        make_result("EVAL-001", "baseline", True)
    )

    evaluation.save_results(results, output_path)

    loaded = evaluation.load_checkpoint(output_path)

    assert len(loaded) == 2

    assert loaded[0]["success"] is False
    assert loaded[1]["success"] is True


def test_temporary_file_removed(tmp_path):

    output_path = tmp_path / "checkpoint.json"

    evaluation.save_results([], output_path)

    assert output_path.exists()

    assert not output_path.with_suffix(".tmp").exists()


@pytest.mark.parametrize(
    "field, invalid_value",
    [
        ("model", "different-model"),
        ("top_k", 99),
        ("max_distance", 0.9),
    ],
)
def test_incompatible_checkpoint(
    tmp_path,
    field,
    invalid_value,
):

    output_path = tmp_path / "checkpoint.json"

    evaluation.save_results([], output_path)

    payload = json.loads(
        output_path.read_text(encoding="utf-8")
    )

    payload[field] = invalid_value

    output_path.write_text(
        json.dumps(payload),
        encoding="utf-8",
    )

    with pytest.raises(ValueError):

        evaluation.load_checkpoint(output_path)


def test_missing_checkpoint(tmp_path):

    output_path = tmp_path / "missing.json"

    with pytest.raises(FileNotFoundError):

        evaluation.load_checkpoint(output_path)


def test_corrupted_checkpoint(tmp_path):

    output_path = tmp_path / "checkpoint.json"

    output_path.write_text(
        "invalid JSON",
        encoding="utf-8",
    )

    with pytest.raises(json.JSONDecodeError):

        evaluation.load_checkpoint(output_path)