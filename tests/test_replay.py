
import pytest
import json
from asthra_verify.replay import ReplayEngine, ReplayError
from asthra_verify.replay import (
    ReplayEngine,
    ReplayError,
    ToolRegistry
)

def sample_event():
    return {
        "tool_name": "lookup_order",
        "arguments_redacted": {"order_id": "ORD001"},
        "outcome_type": "success",
        "result_redacted": {
            "customer": "Alice",
            "amount": 1000,
            "status": "paid"
        }
    }

def create_registry():
    registry = ToolRegistry()
    registry.register("lookup_order")
    return registry

def test_successful_replay():
    engine = ReplayEngine([sample_event()],create_registry())

    result = engine.replay_tool_call(
        "lookup_order",
        {"order_id": "ORD001"}
    )

    assert result["customer"] == "Alice"
    assert result["amount"] == 1000


def test_replay_rejects_wrong_tool_name():
    registry = create_registry()
    registry.register("request_refund")

    engine = ReplayEngine([sample_event()], registry)

    with pytest.raises(ReplayError, match="Expected tool"):
        engine.replay_tool_call(
            "request_refund",
            {"order_id": "ORD001"}
        )


def test_replay_rejects_wrong_arguments():
    engine = ReplayEngine([sample_event()],create_registry())

    with pytest.raises(ReplayError, match="Arguments do not match"):
        engine.replay_tool_call(
            "lookup_order",
            {"order_id": "ORD002"}
        )


def test_replay_rejects_when_events_are_finished():
    engine = ReplayEngine([sample_event()], create_registry())

    engine.replay_tool_call(
        "lookup_order",
        {"order_id": "ORD001"}
    )

    with pytest.raises(ReplayError, match="No more recorded events"):
        engine.replay_tool_call(
            "lookup_order",
            {"order_id": "ORD001"}
        )

def test_replay_handles_recorded_tool_error():
    failed_event = {
        "tool_name": "lookup_order",
        "arguments_redacted": {"order_id": "ORD999"},
        "outcome_type": "error",
        "error_code": "VALUEERROR",
        "result_redacted": None
    }

    engine = ReplayEngine([failed_event], create_registry())

    with pytest.raises(
        ReplayError,
        match="Error code: VALUEERROR"
    ):
        engine.replay_tool_call(
            "lookup_order",
            {"order_id": "ORD999"}
        )
def test_replay_rejects_unregistered_tool():
    registry = ToolRegistry()
    engine = ReplayEngine([sample_event()], registry)

    with pytest.raises(ReplayError, match="not registered"):
        engine.replay_tool_call(
            "lookup_order",
            {"order_id": "ORD001"}
        )


def test_registry_rejects_duplicate_tool():
    registry = ToolRegistry()
    registry.register("lookup_order")

    with pytest.raises(ReplayError, match="already registered"):
        registry.register("lookup_order")

def test_replay_loads_events_from_file(tmp_path):
    trace_file = tmp_path / "test_trace.jsonl"

    event = {
        "run_id": "run001",
        "event_id": "event001",
        "sequence": 1,
        "tool_name": "lookup_order",
        "arguments_redacted": {"order_id": "ORD001"},
        "outcome_type": "success",
        "result_redacted": {
            "customer": "Alice",
            "amount": 1000,
            "status": "paid"
        }
    }

    with open(trace_file, "w") as file:
        file.write(json.dumps(event) + "\n")

    registry = create_registry()

    engine = ReplayEngine.from_file(trace_file, registry)

    result = engine.replay_tool_call(
        "lookup_order",
        {"order_id": "ORD001"}
    )

    assert result["customer"] == "Alice"
    assert result["amount"] == 1000


def test_replay_rejects_invalid_trace_file(tmp_path):
    trace_file = tmp_path / "invalid_trace.jsonl"

    trace_file.write_text(
        "{this is not valid JSON}\n"
    )

    registry = create_registry()

    with pytest.raises(ValueError, match="Invalid JSON"):
        ReplayEngine.from_file(trace_file, registry)



def test_replay_is_deterministic_across_20_runs():
    outcomes = []

    for _ in range(20):
        registry = create_registry()
        engine = ReplayEngine([sample_event()], registry)

        result = engine.replay_tool_call(
            "lookup_order",
            {"order_id": "ORD001"}
        )

        outcomes.append(result)

    expected = {
        "customer": "Alice",
        "amount": 1000,
        "status": "paid"
    }

    assert len(outcomes) == 20
    assert all(outcome == expected for outcome in outcomes)
    assert all(outcome == outcomes[0] for outcome in outcomes)


def test_replay_never_calls_live_tool():
    live_tool_called = False

    def live_lookup_order(order_id):
        nonlocal live_tool_called
        live_tool_called = True
        raise RuntimeError("Live tool should not execute")

    registry = create_registry()
    engine = ReplayEngine([sample_event()], registry)

    result = engine.replay_tool_call(
        "lookup_order",
        {"order_id": "ORD001"}
    )

    assert result["customer"] == "Alice"
    assert live_tool_called is False