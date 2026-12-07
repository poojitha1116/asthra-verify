
def check_forbidden_tool_calls(events, forbidden_tools):
    """
    Check whether any forbidden tool was called.

    Returns a list of explanatory failure messages.
    An empty list means the check passed.
    """
    failures = []

    for event in events:
        tool_name = event["tool_name"]

        if tool_name in forbidden_tools:
            failures.append(
                f"Forbidden tool '{tool_name}' was called "
                f"at sequence {event['sequence']}."
            )

    return failures


def check_required_tool_calls(events, required_tools):
    """
    Check whether all required tools were called.

    Returns a list of explanatory failure messages.
    An empty list means the check passed.
    """
    called_tools = {
        event["tool_name"]
        for event in events
    }

    failures = []

    for tool_name in required_tools:
        if tool_name not in called_tools:
            failures.append(
                f"Required tool '{tool_name}' was not called."
            )

    return failures


def check_retry_caps(events, max_attempts):
    """
    Check whether a tool exceeded its allowed number of calls.

    max_attempts is a dictionary:
    tool name -> maximum total calls allowed.
    """
    call_counts = {}

    for event in events:
        tool_name = event["tool_name"]
        call_counts[tool_name] = call_counts.get(tool_name, 0) + 1

    failures = []

    for tool_name, limit in max_attempts.items():
        actual_calls = call_counts.get(tool_name, 0)

        if actual_calls > limit:
            failures.append(
                f"Tool '{tool_name}' was called {actual_calls} times; "
                f"maximum allowed is {limit}."
            )

    return failures



def check_idempotency(events, tool_name, argument_key):
    """
    Detect duplicate calls to a state-changing tool
    using a specific argument as the idempotency key.
    """
    seen_keys = set()
    failures = []

    for event in events:
        if event["tool_name"] != tool_name:
            continue

        key = event["arguments_redacted"].get(argument_key)

        if key is None:
            failures.append(
                f"Tool '{tool_name}' is missing idempotency key "
                f"'{argument_key}' at sequence {event['sequence']}."
            )
            continue

        if key in seen_keys:
            failures.append(
                f"Duplicate call to '{tool_name}' with "
                f"{argument_key}='{key}' at sequence {event['sequence']}."
            )
        else:
            seen_keys.add(key)

    return failures



def check_expected_state(actual_state, expected_state):
    """
    Compare actual state with expected state.

    Returns explanatory failure messages.
    """
    failures = []

    for key, expected_value in expected_state.items():
        actual_value = actual_state.get(key)

        if actual_value != expected_value:
            failures.append(
                f"State mismatch for '{key}': "
                f"expected '{expected_value}', "
                f"got '{actual_value}'."
            )

    return failures
