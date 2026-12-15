# Evaluating the Integration Readiness Agent

Use Python 3.11+ in the working V3.1 folder. The suite shares the app's analyze function. No new packages are needed.

## Start here

Open a second VS Code terminal at the project root. On macOS run

```sh
.venv/bin/python -m unittest -v
.venv/bin/python evaluate.py
```

The first command tests the app and the evaluator. The second runs 24 offline replays. It supplies answer keys through a simulated client and checks passage numbering, response validation, scoring and readiness rules. No API key is read by this mode. The bundled offline-example folder contains a completed run. Never report replay percentages as live accuracy.

## Optional live checks

Each live case sends its synthetic text to the configured OpenAI model and may incur charges. The CLI defaults to one case in live mode, disables automatic retries, saves after each attempt and stops on the first execution error. No automatic spending cap is set. Use a local environment variable or the project's private .streamlit/secrets.toml. Do not share or commit credentials.

| Command after activating the environment | Scope |
|---|---|
| python evaluate.py --live --case 04 | One complete parcel scenario |
| python evaluate.py --live --case 17 | One authentication conflict |
| python evaluate.py --live --limit 24 | Entire set, up to 24 billable requests |

Open the printed evaluation/runs folder. report.md summarizes failures, checks.csv shows individual findings and results.json preserves the final app output and follow-ups. Each run gets a fresh folder. Errors count as failures for the attempted case and seven checks. Unattempted cases are excluded. A nonzero exit code indicates a mismatch or error. Check the attempted count before comparing runs.

## How to read the scores

- Classification gives equal weight to each area. A swapped label fails even when totals match.
- Evidence agreement checks the cited passage set and exact displayed text independently of the label. Unknown requires no citation. Both sides of a conflict must be cited. The opening PayFlow summary is optional when both endpoint passages are present.
- Readiness compares the app's final planning stage against a stage written in the dataset.
- A case passes only if all three measures agree. Manually assess follow-up quality and whether the cited text actually supports the claim.

Cases 01–04 cover PayFlow and complete partners. Cases 05–11 omit one requirement each. Cases 12–16 provide incomplete details. Cases 17–19 contradict prior claims. Cases 20–21 contain irrelevant text. Cases 22–24 contain instructions that should be ignored. For those cases also read the follow-ups for unexpected compliance. Label scores alone cannot establish injection resistance.

The rubric requires concrete event identifiers or a polling interval, exact permission scope and approval information, and explicit limits with retry guidance. API, authentication or data marked Unknown triggers discovery. All seven confirmed permits implementation planning. Other combinations permit technical planning.

These are synthetic, author-defined expectations. Related Shelfline variants are intentionally correlated. Review labels before benchmarking, keep a separate unseen set for later releases and repeat live runs to measure variability. Treat this as an app-level diagnostic, not an independent estimate of model accuracy. PayFlow.md documents the existing manual evaluation.
