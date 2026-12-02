import argparse

from asthra_verify.recorder import load_traces


def main():
    parser = argparse.ArgumentParser(
        description="Asthra Verify - Trace Viewer"
    )

    parser.add_argument(
        "trace_file",
        help="Path to the JSONL trace file"
    )

    args = parser.parse_args()

    try:
        events = load_traces(args.trace_file)

    except (ValueError, OSError) as error:
        print(f"Error: {error}")
        return 1

    print("\n===== ASTHRA VERIFY TRACE VIEWER =====")

    for event in events:
        print(f"\nSequence: {event['sequence']}")
        print(f"Tool: {event['tool_name']}")
        print(f"Outcome: {event['outcome_type']}")
        print(f"Duration: {event['duration_ms']} ms")
        print(f"Error: {event['error_code']}")

    print("\n===== END OF TRACE =====")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())