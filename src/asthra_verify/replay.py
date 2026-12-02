from asthra_verify.recorder import load_traces
class ReplayError(Exception):
    """Raised when a replay operation cannot be completed."""
    pass


class ToolRegistry:
    def __init__(self):
        self.tools = {}

    def register(self, tool_name):
        if tool_name in self.tools:
            raise ReplayError(
                f"Tool '{tool_name}' is already registered"
            )

        self.tools[tool_name] = True

    def is_registered(self, tool_name):
        return tool_name in self.tools
class ReplayEngine:
    def __init__(self, recorded_events, registry):
        self.recorded_events = recorded_events
        self.registry = registry
        self.current_index = 0

    @classmethod
    def from_file(cls, file_path, registry):
        recorded_events = load_traces(file_path)
        return cls(recorded_events, registry)
    def replay_tool_call(self, tool_name, arguments):
        if not self.registry.is_registered(tool_name):
            raise ReplayError(
                f"Tool '{tool_name}' is not registered"
            )

        if self.current_index >= len(self.recorded_events):
            raise ReplayError("No more recorded events available")

        event = self.recorded_events[self.current_index]

        if event["tool_name"] != tool_name:
            raise ReplayError(
                f"Expected tool '{event['tool_name']}', "
                f"but received '{tool_name}'"
            )

        if event["arguments_redacted"] != arguments:
            raise ReplayError(
                f"Arguments do not match for tool '{tool_name}'"
            )

        self.current_index += 1

        if event["outcome_type"] == "error":
            raise ReplayError(
                f"Recorded tool '{tool_name}' failed. "
                f"Error code: {event.get('error_code')}"
            )

        return event.get("result_redacted")