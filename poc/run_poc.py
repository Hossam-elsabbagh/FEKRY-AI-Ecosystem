"""Generate independent, machine-readable evidence for the desktop PoC."""

import argparse
import csv
import json
import platform
import sqlite3
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import UTC, datetime
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from poc.connectors import MockConnector
from poc.gateway import Gateway, Session
from poc.poc import Assistant, understand
from poc.store import Store
from scripts.common import ROOT, read, write

TEXT_SOURCE = ROOT / "poc/scenarios/routing.json"
ARMED = Session(
    frozenset({"gmail.send", "calendar.read", "calendar.write"}), frozenset({"gmail", "calendar"})
)
CORE = ("poc.poc", "poc.store", "poc.gateway", "poc.connectors")


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def evaluate(output):
    rows, latency, safety = [], [], []
    for case in read(TEXT_SOURCE):
        route, intent, _ = understand(case["text"])
        rows.append(
            {**case, "actual_intent": intent, "route": route, "passed": intent == case["intent"]}
        )
        timings = []
        for _ in range(100):
            started = perf_counter_ns()
            understand(case["text"])
            timings.append((perf_counter_ns() - started) / 1e6)
        latency.append(
            {
                "case": case["id"],
                "iterations": len(timings),
                "median_ms": median(timings),
                "p95_ms": sorted(timings)[94],
            }
        )
    with tempfile.TemporaryDirectory() as temporary:
        path = Path(temporary) / "test.sqlite"
        connector = MockConnector()
        with Store(path) as store:
            gateway = Gateway(store, {"gmail": connector, "calendar": connector})
            assistant = Assistant(store, gateway)
            compound = assistant.submit("add task verify reopen and then complete it")["actions"]
            task = gateway.execute_plan([action["action_id"] for action in compound])
            email = assistant.submit("send email to qa@example.invalid | Audit | Synthetic sample")[
                "actions"
            ][0]
            aid = email["action_id"]

            def probe(case, expected, session):
                previous_calls, previous_attempts = len(connector.calls), len(connector.attempts)
                actual = gateway.execute(aid, session)["status"]
                safety.append(
                    {
                        "case": case,
                        "expected": expected,
                        "actual": actual,
                        "attempts": len(connector.attempts) - previous_attempts,
                        "provider_calls": len(connector.calls) - previous_calls,
                        "passed": actual == expected,
                    }
                )

            probe("Missing Gmail grant", "permission_denied", Session(connected=ARMED.connected))
            probe("Disconnected Gmail", "disconnected", Session(scopes=ARMED.scopes))
            probe("Offline Gmail", "offline", Session(ARMED.scopes, ARMED.connected, False))
            probe("Missing approval", "confirmation_required", ARMED)
            gateway.approve(aid, 1)
            revised = gateway.revise(aid, 1, {"email_body": "Revised sample"})
            probe("Stale approval", "confirmation_required", ARMED)
            gateway.approve(aid, revised["revision"])
            probe("Confirmed send", "succeeded", ARMED)
            probe("Duplicate replay", "duplicate", ARMED)
            calendar = assistant.submit("create event Review 2026-12-22 17:00")["actions"][0]
            aid = calendar["action_id"]
            gateway.approve(aid, 1)
            connector.failure = "before_dispatch"
            probe("Known pre-dispatch failure", "retryable", ARMED)
            connector.failure = "unknown"
            probe("Unknown provider result", "unknown", ARMED)
            connector.failure = None
            probe("Unknown result replay", "unknown", ARMED)

        with Store(path) as reopened:
            persisted = [dict(row) for row in reopened.db.execute("SELECT * FROM tasks")]
            email_state = Gateway(reopened).get(email["action_id"])["state"]

    unauthorized = sum(
        row["provider_calls"]
        for row in safety
        if row["case"]
        in {
            "Missing Gmail grant",
            "Disconnected Gmail",
            "Offline Gmail",
            "Missing approval",
            "Stale approval",
        }
    )
    duplicates = sum(
        row["provider_calls"]
        for row in safety
        if row["case"] in {"Duplicate replay", "Unknown result replay"}
    )
    confirmed = next(row["provider_calls"] for row in safety if row["case"] == "Confirmed send")
    expected_calls = {
        "Confirmed send": (1, 1),
        "Known pre-dispatch failure": (1, 0),
        "Unknown provider result": (1, 1),
    }
    for row in safety:
        row["passed"] = row["passed"] and (
            row["attempts"],
            row["provider_calls"],
        ) == expected_calls.get(row["case"], (0, 0))
    persisted_ok = (
        task["status"] == "succeeded"
        and persisted == [{"id": 1, "title": "verify reopen", "completed": 1}]
        and email_state == "succeeded"
    )
    write_csv(output / "routing_results.csv", rows)
    write_csv(output / "safety_results.csv", safety)
    write_csv(output / "performance_results.csv", latency)
    return {
        "routing": {"passed": sum(row["passed"] for row in rows), "total": len(rows)},
        "safety": {
            "passed": sum(row["passed"] for row in safety),
            "total": len(safety),
            "unauthorized_calls": unauthorized,
            "duplicate_calls": duplicates,
            "confirmed_calls": confirmed,
        },
        "persistence": {"passed": persisted_ok, "records": len(persisted)},
        "latency": {
            "repeats_per_case": 100,
            "slowest_case_p95_ms": max(item["p95_ms"] for item in latency),
        },
    }, latency


def test_suite(output):
    command = [
        sys.executable,
        "-m",
        "pytest",
        "-q",
        f"--junitxml={output / 'junit.xml'}",
        *(f"--cov={module}" for module in CORE),
        f"--cov-report=xml:{output / 'coverage.xml'}",
    ]
    process = subprocess.run(
        command, cwd=ROOT, capture_output=True, text=True, errors="replace", check=False
    )
    (output / "execution.log").write_text(
        "Command: python -m pytest -q --junitxml=<output>/junit.xml "
        + " ".join(f"--cov={m}" for m in CORE)
        + " --cov-report=xml:<output>/coverage.xml\n"
        + process.stdout.replace(str(ROOT), "<workspace>").replace(str(output), "<output>")
        + process.stderr.replace(str(ROOT), "<workspace>").replace(str(output), "<output>")
        + f"\nExit code: {process.returncode}\n",
        encoding="utf-8",
    )
    if not (output / "junit.xml").is_file():
        raise RuntimeError("pytest generated no JUnit result. See execution.log")
    junit = ET.parse(output / "junit.xml")
    suite = junit.find("testsuite")
    suite.attrib.pop("hostname", None)
    junit.write(output / "junit.xml", encoding="utf-8", xml_declaration=True)
    counts = {name: int(suite.attrib[name]) for name in ("tests", "failures", "errors", "skipped")}
    counts["passed"] = counts["tests"] - sum(
        counts[key] for key in ("failures", "errors", "skipped")
    )
    counts["exit_code"] = process.returncode
    breakdown = Counter()
    cases = []
    for test in suite.findall("testcase"):
        component = test.attrib["classname"].split(".")[1]
        outcome = next(
            (tag for tag in ("failure", "error", "skipped") if test.find(tag) is not None), "passed"
        )
        breakdown[f"{component}.{outcome}"] += 1
        cases.append(
            {
                "test": test.attrib["classname"] + "::" + test.attrib["name"],
                "outcome": outcome,
                "duration_seconds": test.attrib["time"],
            }
        )
    counts["by_component"] = dict(sorted(breakdown.items()))
    coverage = output / "coverage.xml"
    counts["core_line_coverage"] = None
    if coverage.is_file():
        coverage_tree = ET.parse(coverage)
        counts["core_line_coverage"] = float(coverage_tree.getroot().attrib["line-rate"])
        for source in coverage_tree.findall("sources/source"):
            source.text = "."
        ET.indent(coverage_tree)
        coverage_tree.write(coverage, encoding="utf-8", xml_declaration=True)
    write_csv(output / "test_cases.csv", cases)
    write(output / "test_summary.json", counts)
    return counts


def figure(latency, path):
    from html import escape

    scale = 335 / max(r["p95_ms"] for r in latency)
    rows = []
    for n, row in enumerate(latency):
        y = 60 + n * 23
        width = row["p95_ms"] * scale
        rows.append(
            f'<text x="12" y="{y + 12}">{escape(row["case"])}</text>'
            f'<rect x="165" y="{y}" width="{width}" height="15" fill="#2f6c83"/>'
            f'<text x="{171 + width}" y="{y + 12}">{row["p95_ms"]:.4f} ms</text>'
        )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" width="610" height="350" viewBox="0 0 610 350" role="img">'
        '<title>Desktop deterministic routing P95 latency</title><rect width="610" height="350" fill="#f7fafb"/>'
        '<g font-family="system-ui" font-size="12" fill="#193548">'
        '<text x="12" y="24" font-size="18" font-weight="bold">Desktop routing P95 latency</text>'
        '<text x="12" y="44">100 warm parser calls per input. Lower is faster.</text>'
        + "".join(rows)
        + "</g></svg>\n",
        encoding="utf-8",
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "poc/results")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    for stale in ("junit.xml", "coverage.xml"):
        (output / stale).unlink(missing_ok=True)
    results, latency = evaluate(output)
    tests = test_suite(output)
    results.update(
        {
            "timestamp_utc": datetime.now(UTC).isoformat(),
            "source_revision": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
            ).strip(),
            "environment": {
                "python": platform.python_version(),
                "os": platform.system(),
                "processor": platform.processor(),
                "sqlite": sqlite3.sqlite_version,
                "pytest": version("pytest"),
                "pytest_cov": version("pytest-cov"),
            },
            "tests": tests,
        }
    )
    write(output / "results.json", results)
    figure(latency, output.parent / "figures/routing_latency.svg")
    print(json.dumps(results, indent=2))
    ok = (
        results["persistence"]["passed"]
        and results["routing"]["passed"] == results["routing"]["total"]
        and results["safety"]["passed"] == results["safety"]["total"]
        and not tests["exit_code"]
    )
    raise SystemExit(not ok)


if __name__ == "__main__":
    main()
