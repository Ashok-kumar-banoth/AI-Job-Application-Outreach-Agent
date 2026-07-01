"""
state.py

Defines the shared state for the
AI Job Application & Outreach Agent.
"""

from typing import TypedDict


class AgentState(TypedDict):
    """
    Shared state passed between all LangGraph nodes.
    """

    # =====================================================
    # User Input
    # =====================================================

    company_name: str
    role: str
    recruiter_name: str
    recruiter_email: str
    user_name: str

    # Resume & Job Information
    resume_path: str
    job_description: str

    # Optional user context
    context: str

    # =====================================================
    # AI Knowledge
    # =====================================================

    # Extracted from resume
    resume_text: str

    # Company research summary
    company_summary: str

    # Resume vs Job analysis
    skill_analysis: str

    # =====================================================
    # Email Draft
    # =====================================================

    subject: str
    email_body: str

    # =====================================================
    # Review
    # =====================================================

    review_status: str
    review_feedback: str

    # Overall email quality score (0–10)
    email_score: float

    # =====================================================
    # Workflow
    # =====================================================

    iterations: int

    # =====================================================
    # Email Sending
    # =====================================================

    send_status: str

    # =====================================================
    # Logging
    # =====================================================

    timestamp: str