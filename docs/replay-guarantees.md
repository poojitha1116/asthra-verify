
# Replay Guarantees and Limitations

## 1. What replay guarantees

Asthra Verify currently supports deterministic, tool-level replay.

- Replay uses previously recorded tool events.
- It checks that the requested tool name matches the recorded tool.
- It checks that the supplied arguments match the recorded arguments.
- It returns the recorded result instead of executing the real tool.
- It raises an explicit error when a tool is not registered, arguments do not match, or no recorded event remains.
- Recorded tool errors are reported as ReplayError.

## 2. What replay does not guarantee

Asthra Verify does not currently guarantee full AI-agent replay.

Full agent behavior can vary because of:

- Different LLM responses.
- Randomness in model generation.
- Changes in the system clock.
- Environment or dependency changes.
- Different tool-call ordering.
- Changes in external service state.

These factors are not fully controlled by the current replay engine.

## 3. Safety boundary

Replay must not execute live tools or perform real-world side effects.

The current ToolRegistry is a name-based allowlist. It does not store or execute live tool functions. Replay returns recorded outcomes only.

## 4. Known limitations

- Argument matching uses exact comparison with recorded, redacted arguments. Sensitive values may therefore prevent a normal argument match.
- Recorded errors are represented by ReplayError; the original exception type is not recreated.
- A fake clock and full environment control are not currently implemented.

## 5. Current guarantee

The current guarantee is:

"Given the same recorded events and matching tool calls, Asthra Verify returns the same recorded tool outcomes without invoking live tools."
