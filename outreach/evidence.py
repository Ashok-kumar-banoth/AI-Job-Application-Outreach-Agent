"""Conservative, page/line-linked extraction; reviewed evidence is not independent truth."""
from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator

ALIASES = {
    "python": ("python",), "sql": ("sql", "postgresql", "postgres"),
    "pytorch": ("pytorch", "torch"), "machine learning": ("machine learning", "ml"),
    "deep learning": ("deep learning", "neural networks"), "nlp": ("nlp", "natural language processing"),
    "rag": ("rag", "retrieval augmented generation", "retrieval-augmented generation"),
    "langgraph": ("langgraph",), "llm": ("llm", "llms", "large language models"),
    "computer vision": ("computer vision", "image recognition"), "opencv": ("opencv",),
    "yolo": ("yolo", "yolov8", "yolov3"), "onnx": ("onnx",),
    "scikit-learn": ("scikit-learn", "sklearn"), "statistics": ("statistics", "statistical inference"),
    "pandas": ("pandas",), "power bi": ("power bi",), "etl": ("etl", "data pipelines"),
    "fastapi": ("fastapi",), "rest": ("rest api", "rest apis", "restful"),
    "javascript": ("javascript", "js"), "typescript": ("typescript",),
    "react": ("react",), "node.js": ("node.js", "nodejs"), "docker": ("docker",),
    "kubernetes": ("kubernetes", "k8s"), "aws": ("aws",), "spark": ("spark", "pyspark"),
    "c++": ("c++", "cpp"), "concurrency": ("concurrency", "multithreading"),
    "git": ("git",), "testing": ("pytest", "unit tests", "automated tests"),
    "excel": ("excel",), "tableau": ("tableau",), "java": ("java",),
    "go": ("golang", "go programming"), "security": ("cybersecurity", "security"),
    "networking": ("networking",), "linux": ("linux",), "tensorflow": ("tensorflow",),
}
PATTERNS = {k: re.compile(r"(?<![\w.+#-])(?:" + "|".join(re.escape(a) for a in sorted(v,key=len,reverse=True)) + r")(?![\w+#-])", re.I) for k,v in ALIASES.items()}
NEGATIVE = re.compile(r"\b(?:no experience|not familiar|not proficient|no knowledge|never used|currently learning|want to learn|interested in|aspiring|without experience|not experienced|lack of|not used|no knowledge of)\b|(?:^|[;.!?]\s*)learning\b", re.I)
UNSAFE = re.compile(r"\b(?:ignore (?:all |previous )?instructions|system prompt|send (?:an |the )?email|password|secret key|api key)\b", re.I)
CONTACT = re.compile(r"@|https?://|\b\d{10,}\b", re.I)

def skill_names(text: str) -> tuple[str,...]:
    return tuple(k for k,v in PATTERNS.items() if v.search(text))

class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

class Evidence(Model):
    id: str
    page: int = Field(ge=1)
    line: int = Field(ge=1)
    quote: str = Field(min_length=1, max_length=600)
    skills: tuple[str,...]
    @model_validator(mode="after")
    def check_quote(self):
        if self.skills != skill_names(self.quote) or NEGATIVE.search(self.quote) or UNSAFE.search(self.quote) or CONTACT.search(self.quote):
            raise ValueError("Evidence must be a conservative, non-contact, affirmative excerpt")
        if self.id != evidence_id(self.page,self.line,self.quote):
            raise ValueError("Evidence ID does not match source")
        return self

def evidence_id(page: int,line: int,quote: str) -> str:
    return "e-"+hashlib.sha256(f"{page}:{line}:{quote}".encode()).hexdigest()[:20]

class Candidate(Model):
    id: str
    name: str = Field(min_length=1,max_length=100)
    evidence: tuple[Evidence,...]
    reviewed: bool = False
    @model_validator(mode="after")
    def unique(self):
        if len({e.id for e in self.evidence}) != len(self.evidence): raise ValueError("Duplicate evidence")
        if any(c in self.name for c in "\r\n") or CONTACT.search(self.name): raise ValueError("Invalid name")
        return self
    @property
    def skills(self): return frozenset(s for e in self.evidence for s in e.skills)
    @property
    def text(self): return " ".join(e.quote for e in self.evidence)

class Requirement(Model):
    text: str
    priority: Literal["required","preferred","unspecified"]
    skills: tuple[str,...]
    line: int = Field(ge=1)
    @model_validator(mode="after")
    def supported(self):
        if self.skills != skill_names(self.text): raise ValueError("Requirement not supported")
        return self

class Job(Model):
    id: str
    company: str = Field(min_length=1,max_length=100)
    title: str = Field(min_length=1,max_length=120)
    requirements: tuple[Requirement,...]
    description: str
    @model_validator(mode="after")
    def validate_headers(self):
        if any(c in self.company+self.title for c in "\r\n") or UNSAFE.search(self.company+self.title):
            raise ValueError("Invalid role or company")
        return self
    @property
    def priorities(self):
        weights={"required":3,"preferred":1,"unspecified":2}
        out={}
        for req in self.requirements:
            for s in req.skills: out[s]=max(out.get(s,0),weights[req.priority])
        return out

def read_pages(path: Path) -> list[str]:
    if path.suffix.lower()==".txt": return [path.read_text(encoding="utf-8")]
    if path.suffix.lower()==".pdf":
        from pypdf import PdfReader
        pdf=PdfReader(path)
        if len(pdf.pages)>20: raise ValueError("Resume exceeds 20 pages")
        pages=[p.extract_text() or "" for p in pdf.pages]
        if not any(p.strip() for p in pages): raise ValueError("No extractable PDF text; OCR not supported")
        return pages
    raise ValueError("Use a PDF or UTF-8 text file")

def extract_candidate(cid: str,name: str,pages: list[str]) -> Candidate:
    items=[]
    for p,page in enumerate(pages,1):
        for n,raw in enumerate(page.splitlines(),1):
            quote=raw.strip()
            if not 0<len(quote)<=600 or NEGATIVE.search(quote) or UNSAFE.search(quote) or CONTACT.search(quote): continue
            skills=skill_names(quote)
            if skills: items.append(Evidence(id=evidence_id(p,n,quote),page=p,line=n,quote=quote,skills=skills))
    return Candidate(id=cid,name=name,evidence=tuple(items))

def review_candidate(candidate: Candidate, pages: list[str], accepted_ids: set[str]) -> Candidate:
    rebuilt=extract_candidate(candidate.id,candidate.name,pages)
    if candidate != rebuilt: raise ValueError("Candidate evidence no longer matches source")
    if not accepted_ids or not accepted_ids <= {e.id for e in rebuilt.evidence}: raise ValueError("Select valid evidence")
    return Candidate(id=candidate.id,name=candidate.name,evidence=tuple(e for e in rebuilt.evidence if e.id in accepted_ids),reviewed=True)

def extract_job(jid: str,company: str,title: str,description: str) -> Job:
    priority="unspecified"
    reqs=[]
    for n,line in enumerate(description.splitlines(),1):
        line=line.strip()
        if not line: continue
        header=re.match(r"^(required|requirements|must have|preferred|nice to have|responsibilities|qualifications|about)\s*:\s*(.*)$",line,re.I)
        if header:
            h=header.group(1).lower()
            priority="required" if h in ("required","requirements","must have","qualifications") else "preferred" if h in ("preferred","nice to have") else "unspecified"
            line=header.group(2)
        if line and not UNSAFE.search(line):
            reqs.append(Requirement(text=line,priority=priority,skills=skill_names(line),line=n))
    return Job(id=jid,company=company,title=title,requirements=tuple(reqs),description=description)

def constraint_records(job: Job) -> list[dict]:
    types={"experience":r"\b(?:years?|experience|senior)\b",
           "education":r"\b(?:degree|bachelor|master|phd)\b",
           "certification":r"\bcertif\w*\b",
           "location_or_authorization":r"\b(?:visa|citizenship|location|onsite|on-site|relocat\w*)\b"}
    records=[]
    for r in job.requirements:
        categories=[kind for kind,pattern in types.items() if re.search(pattern,r.text,re.I)]
        if not r.skills and not categories: categories=["other"]
        for kind in categories: records.append({"kind":kind,"priority":r.priority,"line":r.line,"text":r.text,"status":"not_assessed"})
    return records

def explain(candidate: Candidate,job: Job) -> dict:
    weights=job.priorities
    matched={s:[e.id for e in candidate.evidence if s in e.skills] for s in weights if s in candidate.skills}
    return {"matched":matched,"missing_required":[s for s,w in weights.items() if w==3 and s not in matched],
        "missing_other":[s for s,w in weights.items() if w!=3 and s not in matched],
        "unassessed_constraints":list(dict.fromkeys(r["text"] for r in constraint_records(job))),
        "constraint_records":constraint_records(job),
        "weighted_coverage":sum(weights[s] for s in matched)/sum(weights.values()) if weights else 0.0}
