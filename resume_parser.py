"""
resume_parser.py

Extracts structured information from resume text
instead of raw dumping.
"""

from PyPDF2 import PdfReader
from config import llm


def extract_resume_text(pdf_path: str) -> str:
    """
    Extract structured resume information.
    """

    print("\nExtracting Resume...")

    # -----------------------------
    # Step 1: Read PDF
    # -----------------------------

    reader = PdfReader(pdf_path)

    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    # -----------------------------
    # Step 2: Structured extraction
    # -----------------------------

    prompt = f"""
You are a resume parsing expert.

Extract structured information from the resume below.

=========================
RESUME
=========================

{text}

=========================
TASK
=========================

Return EXACTLY in this format:

Skills:
- ...

Projects:
- Project Name — short description

Education:
- ...

Experience:
- ...

Additional Notes:
- Only include important technical information
- Ignore irrelevant text
- Do not invent anything
"""

    response = llm.invoke(prompt)

    return response.content.strip()