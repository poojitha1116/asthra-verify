
from typing import Any, Literal
from datetime import datetime, timezone

from pydantic import BaseModel, Field


def get_utc_timestamp():
    """Return the current UTC time in normalized ISO 8601 format."""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


class TraceEvent(BaseModel):
    schema_version: str = "1.0"
    run_id: str
    event_id: str
    sequence: int = Field(gt=0)
    tool_name: str

    timestamp: str = Field(default_factory=get_utc_timestamp)

    arguments_redacted: dict[str, Any]
    outcome_type: Literal["success", "error"]
    result_redacted: Any = None

    error_code: str | None = None
    duration_ms: float | None = Field(default=None, ge=0)
