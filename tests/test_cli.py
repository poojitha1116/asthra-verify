from asthra_verify import cli


def make_event(**overrides):
    event = {
        "sequence": 1,
        "tool_name": "lookup_order",
        "arguments_redacted": {"order_id": "ORD001"},
        "outcome_type": "success",
        "result_redacted": {"status": "paid"},
        "error_code": None,
    }
    event.update(overrides)
    return event


def test_cli_regression_pass(monkeypatch, capsys):
    baseline = [make_event()]
    candidate = [make_event()]

    monkeypatch.setattr(
        "sys.argv",
        ["cli.py", "baseline.jsonl", "--compare", "candidate.jsonl"],
    )

    monkeypatch.setattr(
        cli,
        "load_traces",
        lambda path: baseline if path == "baseline.jsonl" else candidate,
    )

    exit_code = cli.main()

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Result: PASS" in captured.out


def test_cli_regression_fail(monkeypatch, capsys):
    baseline = [make_event()]
    candidate = [make_event(result_redacted={"status": "refunded"})]

    monkeypatch.setattr(
        "sys.argv",
        ["cli.py", "baseline.jsonl", "--compare", "candidate.jsonl"],
    )

    monkeypatch.setattr(
        cli,
        "load_traces",
        lambda path: baseline if path == "baseline.jsonl" else candidate,
    )

    exit_code = cli.main()

    captured = capsys.readouterr()

    assert exit_code == 1
    assert "Result: FAIL" in captured.out
    assert "result_redacted changed" in captured.out


def test_cli_saves_json_report(monkeypatch, tmp_path, capsys):
    baseline = [make_event()]
    candidate = [make_event()]

    report_path = tmp_path / "report.json"

    monkeypatch.setattr(
        "sys.argv",
        [
            "cli.py",
            "baseline.jsonl",
            "--compare",
            "candidate.jsonl",
            "--report",
            str(report_path),
        ],
    )

    monkeypatch.setattr(
        cli,
        "load_traces",
        lambda path: baseline if path == "baseline.jsonl" else candidate,
    )

    exit_code = cli.main()

    assert exit_code == 0
    assert report_path.exists()
    assert '"passed": true' in report_path.read_text(encoding="utf-8")