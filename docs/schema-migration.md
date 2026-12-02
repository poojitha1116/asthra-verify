
# Trace Schema Migration Guide

## 1. Overview

Asthra Verify uses a versioned trace schema to record AI agent tool interactions.

The current schema version is `1.0`.

Trace events are validated using Pydantic before they are accepted during trace loading.

## 2. Current Trace Schema

Each trace event contains:

- `schema_version`: Version of the trace schema.
- `run_id`: Unique identifier for an execution run.
- `event_id`: Unique identifier for an event.
- `sequence`: Order of the event within a run.
- `tool_name`: Name of the executed tool.
- `timestamp`: UTC timestamp in ISO 8601 format.
- `arguments_redacted`: Tool arguments after sensitive data redaction.
- `outcome_type`: Either `success` or `error`.
- `result_redacted`: Recorded result.
- `error_code`: Error type, if the tool failed.
- `duration_ms`: Execution duration in milliseconds.

## 3. Schema Versioning

Every trace event includes a `schema_version` field.

The current version is `1.0`.

When the trace structure changes, the schema version should be updated appropriately.

## 4. Validation

Asthra Verify validates trace events using Pydantic.

Invalid JSON files and events that do not satisfy the required schema are rejected with a clear error message.

## 5. Backward Compatibility

Older trace files may not contain fields introduced in newer versions.

When adding new fields:

- Prefer optional fields with safe defaults where possible.
- Do not silently change the meaning of existing fields.
- Provide a migration path for incompatible changes.
- Preserve the original trace data when practical.

## 6. Security

Sensitive values such as passwords, tokens, API keys, secrets, and authorization values are redacted before trace data is stored.

Trace files should be checked before sharing publicly.

## 7. Future Improvements

- Support explicit migrations between schema versions.
- Add tests for older trace versions.
- Reject unsupported future schema versions.
- Document schema changes in release notes.
