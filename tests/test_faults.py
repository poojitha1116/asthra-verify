
import pytest
from pydantic import ValidationError
from asthra_verify.faults import FaultInjector, FaultRule
from asthra_verify.faults import FaultRule


def test_valid_fault_rule():
    rule = FaultRule(
        fault_type="timeout",
        tool_name="lookup_order",
        call_number=1,
    )

    assert rule.fault_type == "timeout"
    assert rule.tool_name == "lookup_order"
    assert rule.call_number == 1


def test_all_five_fault_types_are_valid():
    fault_types = [
        "timeout",
        "exception",
        "malformed_json",
        "empty_payload",
        "delayed_response",
    ]

    for fault_type in fault_types:
        rule = FaultRule(fault_type=fault_type)
        assert rule.fault_type == fault_type


def test_invalid_fault_type_is_rejected():
    with pytest.raises(ValidationError):
        FaultRule(fault_type="unknown")


def test_call_number_must_be_positive():
    with pytest.raises(ValidationError):
        FaultRule(
            fault_type="timeout",
            call_number=0,
        )


def test_matching_tool_and_call():
    rules = [
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
            call_number=2,
        )
    ]

    injector = FaultInjector(rules)

    result = injector.find_fault("lookup_order", 2)

    assert result.fault_type == "timeout"


def test_wildcard_rule_matches_any_tool():
    rules = [
        FaultRule(fault_type="exception")
    ]

    injector = FaultInjector(rules)

    result = injector.find_fault("lookup_order", 1)

    assert result.fault_type == "exception"


def test_no_matching_rule_returns_none():
    rules = [
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
        )
    ]

    injector = FaultInjector(rules)

    assert injector.find_fault("send_notification", 1) is None


def test_multiple_matching_rules_raise_error():
    rules = [
        FaultRule(fault_type="timeout"),
        FaultRule(fault_type="exception"),
    ]

    injector = FaultInjector(rules)

    with pytest.raises(ValueError, match="Multiple fault rules"):
        injector.find_fault("lookup_order", 1)

def test_exception_fault_is_injected():
    injector = FaultInjector([
        FaultRule(fault_type="exception")
    ])

    with pytest.raises(RuntimeError, match="Injected exception"):
        injector.apply_fault("lookup_order", 1)


def test_no_matching_fault_returns_original_result():
    injector = FaultInjector([])

    result = injector.apply_fault(
        "lookup_order",
        1,
        result={"status": "success"},
    )

    assert result == {"status": "success"}


def test_empty_payload_fault_returns_none():
    injector = FaultInjector([
        FaultRule(fault_type="empty_payload")
    ])

    result = injector.apply_fault(
        "lookup_order",
        1,
        result={"status": "success"},
    )

    assert result is None


def test_empty_payload_does_not_affect_other_calls():
    injector = FaultInjector([
        FaultRule(
            fault_type="empty_payload",
            tool_name="lookup_order",
        )
    ])

    result = injector.apply_fault(
        "send_notification",
        1,
        result={"status": "sent"},
    )

    assert result == {"status": "sent"}

def test_malformed_json_fault_returns_invalid_json():
    injector = FaultInjector([
        FaultRule(fault_type="malformed_json")
    ])

    result = injector.apply_fault(
        "lookup_order",
        1,
        result={"status": "success"},
    )

    import json

    with pytest.raises(json.JSONDecodeError):
        json.loads(result)

def test_timeout_fault_is_injected():
    injector = FaultInjector([
        FaultRule(fault_type="timeout")
    ])

    with pytest.raises(TimeoutError, match="Injected timeout"):
        injector.apply_fault("lookup_order", 1)

def test_delay_cannot_exceed_two_seconds():
    with pytest.raises(ValidationError):
        FaultRule(
            fault_type="delayed_response",
            delay_seconds=3,
        )

def test_delayed_response_uses_configured_delay(monkeypatch):
    import asthra_verify.faults as faults_module

    recorded_delays = []

    def fake_sleep(seconds):
        recorded_delays.append(seconds)

    monkeypatch.setattr(faults_module.time, "sleep", fake_sleep)

    injector = FaultInjector([
        FaultRule(
            fault_type="delayed_response",
            delay_seconds=0.5,
        )
    ])

    result = injector.apply_fault(
        "lookup_order",
        1,
        result={"status": "success"},
    )

    assert result == {"status": "success"}
    assert recorded_delays == [0.5]

def test_timeout_does_not_execute_tool():
    injector = FaultInjector([
        FaultRule(fault_type="timeout")
    ])

    executed = []

    def fake_tool():
        executed.append(True)
        return {"status": "success"}

    with pytest.raises(TimeoutError):
        injector.execute_tool(
            "lookup_order",
            1,
            fake_tool,
        )

    assert executed == []


def test_exception_does_not_execute_tool():
    injector = FaultInjector([
        FaultRule(fault_type="exception")
    ])

    executed = []

    def fake_tool():
        executed.append(True)
        return {"status": "success"}

    with pytest.raises(RuntimeError):
        injector.execute_tool(
            "lookup_order",
            1,
            fake_tool,
        )

    assert executed == []

def test_normal_execution_without_fault():
    injector = FaultInjector([])

    result = injector.execute_tool(
        "lookup_order",
        1,
        lambda: {"status": "success"},
    )

    assert result == {"status": "success"}

def test_empty_payload_through_execute_tool():
    injector = FaultInjector([
        FaultRule(fault_type="empty_payload")
    ])

    result = injector.execute_tool(
        "lookup_order",
        1,
        lambda: {"status": "success"},
    )

    assert result is None


def test_malformed_json_through_execute_tool():
    import json

    injector = FaultInjector([
        FaultRule(fault_type="malformed_json")
    ])

    result = injector.execute_tool(
        "lookup_order",
        1,
        lambda: {"status": "success"},
    )

    with pytest.raises(json.JSONDecodeError):
        json.loads(result)


def test_delayed_response_through_execute_tool(monkeypatch):
    import asthra_verify.faults as faults_module

    delays = []

    def fake_sleep(seconds):
        delays.append(seconds)

    monkeypatch.setattr(faults_module.time, "sleep", fake_sleep)

    injector = FaultInjector([
        FaultRule(
            fault_type="delayed_response",
            delay_seconds=0.5,
        )
    ])

    result = injector.execute_tool(
        "lookup_order",
        1,
        lambda: {"status": "success"},
    )

    assert result == {"status": "success"}
    assert delays == [0.5]

def test_fault_applies_only_to_matching_call():
    injector = FaultInjector([
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
            call_number=2,
        )
    ])

    # First call should execute normally.
    result = injector.execute_tool(
        "lookup_order",
        1,
        lambda: {"status": "success"},
    )
    assert result == {"status": "success"}

    # Second call should trigger the timeout.
    with pytest.raises(TimeoutError):
        injector.execute_tool(
            "lookup_order",
            2,
            lambda: {"status": "success"},
        )

def test_fault_applies_only_to_matching_tool():
    injector = FaultInjector([
        FaultRule(
            fault_type="exception",
            tool_name="lookup_order",
        )
    ])

    # Another tool should execute normally.
    result = injector.execute_tool(
        "send_notification",
        1,
        lambda: {"status": "sent"},
    )
    assert result == {"status": "sent"}

    # The configured tool should trigger the exception.
    with pytest.raises(RuntimeError):
        injector.execute_tool(
            "lookup_order",
            1,
            lambda: {"status": "success"},
        )

def test_retry_recovers_after_temporary_timeout():
    injector = FaultInjector([
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
            call_number=1,
        )
    ])

    attempts = []

    def fake_tool():
        attempts.append(1)
        return {"status": "success"}

    result = injector.execute_with_retries(
        "lookup_order",
        fake_tool,
        max_attempts=3,
    )

    assert result == {"status": "success"}
    assert len(attempts) == 1


def test_retry_stops_after_max_attempts():
    injector = FaultInjector([
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
            call_number=1,
        ),
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
            call_number=2,
        ),
        FaultRule(
            fault_type="timeout",
            tool_name="lookup_order",
            call_number=3,
        ),
    ])

    with pytest.raises(TimeoutError):
        injector.execute_with_retries(
            "lookup_order",
            lambda: {"status": "success"},
            max_attempts=3,
        )

def test_retry_rejects_zero_attempts():
    injector = FaultInjector([])

    with pytest.raises(ValueError, match="at least 1"):
        injector.execute_with_retries(
            "lookup_order",
            lambda: {"status": "success"},
            max_attempts=0,
        )

def test_retry_rejects_negative_attempts():
    injector = FaultInjector([])

    with pytest.raises(ValueError, match="at least 1"):
        injector.execute_with_retries(
            "lookup_order",
            lambda: {"status": "success"},
            max_attempts=-2,
        )

def test_retry_does_not_retry_other_exceptions():
    injector = FaultInjector([
        FaultRule(
            fault_type="exception",
            tool_name="lookup_order",
            call_number=1,
        )
    ])

    with pytest.raises(RuntimeError):
        injector.execute_with_retries(
            "lookup_order",
            lambda: {"status": "success"},
            max_attempts=3,
        )

def test_real_tool_timeout_is_not_retried():
    injector = FaultInjector([])
    attempts = []

    def failing_tool():
        attempts.append(1)
        raise TimeoutError("Real tool timeout")

    with pytest.raises(TimeoutError, match="Real tool timeout"):
        injector.execute_with_retries(
            "lookup_order",
            failing_tool,
            max_attempts=3,
        )

    assert len(attempts) == 1
    