"""
skill_matcher.py

Analyzes a resume against a job description.
"""

from config import llm


def match_resume_to_job(resume_text: str, job_description: str) -> str:
    """
    Compare a structured resume with a job description
    and generate a recruiter-style analysis.
    """

    prompt = f"""
You are a Senior Technical Recruiter at Google.

Your task is to compare a candidate's resume with a job description.

==================================================
RESUME
==================================================

{resume_text}

==================================================
JOB DESCRIPTION
==================================================

{job_description}

==================================================
INSTRUCTIONS
==================================================

1. Calculate an overall match score (0-100%).

2. List ONLY skills that appear in BOTH:
   - Resume
   - Job Description

3. List missing skills separately.

4. Rank projects by relevance.

Priority order:

1. AI Agents
2. LangGraph
3. LangChain
4. Large Language Models
5. RAG
6. NLP
7. Machine Learning
8. Deep Learning
9. Computer Vision
10. Other projects

5. For every project explain in ONE sentence why it is relevant.

6. Mention only strengths supported by the resume.

7. Suggestions should only recommend realistic improvements.

8. Never invent projects or skills.

==================================================
RETURN FORMAT
==================================================

Overall Match Score: XX%

Matching Skills:
- ...

Missing Skills:
- ...

Relevant Projects:
- Project Name — Reason
- Project Name — Reason
- Project Name — Reason

Strengths:
- ...

Suggestions:
- ...
"""

    response = llm.invoke(prompt)

    return response.content.strip()