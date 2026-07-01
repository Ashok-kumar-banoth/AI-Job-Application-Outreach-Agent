"""
nodes.py

Contains all LangGraph nodes for the
AI Job Application & Outreach Agent.
"""

import json
import re
from datetime import datetime

from config import llm
from gmail_tools import send_email

from prompts import (
    DRAFT_EMAIL_PROMPT,
    REVIEW_EMAIL_PROMPT,
    IMPROVE_EMAIL_PROMPT,
)

from resume_parser import extract_resume_text
from company_research import research_company
from skill_matcher import match_resume_to_job

from state import AgentState


# ==========================================================
# Resume Parser Node
# ==========================================================

def parse_resume_node(state: AgentState) -> AgentState:

    print("\nParsing Resume...")

    state["resume_text"] = extract_resume_text(
        state["resume_path"]
    )

    return state


# ==========================================================
# Company Research Node
# ==========================================================

def company_research_node(state: AgentState) -> AgentState:

    print("\nResearching Company...")

    state["company_summary"] = research_company(
        state["company_name"]
    )

    return state


# ==========================================================
# Skill Matcher Node
# ==========================================================

def skill_match_node(state: AgentState) -> AgentState:

    print("\nMatching Resume with Job Description...")

    state["skill_analysis"] = match_resume_to_job(
        state["resume_text"],
        state["job_description"],
    )

    return state


# ==========================================================
# Draft Email Node
# ==========================================================

def draft_email_node(state: AgentState) -> AgentState:

    print("\nGenerating Email Draft...")

    prompt = DRAFT_EMAIL_PROMPT.format(
        company=state["company_name"],
        role=state["role"],
        recipient=state["recruiter_name"] if state["recruiter_name"].strip() else "Hiring Manager",
        company_summary=state["company_summary"],
        skill_analysis=state["skill_analysis"],
        context=state["context"],
        user_name=state["user_name"],
    )

    response = llm.invoke(prompt)

    email_text = response.content.strip()

    # DEBUG (remove later if you want)
    print("\n========== RAW LLM OUTPUT ==========\n")
    print(email_text)
    print("\n===================================\n")

    subject = ""
    body = ""

    subject_match = re.search(
        r"Subject:\s*(.*)",
        email_text,
        re.IGNORECASE,
    )

    if subject_match:
        subject = subject_match.group(1).strip()

    body_match = re.search(
        r"Body:\s*([\s\S]*)",
        email_text,
        re.IGNORECASE,
    )

    if body_match:
        body = body_match.group(1).strip()

    state["subject"] = subject
    state["email_body"] = body

    return state


# ==========================================================
# Review Email Node
# ==========================================================

def review_email_node(state: AgentState) -> AgentState:

    print("\nReviewing Email...")

    email = f"""
Subject:
{state['subject']}

Body:
{state['email_body']}
"""

    prompt = REVIEW_EMAIL_PROMPT.format(email=email)

    response = llm.invoke(prompt)

    review = response.content.strip()

    state["review_feedback"] = review

    score = 0.0

    score_match = re.search(
        r"Overall Score:\s*([0-9]+(?:\.[0-9]+)?)",
        review,
        re.IGNORECASE,
    )

    if score_match:
        score = float(score_match.group(1))

        # normalize if score is out of 100
        if score > 10:
            score = score / 10

    state["email_score"] = score

    if score >= 8:
        state["review_status"] = "PASS"
    else:
        state["review_status"] = "FAIL"

    return state


# ==========================================================
# Improve Email Node
# ==========================================================

def improve_email_node(state: AgentState) -> AgentState:

    print("\nImproving Email...")

    email = f"""
Subject:
{state['subject']}

Body:
{state['email_body']}
"""

    prompt = IMPROVE_EMAIL_PROMPT.format(
        feedback=state["review_feedback"],
        email=email,
        user_name=state["user_name"],
    )

    response = llm.invoke(prompt)

    improved = response.content.strip()

    subject = ""
    body = ""

    subject_match = re.search(
        r"Subject:\s*(.*)",
        improved,
        re.IGNORECASE,
    )

    if subject_match:
        subject = subject_match.group(1).strip()

    body_match = re.search(
        r"Body:\s*([\s\S]*)",
        improved,
        re.IGNORECASE,
    )

    if body_match:
        body = body_match.group(1).strip()

    state["subject"] = subject
    state["email_body"] = body

    state["iterations"] += 1

    return state


# ==========================================================
# Send Email Node
# ==========================================================

def send_email_node(state: AgentState) -> AgentState:

    print("\nSending Email...")

    try:
        send_email(
            to_email=state["recruiter_email"],
            subject=state["subject"],
            body=state["email_body"],
            attachment_path=state["resume_path"],
        )

        state["send_status"] = "SUCCESS"

    except Exception as e:
        print(f"\nEmail sending failed:\n{e}")
        state["send_status"] = "FAILED"

    return state


# ==========================================================
# Save Log Node
# ==========================================================

def save_log_node(state: AgentState) -> AgentState:

    print("\nSaving Logs...")

    state["timestamp"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    report = f"""
==========================================================
AI JOB APPLICATION AGENT REPORT
==========================================================

Timestamp:
{state["timestamp"]}

Company: {state["company_name"]}
Role: {state["role"]}
Recruiter: {state["recruiter_name"]}
Recipient: {state["recruiter_email"]}

==========================================================

COMPANY RESEARCH
{state["company_summary"]}

==========================================================

SKILL ANALYSIS
{state["skill_analysis"]}

==========================================================

EMAIL SUBJECT
{state["subject"]}

==========================================================

EMAIL BODY
{state["email_body"]}

==========================================================

REVIEW STATUS
{state["review_status"]}

EMAIL SCORE
{state["email_score"]}/10

ITERATIONS
{state["iterations"]}

SEND STATUS
{state["send_status"]}

==========================================================
"""

    text_file = f"outputs/email_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"

    with open(text_file, "w", encoding="utf-8") as f:
        f.write(report)

    json_file = f"outputs/email_log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    data = dict(state)

    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

    print(f"Text log saved: {text_file}")
    print(f"JSON log saved: {json_file}")

    return state