from outreach.demo import guided_demo
from outreach.evidence import extract_job, skill_names, explain, pdf_pages
from outreach.ranking import rank
from outreach.drafting import build_graph
import pytest

def test_inline_headers_and_provenance():
    j=extract_job("j","Example","Developer","Required skills: Python; Preferred: Docker\nNice-to-have: Redis")
    assert j.priorities=={"python":3,"docker":1,"redis":1}
    assert [r.line for r in j.requirements]==[1,1,2]

def test_specific_technologies():
    assert set(skill_names("Swift Kotlin Flutter React Native"))=={"swift","kotlin","flutter","react native"}
    assert set(skill_names("React and React Native"))=={"react","react native"}
    assert skill_names("SQL")==("sql",)
    assert skill_names("PostgreSQL")==("postgresql",)
    assert set(skill_names("NumPy FAISS BM25 Sentence Transformers"))=={"numpy","faiss","bm25","sentence transformers"}

def test_unknown_items_remain_visible():
    c,_=guided_demo()
    j=extract_job("j","Example","Engineer","Required: Python, Zig")
    assert explain(c,j)["constraint_records"][0]["text"]=="Zig"

def test_demo_abstention_and_grounding():
    c,jobs=guided_demo()
    ai=jobs[0]; mobile=jobs[-1]
    assert explain(c,ai)["weighted_coverage"]==1
    assert set(explain(c,mobile)["missing_required"])=={"swift","kotlin","flutter","react native"}
    assert build_graph().invoke({"candidate":c,"job":mobile})["status"]=="abstain"
    assert build_graph().invoke({"candidate":c,"job":ai})["status"]=="awaiting_approval"
    assert rank(c,jobs)["weighted"][0]["job_id"]=="ai"

def test_pdf_validation():
    from io import BytesIO
    from pypdf import PdfWriter
    w=PdfWriter(); w.add_blank_page(100,100)
    b=BytesIO(); w.write(b)
    with pytest.raises(ValueError,match="No extractable"):
        pdf_pages(b.getvalue())
    with pytest.raises(ValueError,match="10 MB"):
        pdf_pages(b"x"*(10*1024*1024+1))

def test_demo_dashboard_controls(tmp_path,monkeypatch):
    from streamlit.testing.v1 import AppTest
    monkeypatch.setenv("OUTREACH_DASHBOARD_LEDGER",str(tmp_path/"demo.sqlite"))
    app=AppTest.from_file("dashboard.py").run(timeout=30)
    assert not app.exception
    next(x for x in app.selectbox if x.label=="Inspect role").select("ai").run()
    assert not app.exception
    approval=next(x for x in app.checkbox if x.label.startswith("I approve"))
    button=next(x for x in app.button if x.label=="Record mock delivery")
    assert button.disabled
    approval.check().run()
    next(x for x in app.button if x.label=="Record mock delivery").click().run()
    assert any("mock_sent" in x.value for x in app.success)
    next(x for x in app.button if x.label=="Record mock delivery").click().run()
    assert app.warning
    next(x for x in app.selectbox if x.label=="Inspect role").select("mobile").run()
    assert not app.exception
    assert any("abstains" in x.value for x in app.warning)
