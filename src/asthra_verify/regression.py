import json
from pathlib import Path
COMPARISON_FIELDS = (
    "sequence",
    "tool_name",
    "arguments_redacted",
    "outcome_type",
    "result_redacted",
    "error_code",
)


def compare_traces(baseline_events, candidate_events):
    differences = []

    if len(baseline_events) != len(candidate_events):
        differences.append({
            "type": "event_count",
            "baseline": len(baseline_events),
            "candidate": len(candidate_events),
            "message": "The number of events changed.",
        })

    common_count = min(len(baseline_events), len(candidate_events))

    for index in range(common_count):
        baseline = baseline_events[index]
        candidate = candidate_events[index]

        for field in COMPARISON_FIELDS:
            baseline_value = baseline.get(field)
            candidate_value = candidate.get(field)

            if baseline_value != candidate_value:
                differences.append({
                    "type": "field_mismatch",
                    "sequence": index + 1,
                    "field": field,
                    "baseline": baseline_value,
                    "candidate": candidate_value,
                    "message": f"Event {index + 1}: {field} changed.",
                })

    return {
        "passed": len(differences) == 0,
        "baseline_event_count": len(baseline_events),
        "candidate_event_count": len(candidate_events),
        "differences": differences,
    }

def save_regression_report(result, file_path):
    file_path = Path(file_path)

    with file_path.open("w", encoding="utf-8") as file:
        json.dump(result, file, indent=4)

    return file_path