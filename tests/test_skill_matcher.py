from resume_parser import extract_resume_text
from skill_matcher import match_resume_to_job

resume = extract_resume_text("resumes/resume.pdf")

job_description = """
AI Architect Intern

Requirements:
Python
Machine Learning
LLMs
LangChain
LangGraph
RAG
REST APIs
Docker
Cloud
NLP
"""

result = match_resume_to_job(
    resume,
    job_description,
)

print(result)