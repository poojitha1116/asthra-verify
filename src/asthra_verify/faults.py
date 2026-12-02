import time
from typing import Literal

from pydantic import BaseModel, Field


class FaultRule(BaseModel):
    """Configuration for one controlled tool failure."""

    fault_type: Literal[
        "timeout",
        "exception",
        "malformed_json",
        "empty_payload",
        "delayed_response",
    ]

    tool_name: str | None = None

    delay_seconds: float | None = Field(
        default=None,
        ge=0,
        le=2,
    )

    call_number: int | None = Field(
        default=None,
        ge=1,
    )

class InjectedTimeoutError(TimeoutError):
    """Raised when a timeout is deliberately injected for testing."""
class FaultInjector:
    """Find and validate fault rules for tool calls."""

    def __init__(self, rules: list[FaultRule]):
        self.rules = rules

    def find_fault(self, tool_name: str, call_number: int):
        matching_rules = []

        for rule in self.rules:
            tool_matches = (
                rule.tool_name is None
                or rule.tool_name == tool_name
            )

            call_matches = (
                rule.call_number is None
                or rule.call_number == call_number
            )

            if tool_matches and call_matches:
                matching_rules.append(rule)

        if len(matching_rules) > 1:
            raise ValueError(
                f"Multiple fault rules match tool "
                f"'{tool_name}' on call {call_number}"
            )

        if len(matching_rules) == 1:
            return matching_rules[0]

        return None
    def _apply_response_fault(self, rule, result):
        if rule.fault_type == "empty_payload":
            return None

        if rule.fault_type == "malformed_json":
            return '{"status": "success"'

        if rule.fault_type == "delayed_response":
            delay = (
                rule.delay_seconds
                if rule.delay_seconds is not None
                else 0.1
            )
            time.sleep(delay)
            return result

        return result
    def apply_fault(self, tool_name: str, call_number: int, result=None):
        rule = self.find_fault(tool_name, call_number)

        if rule is None:
            return result

        if rule.fault_type == "exception":
            raise RuntimeError("Injected exception for testing")

        if rule.fault_type == "timeout":
            raise InjectedTimeoutError("Injected timeout for testing")

        return self._apply_response_fault(rule, result)

    def execute_tool(
        self,
        tool_name: str,
        call_number: int,
        tool_function,
        *args,
        **kwargs,
    ):
        rule = self.find_fault(tool_name, call_number)

        if rule and rule.fault_type == "timeout":
            raise InjectedTimeoutError("Injected timeout for testing")

        if rule and rule.fault_type == "exception":
            raise RuntimeError("Injected exception for testing")

        result = tool_function(*args, **kwargs)

        if rule is None:
            return result

        return self._apply_response_fault(rule, result)
    def execute_with_retries(
        self,
        tool_name,
        tool_function,
        max_attempts=3,
        *args,
        **kwargs,
    ):
        if max_attempts < 1:
            raise ValueError("max_attempts must be at least 1")
        for attempt in range(1, max_attempts + 1):
            try:
                return self.execute_tool(
                    tool_name,
                    attempt,
                    tool_function,
                    *args,
                    **kwargs,
                )
            except InjectedTimeoutError:
                if attempt == max_attempts:
                    raise