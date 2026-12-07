from asthra_verify.regression import compare_traces
import json
from asthra_verify.regression import save_regression_report

def make_event(**overrides):
    event = {
        "sequence": 1,
        "tool_name": "lookup_order",
        "arguments_redacted": {"order_id": "ORD001"},
        "outcome_type": "success",
        "result_redacted": {"status": "paid"},
        "error_code": None,
        "run_id": "run-1",
        "event_id": "event-1",
        "timestamp": "2026-12-07T10:00:00Z",
        "duration_ms": 10.0,
    }
    event.update(overrides)
    return event


def test_identical_traces_pass():
    baseline = [make_event()]
    candidate = [make_event()]

    result = compare_traces(baseline, candidate)

    assert result["passed"] is True
    assert result["differences"] == []


def test_volatile_metadata_changes_do_not_fail():
    baseline = [make_event()]
    candidate = [
        make_event(
            run_id="run-2",
            event_id="event-99",
            timestamp="2026-12-08T10:00:00Z",
            duration_ms=25.0,
        )
    ]

    result = compare_traces(baseline, candidate)

    assert result["passed"] is True


def test_changed_tool_result_fails():
    baseline = [make_event()]
    candidate = [
        make_event(result_redacted={"status": "refunded"})
    ]

    result = compare_traces(baseline, candidate)

    assert result["passed"] is False
    assert result["differences"][0]["field"] == "result_redacted"


def test_changed_tool_name_fails():
    baseline = [make_event()]
    candidate = [make_event(tool_name="request_refund")]

    result = compare_traces(baseline, candidate)

    assert result["passed"] is False
    assert result["differences"][0]["field"] == "tool_name"


def test_added_event_fails():
    baseline = [make_event()]
    candidate = [
        make_event(),
        make_event(sequence=2, tool_name="send_notification"),
    ]

    result = compare_traces(baseline, candidate)

    assert result["passed"] is False
    assert result["differences"][0]["type"] == "event_count"


def test_save_passing_regression_report(tmp_path):
    result = {
        "passed": True,
        "baseline_event_count": 1,
        "candidate_event_count": 1,
        "differences": [],
    }

    report_path = tmp_path / "regression_report.json"

    saved_path = save_regression_report(result, report_path)

    assert saved_path == report_path
    assert report_path.exists()

    with report_path.open(encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report["passed"] is True
    assert saved_report["differences"] == []


def test_save_failing_regression_report(tmp_path):
    result = {
        "passed": False,
        "baseline_event_count": 1,
        "candidate_event_count": 1,
        "differences": [
            {
                "type": "field_mismatch",
                "field": "result_redacted",
                "message": "Event 1: result_redacted changed.",
            }
        ],
    }

    report_path = tmp_path / "failed_report.json"

    save_regression_report(result, report_path)

    with report_path.open(encoding="utf-8") as file:
        saved_report = json.load(file)

    assert saved_report["passed"] is False
    assert len(saved_report["differences"]) == 1
    assert saved_report["differences"][0]["field"] == "result_redacted"