"""Fictional, reproducible example for the dashboard; no personal records."""
from .evidence import extract_candidate, review_candidate, extract_job

DEMO_LINES = [
    "Built RAG applications using Python, LangGraph, FAISS, BM25 and LLMs.",
    "Built machine learning pipelines using Scikit-learn, Pandas and NumPy.",
    "Developed computer vision applications using YOLO, OpenCV and ONNX Runtime.",
    "Experience with Git, REST APIs, SQL, pytest and automated testing.",
]
DEMO_JOBS = [
    ("ai", "Demo Intelligence", "AI Engineer", "Required: Python, LangGraph, RAG, LLMs. Preferred: FAISS, BM25."),
    ("ds", "Demo Analytics", "Data Scientist", "Required: Python, SQL, Pandas, NumPy. Preferred: Scikit-learn, statistics."),
    ("cv", "Demo Vision AI", "Computer Vision Engineer", "Required: Python, Computer Vision, OpenCV, YOLO. Preferred: ONNX Runtime, PyTorch."),
    ("backend", "Demo Systems", "Backend Engineer", "Required: Python, REST APIs, PostgreSQL. Preferred: Docker, FastAPI."),
    ("mobile", "Demo Mobile", "Mobile App Developer", "Required: Swift, Kotlin, Flutter, React Native. Preferred: Dart, iOS, Android."),
]

def guided_demo():
    pages = ["\n".join(DEMO_LINES)]
    candidate = extract_candidate("demo", "Demo Candidate", pages)
    candidate = review_candidate(candidate, pages, {e.id for e in candidate.evidence})
    return candidate, [extract_job(*job) for job in DEMO_JOBS]
