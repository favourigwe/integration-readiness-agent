# Integration Readiness Agent

Can a team start planning a partner integration? This Python and Streamlit app turns API documentation into a planning recommendation, the passages behind it, and questions for the partner.

[Open the hosted demo](https://integration-readiness-agent.streamlit.app/) · [Evaluation guide](evaluation/GUIDE.md) · [PayFlow case study](evaluation/PayFlow.md)

## Try it without an API key

Choose **Commerce → All evidence → Permissions**. The notes mention scopes but leave the exact permissions open. Switch to **Next steps** to see what to ask. Add Commerce and Logistics to the comparison, then try Scheduling to see how missing authentication evidence changes the recommendation.

The three examples use curated findings. Shopify notes are illustrative. Parcel Lane and Studio Desk are fictional. Export a review as JSON or save its follow-up notes. Comparisons last for the current session.

## Run locally

Use Python 3.11 or later. From the repository root on macOS or Linux, run

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python evaluate.py
python -m streamlit run app.py
```

For optional **Custom review**, set `OPENAI_API_KEY` privately in the environment or in `.streamlit/secrets.toml` and launch the app locally with the command below. The app requires both the opt-in flag and a loopback bind address. Keep the flag unset on hosted deployments.

```sh
ENABLE_LOCAL_REVIEWS=1 python -m streamlit run app.py --server.address 127.0.0.1
```

Each analysis can incur charges. The app sends the partner name, goal and pasted excerpts to OpenAI. Remove credentials and sensitive records first. The optional source reference stays local and the app never fetches the URL. Leave the key unset for a public example-only deployment.

## How a review works

1. [app.py](app.py) collects the review and displays findings for API, authentication, permissions, testing, delivery, data and limits.
2. [readiness.py](readiness.py) numbers the source passages. For custom reviews, GPT-5.4 mini returns a structured label, passage IDs and a follow-up for each area.
3. Python validates references and retrieves the original text. A delivery claim based on generic webhook support is downgraded to Partial when the heuristic finds no event identifier or polling interval.
4. Python computes the stage. A human reviewer decides whether the evidence supports the recommendation.

| Decision | Rule |
| --- | --- |
| Discovery needed | API, authentication or data is Unknown |
| Ready for technical planning | Each of those three has some evidence and at least one of the seven checks remains open |
| Ready for implementation planning | All seven checks are Confirmed |

A real quote can still support the wrong conclusion. For example, a scope describes what an application can access. It may say nothing about how the application authenticates. The delivery heuristic can also mistake an unrelated token for an event name.

## V3.1 evaluation

The 17 automated tests cover review behavior and evaluation logic. The offline run replays supplied answers through the application and scorer. All 24 offline cases passed. This checks that the software handles known responses as expected.

The **live benchmark** used 24 synthetic scenarios with seven checks each. It covered complete and missing documentation, contradictions, irrelevant text and instructions embedded in source notes.

| Measure | Agreement with the reference answers | Rate |
| --- | ---: | ---: |
| Requirement labels | 155 / 168 | 92.3% |
| Evidence selection and text | 158 / 168 | 94.0% |
| Planning stage | 20 / 24 | 83.3% |
| Entire scenario | 17 / 24 | 70.8% |

These figures come from one recorded live run, resumed after case 05 raised a ValueError. That error counts as seven missed labels, seven missed evidence checks and one missed stage. Six other cases had discrepancies. A single mismatch prevents a full case pass. Several scenarios share source material, so the scores describe this set only.

[Evaluate.py](evaluate.py) scores findings against [the cases](evaluation/cases.json) and saves reports locally. [Resume_eval.py](resume_eval.py) inspects the latest full-suite live run by default. Live requests require an explicit `--live` flag and incur costs. See the [guide](evaluation/GUIDE.md) for the scoring rules and commands.

## Open engineering questions

- How should the agent distinguish a documented sandbox from documented access instructions? Three live cases used the expected passage but differed on the Testing label.
- Can the agent consistently recognize missing authentication and missing field definitions? In case 22, a mistaken authentication finding changed the planning stage. The result alone cannot establish whether the embedded instruction caused the error.
- How can the evaluator preserve useful validation diagnostics without storing private input?

## Development

Favour Igwe · Artificial Intelligence & Robotics

I developed this project with AI coding assistance and tested it locally using synthetic partner documents. The live benchmark gives me a baseline for comparing future changes.
