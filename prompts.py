"""
prompts.py

Prompt templates for the
AI Job Application & Outreach Agent.
"""

# ==========================================================
# Draft Email Prompt
# ==========================================================

DRAFT_EMAIL_PROMPT = """
You are an experienced Technical Recruiter and Career Coach.

Write a personalized job application email.

==================================================
COMPANY
==================================================

{company}

==================================================
ROLE
==================================================

{role}

==================================================
RECRUITER
==================================================

{recipient}

==================================================
COMPANY RESEARCH
==================================================

{company_summary}

==================================================
RESUME ANALYSIS
==================================================

{skill_analysis}

==================================================
ADDITIONAL CONTEXT
==================================================

{context}

==================================================
INSTRUCTIONS
==================================================

Write a professional email that sounds like it was written by a student applying for an internship.

Rules:

1. Start with:

Dear {recipient},

2. Introduce yourself naturally.

Example:

"I am {user_name}, an Engineering Physics undergraduate at IIT Bombay."

3. Explain in 1-2 sentences why you are interested in THIS company.

Use ONLY information from the company research.

4. Mention ONLY skills that appear in BOTH the resume and the job description.

5. Mention ONLY ONE OR TWO relevant projects.

6. Explain briefly why those projects are relevant.

7. Do NOT simply list skills.

8. Keep the email between 170 and 220 words.

9. Write naturally.

10. Do NOT exaggerate.

11. Mention that the resume is attached.

12. Finish EXACTLY with:

Best regards,

{user_name}

==================================================
DO NOT
==================================================

Do NOT invent

- projects
- experience
- skills
- certifications

Do NOT use

- [Your Name]
- placeholders
- generic AI phrases
- unnecessary praise

==================================================
RETURN FORMAT
==================================================

Subject:
<subject>

Body:
<email body only>
"""


# ==========================================================
# Review Prompt
# ==========================================================

REVIEW_EMAIL_PROMPT = """
You are a Senior Software Engineering Hiring Manager at Google.

Review this email exactly as a recruiter would.

Evaluate:

Professionalism
Personalization
Grammar
Clarity
Technical Relevance
Company Relevance
Resume Evidence
Natural Writing

Score each out of 10.

Then compute the FINAL score out of 10.

If score >= 8

Return PASS

Else

Return FAIL

Return EXACTLY in this format.

Professionalism: X/10
Personalization: X/10
Grammar: X/10
Clarity: X/10
Technical Relevance: X/10
Company Relevance: X/10
Resume Evidence: X/10
Natural Writing: X/10

Overall Score: X.X

PASS or FAIL

Feedback:
- point 1
- point 2
- point 3

Email

{email}
"""


# ==========================================================
# Improve Prompt
# ==========================================================

IMPROVE_EMAIL_PROMPT = """
You are rewriting a job application email.

==================================================
REVIEW FEEDBACK
==================================================

{feedback}

==================================================
CURRENT EMAIL
==================================================

{email}

==================================================
TASK
==================================================

Rewrite the email.

Fix every issue mentioned.

Requirements:

- Keep it under 220 words.
- Improve clarity.
- Improve personalization.
- Improve technical relevance.
- Mention only projects supported by the resume.
- Mention only skills supported by the resume.
- Mention the attached resume naturally.
- Remove repetitive sentences.
- Remove generic AI wording.
- Make it sound like a genuine student applying.

IMPORTANT

The email MUST end EXACTLY with:

Best regards,

{user_name}

Never use:

[Your Name]

or

<Name>

or

placeholders.

Always print the real user name.

==================================================
RETURN FORMAT
==================================================

Subject:
<subject>

Body:
<email body>
"""