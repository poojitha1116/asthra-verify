import argparse

from asthra_verify.recorder import load_traces
from asthra_verify.regression import (
    compare_traces,
    save_regression_report,
)


def main():
    parser = argparse.ArgumentParser(
        description="Asthra Verify - Trace Viewer and Regression Checker"
    )

    parser.add_argument(
        "trace_file",
        help="Path to the baseline JSONL trace file",
    )

    parser.add_argument(
        "--compare",
        help="Path to the candidate JSONL trace file",
    )

    parser.add_argument(
        "--report",
        help="Path where the JSON regression report should be saved",
    )

    args = parser.parse_args()

    if args.report and not args.compare:
        parser.error("--report requires --compare")

    try:
        events = load_traces(args.trace_file)

        # Regression comparison mode
        if args.compare:
            candidate_events = load_traces(args.compare)

            result = compare_traces(events, candidate_events)

            print("\n===== ASTHRA VERIFY REGRESSION REPORT =====")

            if result["passed"]:
                print("Result: PASS")
                print("No differences found.")
            else:
                print("Result: FAIL")
                print("Differences found:")

                for difference in result["differences"]:
                    print(f"- {difference['message']}")

            if args.report:
                saved_path = save_regression_report(
                    result,
                    args.report,
                )
                print(f"\nJSON report saved to: {saved_path}")

            print("\n===== END OF REGRESSION REPORT =====")

            return 0 if result["passed"] else 1

        # Original trace viewer mode
        print("\n===== ASTHRA VERIFY TRACE VIEWER =====")

        for event in events:
            print(f"\nSequence: {event['sequence']}")
            print(f"Tool: {event['tool_name']}")
            print(f"Outcome: {event['outcome_type']}")
            print(f"Duration: {event['duration_ms']} ms")
            print(f"Error: {event['error_code']}")

        print("\n===== END OF TRACE =====")
        return 0

    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())