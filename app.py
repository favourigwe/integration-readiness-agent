import json
import os
import streamlit as st
from openai import OpenAI, OpenAIError
from readiness import AREAS, SAMPLES, analyze, assess, sample

from html import escape
st.set_page_config(page_title="Integration Readiness Agent", page_icon="🔗", layout="wide")
st.markdown("""
<style>
.block-container{max-width:1190px;padding-top:4rem;padding-bottom:3rem}
.brand{display:flex;align-items:center;gap:12px;font-weight:700;font-size:21px;letter-spacing:-.6px}
.mark{background:#086e65;color:white;border-radius:11px;padding:4px 10px;font-size:23px}
.eyebrow{font:600 11px monospace;letter-spacing:1.3px;text-transform:uppercase}
.summary{display:grid;grid-template-columns:1.4fr 1fr;gap:25px;padding:26px 30px;
border-radius:18px;background:linear-gradient(112deg,#10283f,#123f4a);color:white;align-items:center}
.summary .eyebrow{color:#8ae4d4}
.stage{font-size:clamp(22px,2vw,30px);font-weight:700;line-height:1.2;margin:10px 0}
.detail{font-size:15px;color:#deeaef;overflow-wrap:anywhere}
.scale{display:flex;gap:4px;margin:14px 0;border-radius:6px;overflow:hidden}
.scale i{height:10px;flex:1}
.stats{display:flex;justify-content:space-between;font-size:14px;gap:7px;flex-wrap:wrap}
.stats b{font-size:20px;margin-right:4px}
.findings{background:white;border-radius:13px;border:1px solid #dce5eb;overflow:hidden}
.finding{display:grid;grid-template-columns:135px 112px 1fr;align-items:baseline;
padding:16px 19px;gap:8px;font-size:15px;line-height:1.5;overflow-wrap:anywhere}
.finding+.finding{border-top:1px solid #e6edf1}
.flag{font-weight:600;font-size:13px;padding:3px 10px;border-radius:20px;width:fit-content}
.Confirmed{background:#dbf5ee;color:#006555}
.Partial{background:#fff1cf;color:#844800}
.Unknown{background:#f1eaff;color:#5b4091}
@media(max-width:740px){.summary{grid-template-columns:1fr;padding:18px}.finding{grid-template-columns:1fr auto}.finding div{grid-column:1/-1}.brand{font-size:17px}}
</style>
<div class="brand"><span class="mark">⇄</span>Integration Readiness Agent</div>
""", unsafe_allow_html=True)
st.caption("Review partner documentation, verify the evidence and identify open questions.")
history = st.session_state.setdefault("history", [])
# Only an explicitly enabled loopback server may offer billable reviews.
local_reviews = (
    os.getenv("ENABLE_LOCAL_REVIEWS") == "1"
    and st.get_option("server.address") == "127.0.0.1"
)
scenarios = list(SAMPLES)
if local_reviews:
    scenarios.append("Custom review")
choice = st.radio("Scenario", scenarios, horizontal=True, label_visibility="collapsed")
report = None
if choice in SAMPLES:
    partner, goal, source, rows = sample(choice)
    report = dict(partner=partner, goal=goal, mode="Example", **assess(source, rows))
elif local_reviews and choice == "Custom review":
    with st.expander("Custom review · Enter partner details", expanded=True):
        st.subheader("Review your own notes")
        key = os.getenv("OPENAI_API_KEY")
        if not key:
            try:
                key = st.secrets.get("OPENAI_API_KEY")
            except (FileNotFoundError, KeyError):
                key = None
        partner = st.text_input("Partner", max_chars=100).strip()
        goal = st.text_area("What should the integration do?", max_chars=600).strip()
        ref = st.text_input("Source reference (optional, never fetched)", max_chars=500).strip()
        source = st.text_area("Paste documentation excerpts", height=220, max_chars=25000).strip()
        st.caption("Analysis sends the partner, goal and excerpts to OpenAI. Remove credentials and private data first.")
        if not key:
            st.info("Set OPENAI_API_KEY in the environment or Streamlit secrets to enable custom reviews.")
        inputs = (partner, goal, ref, source)
        if st.button("Analyze integration", type="primary", disabled=not key):
            st.session_state.pop("latest", None)
            if not all((partner, goal, source)):
                st.warning("Enter a partner, goal and source notes.")
            else:
                try:
                    with st.spinner("Checking the source against seven requirements…"):
                        result = analyze(OpenAI(api_key=key, timeout=45, max_retries=1), partner, goal, source)
                    st.session_state.latest = (inputs, dict(partner=partner, goal=goal,
                                                           reference=ref, mode="AI", **result))
                except OpenAIError:
                    st.error("The API request failed. Check model access, quota and connection.")
                except (TypeError, ValueError):
                    st.error("The response could not be validated. Try a shorter excerpt.")
        previous, saved = st.session_state.get("latest", (None, None))
        if inputs == previous:
            report = saved

if report:
    rows = report["findings"]
    states = ["Confirmed","Partial","Unknown"]
    palette = ["#62dec3","#ffcb70","#c8bafd"]
    counts = [sum(r["status"] == s for r in rows.values()) for s in states]
    bar = "".join(f'<i style="background:{color}"></i>' * n for n,color in zip(counts,palette))
    legend = "".join(f'<span><b style="color:{color}">{n}</b>{s}</span>' for n,color,s in zip(counts,palette,states))
    mode = "Curated example · No API call" if choice in SAMPLES else "AI review · Verify with a human"
    st.html(f"""<section class="summary"><div>
<div class="eyebrow">{escape(partner)} &nbsp; / &nbsp; {mode}</div>
<div class="stage">{report['stage']}</div><div class="detail">{escape(goal)}</div></div>
<div><div class="eyebrow">Evidence coverage · 7 checks</div>
<div class="scale">{bar}</div><div class="stats">{legend}</div></div></section>""")
    if report["blockers"]:
        st.warning("Resolve these first — " + ", ".join(report["blockers"]))
    gaps = [k for k in dict.fromkeys(report["blockers"] + list(rows)) if rows[k]["action"]]
    steps, evidence, notes = st.tabs([f"Next steps ({len(gaps)})", "All evidence", "Source notes"])

    def table(keys, field):
        html = []
        for area in keys:
            status = rows[area]["status"]
            value = escape(rows[area][field] or "No verified excerpt.")
            html.append(f'<div class="finding"><strong>{area}</strong><span class="flag {status}">{status}</span><div>{value}</div></div>')
        st.html('<div class="findings">' + "".join(html) + '</div>')

    with steps:
        if gaps:
            table(gaps, "action")
        else:
            st.success("All checks have evidence. Validate the plan with the integration owner.")
    with evidence:
        table(rows, "evidence")
    with notes:
        st.text(source)
        if report.get("reference"):
            st.text(report["reference"])
    a,b,c = st.columns(3)
    if a.button("Add to comparison", disabled=report in history, type="primary"):
        history.append(report)
        st.rerun()
    b.download_button("Download JSON", json.dumps(report, indent=2), "readiness.json", "application/json")
    brief = [partner, goal, report["stage"], ""] + [f'{k} — {rows[k]["action"]}' for k in gaps]
    c.download_button("Save follow-up notes", "\n".join(brief), "follow-up.txt", "text/plain")
else:
    with st.expander("What the review checks"):
        for area, question in AREAS.items():
            st.markdown(f"**{area}** · {question}")
if history:
    st.divider()
    st.subheader("Compare reviews")
    st.caption("Saved in this session only. Compare similar goals for a fair assessment.")
    st.dataframe([{"Partner": r["partner"], "Goal": r["goal"], "Mode": r["mode"],
                   "Stage": r["stage"], **{k:v["status"] for k,v in r["findings"].items()}}
                  for r in history], hide_index=True)
    if st.button("Clear comparison"):
        history.clear()
        st.rerun()
with st.expander("How is readiness decided?"):
    st.write("Missing API, authentication or data evidence keeps a review in discovery. "
             "With at least partial evidence for all three, technical planning can begin. "
             "Implementation planning requires seven confirmed checks. "
             "A quote must occur in the source. A match alone cannot establish that the interpretation is correct.")
