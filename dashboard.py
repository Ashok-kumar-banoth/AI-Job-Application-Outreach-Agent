"""Local evidence review, ranked jobs and mock-only approval demonstration."""
import json
from pathlib import Path
import streamlit as st
from outreach.benchmark import load_fixture
from outreach.evidence import extract_candidate,review_candidate,extract_job
from outreach.ranking import rank
from outreach.drafting import build_graph
from outreach.delivery import Envelope,Ledger,MockTransport

st.set_page_config(page_title="Evidence-driven job matching",layout="wide")
st.title("Evidence-driven job matching")
st.caption("Local demo • no real email or external API calls")
mode=st.radio("Candidate source",["Synthetic benchmark","Paste resume and job descriptions"],horizontal=True)
if mode=="Synthetic benchmark":
    candidates,jobs=load_fixture()
    candidate=next(c for c,_,_ in candidates if c.id==st.selectbox("Candidate", [c.id for c,_,_ in candidates]))
else:
    name=st.text_input("Candidate name")
    text=st.text_area("Resume text (stays in local session)")
    job_json=st.text_area("Job list JSON",value='[{"id":"job1","company":"Example","title":"Python intern","description":"Required: Python"}]')
    if not name or not text:st.stop()
    try:
        candidate=extract_candidate("local",name,[text]);jobs=[extract_job(j["id"],j["company"],j["title"],j["description"]) for j in json.loads(job_json)]
        evidence={e.id:e.quote for e in candidate.evidence}
        selected=st.multiselect("Verify and select exact evidence",list(evidence),format_func=evidence.get)
        if not selected:st.stop()
        candidate=review_candidate(candidate,[text],set(selected))
    except (ValueError,KeyError,TypeError) as exc:st.error("Invalid input or evidence");st.stop()
rankings=rank(candidate,jobs)
method=st.selectbox("Ranking method",list(rankings),index=list(rankings).index("bm25"))
jobmap={j.id:j for j in jobs}
rows=rankings[method]
st.dataframe([{"Role":jobmap[r["job_id"]].title,"Company":jobmap[r["job_id"]].company,"Score":r["score"],"Skill coverage":r["weighted_coverage"],"Required gaps":", ".join(r["missing_required"])} for r in rows],use_container_width=True)
job=jobmap[st.selectbox("Inspect role", [r["job_id"] for r in rows],format_func=lambda j:jobmap[j].title)]
row=next(r for r in rows if r["job_id"]==job.id)
evidence={e.id:e for e in candidate.evidence}
st.subheader("Evidence and gaps")
for skill,ids in row["matched"].items():
    st.write(skill)
    for eid in ids:st.caption(f"{eid} • p{evidence[eid].page}, line {evidence[eid].line}: {evidence[eid].quote}")
st.write("Required gaps:",row["missing_required"])
st.write("Unassessed constraints:",row["unassessed_constraints"])
final=build_graph().invoke({"candidate":candidate,"job":job})
if final["status"]!="awaiting_approval":st.warning("No supported draft available.");st.stop()
draft=final["draft"];st.subheader("Draft (review before mock send)");st.write(draft.subject);st.text(draft.body)
recipient=st.text_input("Synthetic recipient",value="demo@example.invalid")
try:
    if not recipient.endswith(".invalid"):raise ValueError()
    env=Envelope(recipient,draft.subject,draft.body)
except ValueError:st.error("Use a synthetic .invalid address");st.stop()
confirm=st.checkbox("I approve this exact recipient and message for mock delivery",key="approval-"+env.digest())
if st.button("Record mock delivery",disabled=not confirm):
    try:
        ledger=Ledger(Path("private/dashboard.sqlite"));token=ledger.approve(candidate,job,draft,env,"mock",f"APPROVE mock {env.digest()}",recipient_expected_contact=True)
        st.success(ledger.dispatch(env,token,MockTransport()))
    except ValueError as exc:st.warning(str(exc))
