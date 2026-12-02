
import json
import uuid
import time
from pathlib import Path
from .models import TraceEvent
from functools import wraps
from contextlib import contextmanager

def redact_data(data):
    """Hide sensitive values in dictionaries and lists."""

    sensitive_words = [
        "password",
        "token",
        "secret",
        "api_key",
        "authorization"
    ]

    if isinstance(data, dict):
        cleaned_data = {}

        for key, value in data.items():
            key_name = str(key).lower().replace("-", "_")

            if any(word in key_name for word in sensitive_words):
                cleaned_data[key] = "[REDACTED]"
            else:
                cleaned_data[key] = redact_data(value)

        return cleaned_data

    if isinstance(data, list):
        return [redact_data(item) for item in data]

    return data


class Recorder:

    def __init__(self, file_path="traces.jsonl"):
        self.file_path = Path(file_path)
        self.run_id = str(uuid.uuid4())
        self.sequence = 0
        self.events = []

    def record_event(
        self,
        tool_name,
        arguments,
        outcome_type,
        result,
        error_code=None,
        duration_ms=None
    ):
        next_sequence = self.sequence + 1

        validated_event = TraceEvent(
            schema_version="1.0",
            run_id=self.run_id,
            event_id=str(uuid.uuid4()),
            sequence=next_sequence,
            tool_name=tool_name,
            arguments_redacted=redact_data(arguments),
            outcome_type=outcome_type,
            result_redacted=redact_data(result),
            error_code=error_code,
            duration_ms=duration_ms
    )

        event = validated_event.model_dump()


        json_line = json.dumps(event) + "\n"

        with self.file_path.open("a", encoding="utf-8") as file:
            file.write(json_line)
        self.sequence = next_sequence
        self.events.append(event)

    def record_tool_call(self, tool_name, tool_function, arguments):
        start_time = time.perf_counter()

        try:
            result = tool_function(**arguments)

            duration_ms = round(
                (time.perf_counter() - start_time) * 1000, 2
            )

            self.record_event(
                tool_name=tool_name,
                arguments=arguments,
                outcome_type="success",
                result=result,
                duration_ms=duration_ms
            )

            return result

        except Exception as error:
            duration_ms = round(
                (time.perf_counter() - start_time) * 1000, 2
            )

            self.record_event(
                tool_name=tool_name,
                arguments=arguments,
                outcome_type="error",
                result=None,
                error_code=type(error).__name__.upper(),
                duration_ms=duration_ms
            )

            raise
    @contextmanager
    def trace(self, tool_name, arguments):
        start_time = time.perf_counter()

        try:
            yield

            duration_ms = round(
                (time.perf_counter() - start_time) * 1000, 2
            )

            self.record_event(
                tool_name=tool_name,
                arguments=arguments,
                outcome_type="success",
                result=None,
                duration_ms=duration_ms
            )

        except Exception as error:
            duration_ms = round(
                (time.perf_counter() - start_time) * 1000, 2
            )

            self.record_event(
                tool_name=tool_name,
                arguments=arguments,
                outcome_type="error",
                result=None,
                error_code=type(error).__name__.upper(),
                duration_ms=duration_ms
            )

            raise
    def trace_tool(self, tool_name):
        def decorator(tool_function):

            @wraps(tool_function)
            def wrapper(*args, **kwargs):
                return self.record_tool_call(
                    tool_name,
                    tool_function,
                    kwargs
                )

            return wrapper

        return decorator

def load_traces(file_path):
    """Read and validate JSONL trace events."""

    events = []

    with open(file_path, "r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):

            if not line.strip():
                continue

            try:
                event_data = json.loads(line)

            except json.JSONDecodeError as error:
                raise ValueError(
                    f"Invalid JSON on line {line_number}"
                ) from error

            try:
                validated_event = TraceEvent.model_validate(event_data)
                events.append(validated_event.model_dump())

            except Exception as error:
                raise ValueError(
                    f"Invalid trace event on line {line_number}: {error}"
                ) from error

    return events
