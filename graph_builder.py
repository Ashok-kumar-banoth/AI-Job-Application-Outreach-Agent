"""
graph_builder.py

Builds the LangGraph workflow for the
AI Job Application & Outreach Agent.
"""

from langgraph.graph import StateGraph, END

from state import AgentState

from nodes import (
    parse_resume_node,
    company_research_node,
    skill_match_node,
    draft_email_node,
    review_email_node,
    improve_email_node,
    send_email_node,
    save_log_node,
)


# ==========================================================
# Intelligent Review Router
# ==========================================================

def review_router(state: AgentState):
    """
    Decide the next step based on email quality score.
    """

    score = state.get("email_score", 0)
    iterations = state.get("iterations", 0)

    print(f"\nEmail Score : {score}/10")
    print(f"Iterations  : {iterations}")

    # Excellent email
    if score >= 9:
        print("\nExcellent email. Sending directly.")
        return "send"

    # Good email -> Improve once
    if 8 <= score < 9:

        if iterations >= 1:
            print("\nImproved once. Sending email.")
            return "send"

        print("\nImproving email once...")
        return "improve"

    # Weak email -> Maximum 3 improvements
    if iterations >= 3:
        print("\nMaximum improvement iterations reached.")
        return "send"

    print("\nEmail needs improvement...")
    return "improve"


# ==========================================================
# Build Graph
# ==========================================================

def build_graph():

    workflow = StateGraph(AgentState)

    # ======================================================
    # Nodes
    # ======================================================

    workflow.add_node("resume_parser", parse_resume_node)

    workflow.add_node("company_research", company_research_node)

    workflow.add_node("skill_match", skill_match_node)

    workflow.add_node("draft", draft_email_node)

    workflow.add_node("review", review_email_node)

    workflow.add_node("improve", improve_email_node)

    workflow.add_node("send", send_email_node)

    workflow.add_node("save_log", save_log_node)

    # ======================================================
    # Entry Point
    # ======================================================

    workflow.set_entry_point("resume_parser")

    # ======================================================
    # Normal Flow
    # ======================================================

    workflow.add_edge(
        "resume_parser",
        "company_research",
    )

    workflow.add_edge(
        "company_research",
        "skill_match",
    )

    workflow.add_edge(
        "skill_match",
        "draft",
    )

    workflow.add_edge(
        "draft",
        "review",
    )

    workflow.add_edge(
        "improve",
        "review",
    )

    workflow.add_edge(
        "send",
        "save_log",
    )

    workflow.add_edge(
        "save_log",
        END,
    )

    # ======================================================
    # Intelligent Conditional Routing
    # ======================================================

    workflow.add_conditional_edges(
        "review",
        review_router,
        {
            "send": "send",
            "improve": "improve",
        },
    )

    return workflow.compile()