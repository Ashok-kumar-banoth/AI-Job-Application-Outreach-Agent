"""Recruitment workbench: local evidence, transparent ranking, mock delivery."""
import hashlib
import os
from pathlib import Path

import streamlit as st
from outreach.benchmark import load_fixture
from outreach.demo import DEMO_JOBS, guided_demo
from outreach.evidence import extract_candidate, review_candidate, extract_job, pdf_pages
from outreach.ranking import rank
from outreach.drafting import build_graph
from outreach.delivery import Envelope, Ledger, MockTransport

st.set_page_config(page_title="Outreach Agent | Recruitment workbench", page_icon="🎯", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1220px; padding-top: 2.4rem;}
[data-testid="stMetric"] {border: 1px solid rgba(128,128,128,.22); border-radius: 12px; padding: 15px;}
[data-testid="stSidebar"] {border-right: 1px solid rgba(128,128,128,.16);}
</style>
""", unsafe_allow_html=True)
st.title("Outreach Agent")
st.caption("Evidence-driven job matching · Candidate-side recruitment workbench")
st.info("Local processing · No scraping · Mock email only · Human approval required", icon="🔒")

with st.sidebar:
    st.header("Workspace")
    mode = st.radio("Data source", ["Guided demo", "My profile", "Synthetic benchmark"])
    st.caption("Guided demo uses fictional data. My profile stays in your local session.")
    st.markdown("**Ranking engine**")
    model_dir = Path("models/minilm")
    use_dense = st.checkbox("Enable local MiniLM embeddings", disabled=not all((model_dir / f).is_file() for f in ("model.onnx","tokenizer.json")))
    st.caption("CPU inference; no model download or API calls from this page.")
    st.divider()
    st.markdown("**How it works**\n\n1. Review resume evidence\n2. Rank and inspect roles\n3. Generate and verify draft\n4. Approve exact mock message")

@st.cache_resource
def local_encoder():
    from outreach.semantic import encoder
    return encoder(model_dir)

if mode == "Guided demo":
    candidate, jobs = guided_demo()
elif mode == "Synthetic benchmark":
    candidates, jobs = load_fixture()
    candidate = next(c for c, _, _ in candidates if c.id == st.selectbox("Benchmark candidate", [c.id for c, _, _ in candidates]))
else:
    st.subheader("1. Your profile and jobs")
    left, right = st.columns([1, 1.2])
    with left:
        name = st.text_input("Candidate name", max_chars=100)
        source = st.radio("Resume source", ["Paste text", "Upload PDF"], horizontal=True)
        pages = []
        if source == "Paste text":
            resume = st.text_area("Resume text", height=245, max_chars=40000, placeholder="Paste resume experience and skills here…")
            if resume.strip():
                pages = [resume]
        else:
            uploaded = st.file_uploader("Text-based PDF (up to 10 MB, 20 pages)", type=["pdf"])
            if uploaded:
                try:
                    pages = pdf_pages(uploaded.getvalue())
                except Exception:
                    st.error("Could not extract the PDF. Use an unencrypted, text-based PDF or paste text.")
    with right:
        st.markdown("**Add job descriptions**")
        count = st.number_input("Number of jobs", min_value=1, max_value=10, value=3, step=1)
        jobs = []
        invalid = False
        for i in range(int(count)):
            with st.expander(f"Job {i+1}", expanded=i==0):
                company = st.text_input("Company", key=f"co{i}", max_chars=100)
                title = st.text_input("Role", key=f"title{i}", max_chars=120)
                desc = st.text_area("Job requirements", key=f"desc{i}", height=115, max_chars=12000, placeholder="Required: Python, SQL\nPreferred: Docker")
                if company.strip() and title.strip() and desc.strip():
                    try:
                        jobs.append(extract_job(f"job{i+1}", company.strip(), title.strip(), desc.strip()))
                    except ValueError:
                        invalid = True
                        st.error("Invalid role or company.")
                elif any(v.strip() for v in (company,title,desc)):
                    invalid = True
        if invalid:
            st.warning("Complete or clear partially entered jobs.")
    if not (name.strip() and pages and jobs and not invalid):
        st.stop()
    try:
        raw = extract_candidate("local",name.strip(),pages)
        evidence = {e.id:e for e in raw.evidence}
        if not evidence:
            st.warning("No supported skill evidence was extracted. Check the resume text.")
            st.stop()
        signature = hashlib.sha256((name+"\n"+"\n".join(pages)).encode()).hexdigest()
        selected = st.multiselect("Verify and select exact resume evidence", list(evidence),
                                  format_func=lambda eid: f"p{evidence[eid].page}, line {evidence[eid].line} · {evidence[eid].quote}",
                                  key="evidence-"+signature)
        if not selected:
            st.info("Select only accurate statements from your own resume to continue.")
            st.stop()
        candidate = review_candidate(raw,pages,set(selected))
    except ValueError:
        st.error("Invalid candidate input or evidence.")
        st.stop()

with st.expander(f"Reviewed candidate evidence · {candidate.name} · {len(candidate.evidence)} excerpts", expanded=mode=="Guided demo"):
    for e in candidate.evidence:
        st.write(e.quote)
        st.caption(f"Page {e.page} · Line {e.line} · {', '.join(e.skills)}")

try:
    rankings = rank(candidate,jobs,local_encoder() if use_dense else None)
except Exception:
    st.error("Ranking failed. Disable MiniLM if enabled and verify the installed model files.")
    st.stop()
labels = {
    "overlap":"Skill overlap", "weighted":"Weighted skills", "tfidf":"TF-IDF", "bm25":"BM25",
    "lsa":"Latent semantic analysis", "hybrid":"Hybrid (weighted + BM25 + LSA)",
    "hybrid_no_skill":"Hybrid without skills", "hybrid_no_lexical":"Hybrid without BM25",
    "hybrid_no_lsa":"Hybrid without LSA", "dense":"MiniLM cosine similarity", "hybrid_dense":"Hybrid with MiniLM",
}
st.subheader("2. Ranked opportunities")
method = st.selectbox("Ranking method",list(rankings),index=list(rankings).index("bm25"),format_func=labels.get)
jobmap = {j.id:j for j in jobs}
rows = rankings[method]
cols = st.columns(3)
cols[0].metric("Opportunities",len(jobs))
cols[1].metric("Reviewed skills",len(candidate.skills))
cols[2].metric("Top ranked role",jobmap[rows[0]["job_id"]].title)
st.dataframe([{"Rank":i+1,"Role":jobmap[r["job_id"]].title,"Company":jobmap[r["job_id"]].company,
               "Rank score":r["score"],"Recognized skill coverage":100*r["weighted_coverage"],
               "Required gaps":len(r["missing_required"]),
               "Unassessed items":len(r["constraint_records"])} for i,r in enumerate(rows)],
             hide_index=True,use_container_width=True,
             column_config={"Rank score":st.column_config.NumberColumn(format="%.4f"),
                            "Recognized skill coverage":st.column_config.ProgressColumn(format="%.0f%%",min_value=0,max_value=100)})
# Streamlit's progress column uses numeric values directly, so show honest percents.
st.caption("Rank scores are method-specific, not hiring probabilities. Skill coverage ignores unrecognized requirements; review unassessed items.")
with st.expander("Compare ranking methods"):
    st.dataframe([{"Method":labels[m],"Top role":jobmap[rs[0]["job_id"]].title,
                   "Top score":rs[0]["score"]} for m,rs in rankings.items()],hide_index=True,use_container_width=True)
job = jobmap[st.selectbox("Inspect role",[r["job_id"] for r in rows],
                           format_func=lambda jid:f"{jobmap[jid].title} — {jobmap[jid].company}")]
row = next(r for r in rows if r["job_id"]==job.id)
evidence = {e.id:e for e in candidate.evidence}

st.subheader("3. Match explanation")
a,b,c = st.columns(3)
a.metric("Recognized skill coverage",f'{row["weighted_coverage"]:.0%}')
b.metric("Matched skills",len(row["matched"]))
c.metric("Required skill gaps",len(row["missing_required"]))
st.progress(row["weighted_coverage"])
left,right = st.columns([1.15,1])
with left:
    st.markdown("**Supported by reviewed evidence**")
    if not row["matched"]:
        st.warning("No matching skill evidence.")
    for skill,ids in row["matched"].items():
        st.markdown(f"**{skill}**")
        for eid in ids:
            e=evidence[eid]
            st.caption(f"Page {e.page}, line {e.line} · {e.quote}")
with right:
    st.markdown("**Skill gaps — not evidenced**")
    for title,key in [("Required","missing_required"),("Preferred","missing_preferred"),("Unspecified","missing_unspecified")]:
        st.write(f"{title}: "+(", ".join(row[key]) or "None among recognized skills"))
    st.markdown("**Manual review needed**")
    if not row["constraint_records"]:
        st.caption("No additional constraints detected.")
    for item in row["constraint_records"]:
        st.write(f'{item["priority"].capitalize()} · Line {item["line"]}: {item["text"]}')
    with st.expander("Original job description"):
        st.text(job.description)

st.subheader("4. Grounded outreach")
final = build_graph().invoke({"candidate":candidate,"job":job})
st.caption(f"LangGraph: prepare → select → verify · Attempts: {final['attempts']} · Status: {final['status']}")
if final["status"] != "awaiting_approval":
    st.warning("No supported draft available. The agent abstains rather than inventing qualifications.")
    st.stop()
draft = final["draft"]
st.success("Draft validated against reviewed, role-relevant resume evidence.")
st.markdown("**Subject**")
st.text(draft.subject)
st.markdown("**Message**")
st.text(draft.body)
with st.expander("Exact evidence used in draft"):
    for eid in draft.evidence_ids:
        e=evidence[eid]
        st.write(f"Page {e.page}, line {e.line}: {e.quote}")
st.download_button("Download draft (.txt)",draft.subject+"\n\n"+draft.body,file_name="outreach-draft.txt",mime="text/plain")
st.markdown("**Human approval · Mock delivery**")
recipient = st.text_input("Synthetic recipient",value="demo@example.invalid")
try:
    if not recipient.lower().endswith(".invalid"):
        raise ValueError()
    env = Envelope(recipient,draft.subject,draft.body)
except ValueError:
    st.error("Use a synthetic .invalid address.")
    st.stop()
confirm = st.checkbox("I approve this exact recipient and message for mock delivery",key="approval-"+env.digest())
if st.button("Record mock delivery",disabled=not confirm,type="primary"):
    try:
        ledger=Ledger(Path(os.getenv("OUTREACH_DASHBOARD_LEDGER","private/dashboard.sqlite")))
        token=ledger.approve(candidate,job,draft,env,"mock",f"APPROVE mock {env.digest()}",recipient_expected_contact=True)
        status=ledger.dispatch(env,token,MockTransport())
        st.success(f"{status} — mock delivery recorded. No real email sent.")
    except ValueError as exc:
        st.warning(str(exc))
