
import json
import pytest
from asthra_verify.recorder import Recorder, load_traces
from asthra_verify.models import TraceEvent
from asthra_verify.cli import main


def test_recorder_saves_event(tmp_path):
    # Create a temporary file for testing
    file_path = tmp_path / "traces.jsonl"

    # Create recorder
    recorder = Recorder(file_path)

    # Record a fake tool call
    recorder.record_event(
        tool_name="lookup_order",
        arguments={"order_id": "ORD001"},
        outcome_type="success",
        result={"customer": "Alice", "amount": 1000}
    )

    # Read the saved event
    with file_path.open("r", encoding="utf-8") as file:
        event = json.loads(file.readline())

    # Check the recorded information
    assert event["tool_name"] == "lookup_order"
    assert event["arguments_redacted"]["order_id"] == "ORD001"
    assert event["outcome_type"] == "success"
    assert event["result_redacted"]["customer"] == "Alice"

def test_recorder_saves_multiple_events(tmp_path):
    file_path = tmp_path / "traces.jsonl"
    recorder = Recorder(file_path)

    recorder.record_event(
        "lookup_order",
        {"order_id": "ORD001"},
        "success",
        {"customer": "Alice"}
    )

    recorder.record_event(
        "send_notification",
        {"order_id": "ORD001"},
        "success",
        {"status": "simulated"}
    )

    # Read all recorded events
    with file_path.open("r", encoding="utf-8") as file:
        events = [json.loads(line) for line in file]

    assert len(events) == 2
    assert events[0]["tool_name"] == "lookup_order"
    assert events[1]["tool_name"] == "send_notification"



def test_recorder_adds_ids_and_sequence(tmp_path):
    file_path = tmp_path / "traces.jsonl"
    recorder = Recorder(file_path)

    recorder.record_event(
        "lookup_order",
        {"order_id": "ORD001"},
        "success",
        {"customer": "Alice"}
    )

    recorder.record_event(
        "send_notification",
        {"order_id": "ORD001"},
        "success",
        {"status": "simulated"}
    )

    first, second = recorder.events

    assert first["schema_version"] == "1.0"
    assert first["run_id"] == second["run_id"]
    assert first["event_id"] != second["event_id"]
    assert first["sequence"] == 1
    assert second["sequence"] == 2


def test_recorder_redacts_sensitive_data(tmp_path):
    file_path = tmp_path / "traces.jsonl"
    recorder = Recorder(file_path)

    recorder.record_event(
        "login",
        {
            "username": "pooji",
            "api_key": "secret123",
            "details": {
                "password": "mypassword"
            }
        },
        "success",
        {
            "access_token": "token123",
            "status": "logged_in"
        }
    )

    event = recorder.events[0]

    assert event["arguments_redacted"]["username"] == "pooji"
    assert event["arguments_redacted"]["api_key"] == "[REDACTED]"
    assert event["arguments_redacted"]["details"]["password"] == "[REDACTED]"
    assert event["result_redacted"]["access_token"] == "[REDACTED]"
    assert event["result_redacted"]["status"] == "logged_in"



def test_recorder_records_error_event(tmp_path):
    file_path = tmp_path / "traces.jsonl"
    recorder = Recorder(file_path)

    recorder.record_event(
        tool_name="lookup_order",
        arguments={"order_id": "ORD999"},
        outcome_type="error",
        result=None,
        error_code="ORDER_NOT_FOUND"
    )

    event = recorder.events[0]

    assert event["tool_name"] == "lookup_order"
    assert event["outcome_type"] == "error"
    assert event["error_code"] == "ORDER_NOT_FOUND"
    assert event["result_redacted"] is None



def test_recorder_automatically_captures_exception(tmp_path):
    file_path = tmp_path / "traces.jsonl"
    recorder = Recorder(file_path)

    def fake_lookup(order_id):
        raise ValueError("Order not found")

    try:
        recorder.record_tool_call(
            tool_name="lookup_order",
            tool_function=fake_lookup,
            arguments={"order_id": "ORD999"}
        )
    except ValueError:
        pass

    event = recorder.events[0]

    assert event["tool_name"] == "lookup_order"
    assert event["outcome_type"] == "error"
    assert event["error_code"] == "VALUEERROR"
    assert event["result_redacted"] is None


def test_recorder_captures_execution_duration(tmp_path):
    file_path = tmp_path / "traces.jsonl"
    recorder = Recorder(file_path)

    def fake_lookup(order_id):
        return {"order_id": order_id, "status": "paid"}

    recorder.record_tool_call(
        tool_name="lookup_order",
        tool_function=fake_lookup,
        arguments={"order_id": "ORD001"}
    )

    event = recorder.events[0]

    assert event["outcome_type"] == "success"
    assert isinstance(event["duration_ms"], (int, float))
    assert event["duration_ms"] >= 0



def test_load_traces_reads_jsonl(tmp_path):
    trace_file = tmp_path / "traces.jsonl"

    event1 = {
    "run_id": "run-1",
    "event_id": "event-1",
    "sequence": 1,
    "tool_name": "lookup_order",
    "arguments_redacted": {"order_id": "ORD001"},
    "outcome_type": "success"
}
    event2 = {
    "run_id": "run-1",
    "event_id": "event-2",
    "sequence": 2,
    "tool_name": "request_refund",
    "arguments_redacted": {"order_id": "ORD001"},
    "outcome_type": "success"
}

    with open(trace_file, "w", encoding="utf-8") as file:
        file.write(json.dumps(event1) + "\n")
        file.write(json.dumps(event2) + "\n")

    events = load_traces(trace_file)

    assert len(events) == 2
    assert events[0]["tool_name"] == "lookup_order"
    assert events[1]["tool_name"] == "request_refund"

def test_load_traces_rejects_invalid_json(tmp_path):
    trace_file = tmp_path / "invalid.jsonl"

    valid_event = {
        "run_id": "run-1",
        "event_id": "event-1",
        "sequence": 1,
        "tool_name": "lookup_order",
        "arguments_redacted": {},
        "outcome_type": "success"
    }

    with open(trace_file, "w", encoding="utf-8") as file:
        file.write(json.dumps(valid_event) + "\n")
        file.write("this is not valid JSON\n")

    with pytest.raises(ValueError, match="line 2"):
        load_traces(trace_file)


def test_recorder_and_reader_round_trip(tmp_path):
    trace_file = tmp_path / "round_trip.jsonl"

    recorder = Recorder(file_path=trace_file)

    recorder.record_event(
        tool_name="lookup_order",
        arguments={"order_id": "ORD001"},
        outcome_type="success",
        result={"status": "found"}
    )

    events = load_traces(trace_file)

    assert len(events) == 1
    assert events[0]["tool_name"] == "lookup_order"
    assert events[0]["arguments_redacted"] == {
        "order_id": "ORD001"
    }
    assert events[0]["result_redacted"] == {
        "status": "found"
    }



def test_trace_event_accepts_valid_data():
    event = TraceEvent(
        run_id="run-001",
        event_id="event-001",
        sequence=1,
        tool_name="lookup_order",
        arguments_redacted={"order_id": "ORD001"},
        outcome_type="success",
        result_redacted={"status": "found"},
        duration_ms=10.5
    )

    assert event.tool_name == "lookup_order"
    assert event.sequence == 1
    assert event.outcome_type == "success"


def test_trace_event_rejects_invalid_sequence():
    with pytest.raises(ValueError):
        TraceEvent(
            run_id="run-001",
            event_id="event-001",
            sequence=0,
            tool_name="lookup_order",
            arguments_redacted={},
            outcome_type="success"
        )


def test_trace_event_rejects_invalid_outcome():
    with pytest.raises(ValueError):
        TraceEvent(
            run_id="run-001",
            event_id="event-001",
            sequence=1,
            tool_name="lookup_order",
            arguments_redacted={},
            outcome_type="pending"
        )
def test_recorder_rejects_invalid_outcome(tmp_path):
    recorder = Recorder(tmp_path / "test.jsonl")

    with pytest.raises(ValueError):
        recorder.record_event(
            tool_name="test_tool",
            arguments={},
            outcome_type="pending",
            result={}
        )

    assert recorder.events == []

def test_recorder_rejects_non_serializable_data(tmp_path):
    recorder = Recorder(tmp_path / "test.jsonl")

    with pytest.raises(TypeError):
        recorder.record_event(
            tool_name="test_tool",
            arguments={},
            outcome_type="success",
            result={"data": object()}
        )

    assert recorder.events == []
    assert recorder.sequence == 0

def test_cli_handles_invalid_json(tmp_path, monkeypatch, capsys):
    invalid_file = tmp_path / "invalid.jsonl"
    invalid_file.write_text("invalid json", encoding="utf-8")

    monkeypatch.setattr(
        "sys.argv",
        ["asthra-verify", str(invalid_file)]
    )

    exit_code = main()

    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Invalid JSON on line 1" in captured.out

def test_trace_tool_decorator(tmp_path):
    recorder = Recorder(tmp_path / "decorator.jsonl")

    @recorder.trace_tool("lookup_order")
    def lookup_order(order_id):
        return {"order_id": order_id, "status": "paid"}

    result = lookup_order(order_id="ORD001")

    assert result["status"] == "paid"
    assert len(recorder.events) == 1
    assert recorder.events[0]["tool_name"] == "lookup_order"
    assert recorder.events[0]["outcome_type"] == "success"
    assert recorder.events[0]["arguments_redacted"]["order_id"] == "ORD001"


def test_context_manager_records_success(tmp_path):
    recorder = Recorder(tmp_path / "context.jsonl")

    with recorder.trace("lookup_order", {"order_id": "ORD001"}):
        result = {"status": "paid"}

    assert len(recorder.events) == 1
    assert recorder.events[0]["tool_name"] == "lookup_order"
    assert recorder.events[0]["outcome_type"] == "success"
    assert recorder.events[0]["duration_ms"] >= 0

def test_context_manager_records_error(tmp_path):
    recorder = Recorder(tmp_path / "context_error.jsonl")

    with pytest.raises(ValueError):
        with recorder.trace("lookup_order", {"order_id": "INVALID"}):
            raise ValueError("Order not found")

    assert len(recorder.events) == 1
    assert recorder.events[0]["outcome_type"] == "error"
    assert recorder.events[0]["error_code"] == "VALUEERROR"

def test_trace_event_generates_timestamp():
    from asthra_verify.models import TraceEvent

    event = TraceEvent(
        run_id="test-run",
        event_id="test-event",
        sequence=1,
        tool_name="lookup_order",
        arguments_redacted={},
        outcome_type="success"
    )

    assert event.timestamp is not None

def test_trace_event_timestamp_is_utc():
    import re
    from asthra_verify.models import TraceEvent

    event = TraceEvent(
        run_id="test-run",
        event_id="test-event",
        sequence=1,
        tool_name="lookup_order",
        arguments_redacted={},
        outcome_type="success"
    )

    pattern = r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$"

    assert re.match(pattern, event.timestamp)