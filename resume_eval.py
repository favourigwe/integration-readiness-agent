"""Inspect a partial full-suite run locally. Add --live to continue unattempted cases."""
import argparse
import json
import os
import tomllib
from datetime import datetime, timezone
from evaluate import ROOT, CASES, save, score, analyze

RUNS = ROOT / "evaluation/runs"


def load_partial():
    for path in sorted(RUNS.glob("live-*/results.json"), reverse=True):
        data = json.loads(path.read_text())
        if data["mode"] != "live" or data["planned"] != len(CASES):
            continue
        runs = data["runs"]
        if not runs or len(runs) > len(CASES) or data["attempted"] != len(runs):
            raise SystemExit("Unexpected run length. No API call made.")
        for case, row in zip(CASES, runs):
            if (case["id"], case["name"]) != (row["id"], row["name"]):
                raise SystemExit("Scenario mismatch. No API call made.")
        return path, runs
    raise SystemExit("No full-suite live results found. No API call made.")


def attempt(case, client):
    row = dict(id=case["id"], name=case["name"], category=case["category"],
               expected_stage=case["stage"], passed=False)
    try:
        result = analyze(client, case["partner"], case["goal"], "\n\n".join(case["passages"]))
        row.update(result=result, **score(case, result))
    except Exception as exc:
        row["error"] = type(exc).__name__
        if type(exc) is ValueError and str(exc) in {
            "Invalid coverage", "Invalid finding", "Invalid text", "Invalid passage reference",
            "Inconsistent evidence"}:
            row["error"] += " - " + str(exc)
            row["validation_failure"] = True
        elif isinstance(exc, json.JSONDecodeError):
            row["validation_failure"] = True
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--limit", type=int, choices=range(1,len(CASES)+1), default=1)
    args = parser.parse_args()
    path, runs = load_partial()
    start = len(runs)
    print("Saved run", path.parent.name)
    for row in runs:
        if row["passed"]:
            continue
        print(row["id"], row["name"], row.get("error", "CHECK"))
        for c in row.get("checks", []):
            if not c["status_ok"] or not c["evidence_ok"]:
                print(c["area"], "expected", c["expected"], c["expected_ids"],
                      "received", c["actual"], c["actual_ids"])
        if row.get("stage_ok") is False:
            print("Stage", row["result"]["stage"], "expected", row["expected_stage"])
    remaining = CASES[start:]
    print(len(remaining), "unattempted cases. Prior failures remain in the score.")
    if not args.live or not remaining:
        print("No API requests made.")
        return
    from openai import OpenAI
    secrets = ROOT / ".streamlit/secrets.toml"
    key = os.getenv("OPENAI_API_KEY")
    if not key and secrets.exists():
        key = tomllib.loads(secrets.read_text()).get("OPENAI_API_KEY")
    if not key:
        parser.error("Missing API key")
    client = OpenAI(api_key=key, timeout=45, max_retries=0)
    folder = RUNS / datetime.now(timezone.utc).strftime("live-%Y%m%d-%H%M%S-%f")
    folder.mkdir(parents=True)
    (folder / "continued-from.txt").write_text(path.parent.name)
    for case in remaining[:args.limit]:
        row = attempt(case, client)
        runs.append(row)
        metrics = save(folder, "live", runs, len(CASES))
        print(case["id"], case["name"], row.get("error") or ("PASS" if row["passed"] else "CHECK"), flush=True)
        if "error" in row and not row.get("validation_failure"):
            print("Stopped on execution error.")
            break
    print(metrics, folder / "report.md")
    if not all(r["passed"] for r in runs):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
