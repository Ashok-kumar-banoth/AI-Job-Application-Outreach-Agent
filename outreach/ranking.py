"""Fixed comparisons; no ranking labels enter model fitting."""
from __future__ import annotations
from collections import Counter
from math import log
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import TruncatedSVD
from sklearn.preprocessing import normalize
from .evidence import Candidate, Job, explain

METHODS=("overlap","weighted","tfidf","bm25","lsa","hybrid")
def tokenize(text): return re.findall(r"[a-z0-9][a-z0-9.+#-]*",text.lower())

def bm25(query,docs):
    ds=[Counter(tokenize(d)) for d in docs]; q=sorted(set(tokenize(query)))
    avg=sum(sum(d.values()) for d in ds)/len(ds) or 1
    scores=[]
    for d in ds:
        length=sum(d.values()); score=0.0
        for term in q:
            df=sum(term in other for other in ds)
            if not df or not d[term]: continue
            idf=log(1+(len(ds)-df+.5)/(df+.5))
            score += idf*d[term]*2.5/(d[term]+1.5*(.25+.75*length/avg))
        scores.append(score)
    return np.asarray(scores)

def reciprocal_rank_fusion(scores,ids,k=60):
    ranks=np.zeros(len(ids))
    for values in scores:
        ordered=sorted(range(len(ids)),key=lambda i:(-round(float(values[i]),10),ids[i]))
        # Equal raw scores receive equal ranks instead of manufactured signal.
        last=None; rank=0
        for pos,i in enumerate(ordered,1):
            value=round(float(values[i]),10)
            if value!=last: rank=pos; last=value
            ranks[i]+=1/(k+rank)
    return ranks

def rank(candidate: Candidate,jobs: list[Job],embedding=None):
    if not jobs or not candidate.reviewed: raise ValueError("Reviewed evidence and jobs required")
    ids=[j.id for j in jobs]
    if len(set(ids))!=len(ids): raise ValueError("Duplicate job IDs")
    docs=[j.title+" "+ " ".join(r.text for r in j.requirements) for j in jobs]
    explanations=[explain(candidate,j) for j in jobs]
    overlap=np.array([len(e["matched"])/len(j.priorities) if j.priorities else 0 for e,j in zip(explanations,jobs)])
    weighted=np.array([e["weighted_coverage"] for e in explanations])
    # Index fit only on available job corpus, never relevance labels or candidate.
    v=TfidfVectorizer(tokenizer=tokenize,token_pattern=None,sublinear_tf=True,ngram_range=(1,2))
    try:
        mat=v.fit_transform(docs); q=v.transform([candidate.text])
        tfidf=(mat@q.T).toarray().ravel()
        n=min(8,mat.shape[0]-1,mat.shape[1]-1)
        if n>=2:
            svd=TruncatedSVD(n_components=n,random_state=42)
            d=normalize(svd.fit_transform(mat)); u=normalize(svd.transform(q))
            lsa=(d@u.T).ravel()
        else: lsa=tfidf.copy()
    except ValueError: tfidf=lsa=np.zeros(len(docs))
    sparse=bm25(candidate.text,docs)
    scores={"overlap":overlap,"weighted":weighted,"tfidf":tfidf,"bm25":sparse,"lsa":lsa}
    scores["hybrid"]=reciprocal_rank_fusion([weighted,sparse,lsa],ids)
    scores["hybrid_no_skill"]=reciprocal_rank_fusion([sparse,lsa],ids)
    scores["hybrid_no_lexical"]=reciprocal_rank_fusion([weighted,lsa],ids)
    scores["hybrid_no_lsa"]=reciprocal_rank_fusion([weighted,sparse],ids)
    if embedding is not None:
        vec=np.asarray(embedding([candidate.text,*docs]),dtype=float)
        if vec.ndim!=2 or len(vec)!=len(docs)+1 or not np.isfinite(vec).all(): raise ValueError("Invalid embedding matrix")
        vec=normalize(vec); scores["dense"]=(vec[1:]@vec[0])
        scores["hybrid_dense"]=reciprocal_rank_fusion([weighted,sparse,scores["dense"]],ids)
    return {name:[{"job_id":ids[i],"score":round(float(vals[i]),10),**explanations[i]} for i in sorted(range(len(ids)),key=lambda i:(-round(float(vals[i]),10),ids[i]))] for name,vals in scores.items()}
