"""
company_research.py

Researches a company using DuckDuckGo Search
and summarizes the company for personalized
job application emails.
"""

from ddgs import DDGS
from config import llm


def research_company(company_name: str) -> str:
    """
    Research a company and generate a structured summary.
    """

    print(f"\nResearching {company_name}...")

    search_text = ""

    with DDGS() as ddgs:

        results = ddgs.text(
            f"{company_name} AI company overview products careers latest news",
            max_results=5,
        )

        for result in results:
            search_text += f"""
Title:
{result.get("title", "")}

Snippet:
{result.get("body", "")}

URL:
{result.get("href", "")}

----------------------------------
"""

    prompt = f"""
You are an expert career research assistant.

Below is search information collected about a company.

=============================
SEARCH RESULTS
=============================

{search_text}

=============================
TASK
=============================

Create a concise structured company profile.

Use ONLY the search results.

Return EXACTLY in this format.

Company Overview
- ...

AI / Technology Products
- ...

Recent Focus
- ...

Engineering Culture
- ...

Why this company is attractive
- ...

Technologies Used
- ...

Keep the answer under 250 words.

Do not invent information.
"""

    response = llm.invoke(prompt)

    return response.content.strip()