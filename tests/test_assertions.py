
from asthra_verify.assertions import(
    check_forbidden_tool_calls,
    check_required_tool_calls,
    check_idempotency,
    check_expected_state,
    check_retry_caps,
)


def test_forbidden_tool_was_called():
    events = [
        {
            "tool_name": "lookup_order",
            "sequence": 1,
        },
        {
            "tool_name": "request_refund",
            "sequence": 2,
        },
    ]

    failures = check_forbidden_tool_calls(
        events,
        ["request_refund"],
    )

    assert len(failures) == 1
    assert "request_refund" in failures[0]


def test_forbidden_tool_was_not_called():
    events = [
        {
            "tool_name": "lookup_order",
            "sequence": 1,
        },
    ]

    failures = check_forbidden_tool_calls(
        events,
        ["request_refund"],
    )

    assert failures == []


def test_required_tools_were_called():
    events = [
        {"tool_name": "lookup_order", "sequence": 1},
        {"tool_name": "send_notification", "sequence": 2},
    ]

    failures = check_required_tool_calls(
        events,
        ["lookup_order", "send_notification"],
    )

    assert failures == []


def test_required_tool_was_missing():
    events = [
        {"tool_name": "lookup_order", "sequence": 1},
    ]

    failures = check_required_tool_calls(
        events,
        ["lookup_order", "send_notification"],
    )

    assert len(failures) == 1
    assert "send_notification" in failures[0]



from asthra_verify.assertions import check_retry_caps


def test_retry_count_within_limit():
    events = [
        {"tool_name": "lookup_order", "sequence": 1},
        {"tool_name": "lookup_order", "sequence": 2},
        {"tool_name": "lookup_order", "sequence": 3},
    ]

    failures = check_retry_caps(
        events,
        {"lookup_order": 3},
    )

    assert failures == []


def test_retry_count_exceeds_limit():
    events = [
        {"tool_name": "lookup_order", "sequence": 1},
        {"tool_name": "lookup_order", "sequence": 2},
        {"tool_name": "lookup_order", "sequence": 3},
        {"tool_name": "lookup_order", "sequence": 4},
    ]

    failures = check_retry_caps(
        events,
        {"lookup_order": 3},
    )

    assert len(failures) == 1
    assert "4 times" in failures[0]
    assert "maximum allowed is 3" in failures[0]



def test_idempotency_allows_different_orders():
    events = [
        {
            "tool_name": "request_refund",
            "sequence": 1,
            "arguments_redacted": {"order_id": "ORD001"},
        },
        {
            "tool_name": "request_refund",
            "sequence": 2,
            "arguments_redacted": {"order_id": "ORD002"},
        },
    ]

    failures = check_idempotency(
        events, "request_refund", "order_id"
    )

    assert failures == []


def test_idempotency_detects_duplicate_refund():
    events = [
        {
            "tool_name": "request_refund",
            "sequence": 1,
            "arguments_redacted": {"order_id": "ORD001"},
        },
        {
            "tool_name": "request_refund",
            "sequence": 2,
            "arguments_redacted": {"order_id": "ORD001"},
        },
    ]

    failures = check_idempotency(
        events, "request_refund", "order_id"
    )

    assert len(failures) == 1
    assert "ORD001" in failures[0]


def test_idempotency_detects_missing_key():
    events = [
        {
            "tool_name": "request_refund",
            "sequence": 1,
            "arguments_redacted": {},
        },
    ]

    failures = check_idempotency(
        events, "request_refund", "order_id"
    )

    assert len(failures) == 1
    assert "missing idempotency key" in failures[0]



def test_expected_state_matches():
    actual_state = {
        "status": "refunded",
        "refunded": True,
    }

    expected_state = {
        "status": "refunded",
        "refunded": True,
    }

    failures = check_expected_state(
        actual_state, expected_state
    )

    assert failures == []


def test_expected_state_detects_mismatch():
    actual_state = {
        "status": "paid",
        "refunded": False,
    }

    expected_state = {
        "status": "refunded",
        "refunded": True,
    }

    failures = check_expected_state(
        actual_state, expected_state
    )

    assert len(failures) == 2
    assert "status" in failures[0]
    assert "refunded" in failures[1]
