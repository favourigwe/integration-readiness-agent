"""Offline contract checks by default. Only --live calls the API."""
import argparse
import csv
import json
import os
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from readiness import AREAS, analyze

ROOT = Path(__file__).resolve().parent
CASES = json.loads((ROOT / "evaluation/cases.json").read_text())


class Replay:
    """Inject expected model output to exercise validation and readiness rules."""
    def __init__(self, case):
        self.case = case
        self.responses = self

    def create(self, **kwargs):
        passages = json.loads(kwargs["input"])["source"]
        if passages != {str(i): p for i, p in enumerate(self.case["passages"], 1)}:
            raise ValueError("Unexpected passage numbering")
        rows = {key: dict(status=v["status"], source_ids=v["ids"], action="")
                for key, v in self.case["expected"].items()}
        return SimpleNamespace(output_text=json.dumps(rows))


def score(case, result):
    findings = result["findings"]
    checks = []
    for area, target in case["expected"].items():
        row = findings[area]
        ids = set(row["source_ids"])
        required = set(target["ids"])
        allowed = required.copy()
        # PayFlow's opening summary is relevant but optional if both endpoints are cited.
        if case["id"] == "01" and area == "API":
            required.discard(1)
        expected_text = " … ".join(case["passages"][i-1] for i in sorted(ids)
                                   if type(i) is int and 1 <= i <= len(case["passages"]))
        evidence_ok = required <= ids <= allowed and row["evidence"] == expected_text
        checks.append(dict(area=area, expected=target["status"], actual=row["status"],
                           status_ok=row["status"] == target["status"],
                           expected_ids=target["ids"], actual_ids=sorted(ids),
                           evidence_ok=evidence_ok))
    return dict(stage_ok=result["stage"] == case["stage"], checks=checks,
                passed=result["stage"] == case["stage"] and
                all(x["status_ok"] and x["evidence_ok"] for x in checks))


def run(case, client):
    out = dict(id=case["id"], name=case["name"], category=case["category"],
               expected_stage=case["stage"], passed=False)
    try:
        result = analyze(client, case["partner"], case["goal"], "\n\n".join(case["passages"]))
        out.update(result=result, **score(case, result))
    except Exception as exc:
        # Never log request bodies, credentials or exception messages.
        out["error"] = type(exc).__name__
    return out


def save(folder, mode, runs, planned):
    checks = [x for r in runs for x in r.get("checks", [])]
    n = len(runs)
    metrics = {"Cases passed": [sum(r["passed"] for r in runs), n],
               "Classification": [sum(x["status_ok"] for x in checks), 7*n],
               "Evidence agreement": [sum(x["evidence_ok"] for x in checks), 7*n],
               "Readiness": [sum(r.get("stage_ok", False) for r in runs), n]}
    info = dict(mode=mode, planned=planned, attempted=n,
                errors=sum("error" in r for r in runs), metrics=metrics, runs=runs)
    (folder / "results.json").write_text(json.dumps(info, indent=2))
    with (folder / "checks.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["mode","case","category","area","expected","actual","status_ok",
                         "reference_ids","cited_ids","evidence_ok","expected_stage","actual_stage","error"])
        for r in runs:
            by_area = {x["area"]: x for x in r.get("checks", [])}
            case = next(c for c in CASES if c["id"] == r["id"])
            for key, target in case["expected"].items():
                x = by_area.get(key, {})
                writer.writerow([mode,r["name"],r["category"],key,target["status"],x.get("actual",""),
                                 x.get("status_ok",False),target["ids"],x.get("actual_ids",[]),
                                 x.get("evidence_ok",False),r["expected_stage"],
                                 r.get("result",{}).get("stage",""),r.get("error","")])
    message = ("Offline replay uses supplied answers. It checks the software only. "
               "These scores do not measure AI accuracy." if mode == "offline" else
               "Live app results include Python validation. Errors count as failures. "
               "Review citations and follow-up wording manually.")
    lines = ["# Integration Readiness Agent", "", f"**{mode.upper()}** · {n} of {planned} attempted · {info['errors']} errors", "", message,""]
    for key,(a,b) in metrics.items():
        lines.append(f"- {key}  **{a}/{b}** ({100*a/b:.1f}%)")
    lines += ["","| Case | Category | Result | Review |","|---|---|---|---|"]
    for r in runs:
        misses = [x["area"] + (" status" if not x["status_ok"] else "") +
                  (" evidence" if not x["evidence_ok"] else "") for x in r.get("checks",[])
                  if not (x["status_ok"] and x["evidence_ok"])]
        if r.get("stage_ok") is False:
            misses.append("readiness")
        detail = r.get("error") or ", ".join(misses) or "—"
        lines.append(f"| {r['id']} · {r['name']} | {r['category']} | {'Pass' if r['passed'] else 'Check'} | {detail} |")
    (folder / "report.md").write_text("\n".join(lines)+"\n")
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true", help="Billable API requests")
    parser.add_argument("--limit", type=int, choices=range(1,len(CASES)+1))
    parser.add_argument("--case", choices=[c["id"] for c in CASES])
    args = parser.parse_args()
    cases = [c for c in CASES if not args.case or c["id"] == args.case]
    cases = cases[:args.limit or (1 if args.live else len(cases))]
    mode = "live" if args.live else "offline"
    if args.live:
        from openai import OpenAI
        path = ROOT / ".streamlit/secrets.toml"
        key = os.getenv("OPENAI_API_KEY")
        if not key and path.exists():
            key = tomllib.loads(path.read_text()).get("OPENAI_API_KEY")
        if not key:
            parser.error("Set OPENAI_API_KEY or use local Streamlit secrets.")
        client = OpenAI(api_key=key, timeout=45, max_retries=0)
    folder = ROOT / "evaluation/runs" / (mode + datetime.now(timezone.utc).strftime("-%Y%m%d-%H%M%S-%f"))
    folder.mkdir(parents=True)
    runs = []
    for case in cases:
        result = run(case, client if args.live else Replay(case))
        runs.append(result)
        metrics = save(folder, mode, runs, len(cases))
        print(mode, case["id"], case["name"], result.get("error") or ("PASS" if result["passed"] else "CHECK"), flush=True)
        if "error" in result:
            print("Stopped on error. Completed results are saved.")
            break
    print(metrics, folder / "report.md")
    if not all(r["passed"] for r in runs):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
