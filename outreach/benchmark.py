"""Synthetic relevance and draft evaluation; no provider, contact data or network."""
from __future__ import annotations
import argparse, hashlib, json, platform, statistics, time
from pathlib import Path
from math import log2, isclose
from .evidence import extract_candidate, review_candidate, extract_job
from .ranking import rank
from .drafting import build_graph, choices_for, Plan

ROOT=Path(__file__).resolve().parents[1]
def load_fixture(path=ROOT/"data/benchmark.json"):
    data=json.loads(path.read_text(encoding="utf-8"))
    jobs=[extract_job(j["id"],j["company"],j["title"],j["description"]) for j in data["jobs"]]
    candidates=[]
    for c in data["candidates"]:
        pages=["\n".join(c["lines"])]
        profile=extract_candidate(c["id"],c["name"],pages)
        profile=review_candidate(profile,pages,{e.id for e in profile.evidence})
        if set(c["labels"])!={j.id for j in jobs} or not set(c["labels"].values())<={0,1,2}: raise ValueError("Incomplete labels")
        candidates.append((profile,c["split"],c["labels"]))
    return candidates,jobs

def metrics(ids,labels,k=5):
    if len(ids)!=len(set(ids)) or set(ids)!=set(labels): raise ValueError("Rankings must be permutations")
    relevant={i for i,v in labels.items() if v>=2}
    top=ids[:k]; hits=sum(i in relevant for i in top)
    dcg=lambda values:sum((2**v-1)/log2(i+2) for i,v in enumerate(values))
    ideal=dcg(sorted(labels.values(),reverse=True)[:k])
    return {"precision@5":hits/k,"recall@5":hits/len(relevant) if relevant else 0,
        "mrr":next((1/(i+1) for i,v in enumerate(ids) if v in relevant),0),
        "ndcg@5":dcg([labels[i] for i in top])/ideal if ideal else 0}

def run(path=ROOT/"data/benchmark.json",encoder=None):
    candidates,jobs=load_fixture(path)
    rows=[]; drafts=[]; timings=[]
    for candidate,split,labels in candidates:
        start=time.perf_counter()
        rankings=rank(candidate,jobs,encoder)
        timings.append((time.perf_counter()-start)*1000)
        for method,ranking in rankings.items():
            ids=[r["job_id"] for r in ranking]
            rows.append({"candidate":candidate.id,"split":split,"method":method,"ranking":ids,**metrics(ids,labels)})
        # Paired comparison against a naive, role-agnostic evidence selector, not the historical LLM.
        graph=build_graph()
        for job in jobs:
            if labels[job.id]!=2: continue
            eligible={e["id"] for e in choices_for(candidate,job)}
            baseline=[e.id for e in candidate.evidence[:2]]
            final=graph.invoke({"candidate":candidate,"job":job})
            ids=list(final["draft"].evidence_ids) if final.get("draft") else []
            drafts.append({"candidate":candidate.id,"split":split,"job":job.id,
                "baseline_selected":len(baseline),"baseline_irrelevant":len(set(baseline)-eligible),
                "grounded_selected":len(ids),"grounded_irrelevant":len(set(ids)-eligible),
                "grounded_status":final["status"],"grounded_words":len(final["draft"].body.split()) if final.get("draft") else 0})
    aggregates={}
    for split in ["dev","test"]:
        aggregates[split]={}
        for method in sorted({r["method"] for r in rows}):
            sub=[r for r in rows if r["split"]==split and r["method"]==method]
            aggregates[split][method]={key:round(statistics.mean(r[key] for r in sub),6) for key in ("precision@5","recall@5","mrr","ndcg@5")}
    return {"fixture_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),"candidates":len(candidates),"jobs":len(jobs),"pairs":len(candidates)*len(jobs),
        "metrics":aggregates,"per_query":rows,"draft_pairs":drafts,"median_all_rankers_ms":statistics.median(timings),
        "environment":{"python":platform.python_version(),"platform":platform.platform()}}

def compare(reference, report):
    """Require identical rankings/labels; tolerate only binary floating-point roundoff."""
    for key in ("fixture_sha256", "metrics", "draft_pairs", "model"):
        if reference.get(key) != report.get(key):
            raise SystemExit(f"Reproduction mismatch: {key}")
    old, new = reference["per_query"], report["per_query"]
    if len(old) != len(new):
        raise SystemExit("Reproduction mismatch: per_query length")
    float_keys = {"precision@5", "recall@5", "mrr", "ndcg@5"}
    for a, b in zip(old, new):
        if set(a) != set(b):
            raise SystemExit("Reproduction mismatch: per_query schema")
        for key in a:
            same = isclose(a[key], b[key], rel_tol=0, abs_tol=1e-12) if key in float_keys else a[key] == b[key]
            if not same:
                raise SystemExit(f"Reproduction mismatch: {a['candidate']}/{a['method']}/{key}: {a[key]} != {b[key]}")

def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--model-dir",type=Path);p.add_argument("--compare",type=Path)
    args=p.parse_args()
    encoder=None
    if args.model_dir:
        from .semantic import encoder as make_encoder
        encoder=make_encoder(args.model_dir)
    report=run(encoder=encoder)
    if args.model_dir:
        from .semantic import hashes, REVISION
        report["model"]={"revision":REVISION,"sha256":hashes(args.model_dir)}
    if args.compare:
        reference=json.loads(args.compare.read_text(encoding="utf-8"))
        compare(reference, report)
    args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"metrics":report["metrics"],"draft_pairs":len(report["draft_pairs"]),"median_ms":report["median_all_rankers_ms"]},indent=2))
if __name__=="__main__":main()
