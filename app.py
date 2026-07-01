"""
app.py

Main entry point for the
AI Job Application & Outreach Agent.
"""

from graph_builder import build_graph

from utils import (
    print_header,
    create_output_directory,
    print_success,
    print_error,
    Timer,
    print_workflow_summary,
)


def main():

    # --------------------------------------------------
    # Setup
    # --------------------------------------------------

    create_output_directory()

    print_header()

    timer = Timer()
    timer.start()

    print("\n========== USER INPUT ==========\n")

    company = input("Company Name: ").strip()

    role = input("Role: ").strip()

    recruiter_name = input("Recruiter Name: ").strip()

    recruiter_email = input("Recruiter Email: ").strip()

    user_name = input("Your Name: ").strip()

    resume_path = input("Resume PDF Path: ").strip()

    print("\nPaste the complete Job Description.")
    print("Type END on a new line when finished.\n")

    lines = []

    while True:

        line = input()

        if line.strip().upper() == "END":
            break

        lines.append(line)

    job_description = "\n".join(lines)

    context = input("\nAdditional Context (Optional): ").strip()

    # --------------------------------------------------
    # Initial State
    # --------------------------------------------------

    initial_state = {

        # User Input
        "company_name": company,
        "role": role,
        "recruiter_name": recruiter_name,
        "recruiter_email": recruiter_email,
        "user_name": user_name,

        "resume_path": resume_path,
        "job_description": job_description,
        "context": context,

        # Resume Parsing
        "resume_text": "",

        # Company Research
        "company_summary": "",

        # Skill Matching
        "skill_analysis": "",

        # Email
        "subject": "",
        "email_body": "",

        # Review
        "review_status": "",
        "review_feedback": "",
        "email_score": 0.0,

        # Workflow
        "iterations": 0,

        # Sending
        "send_status": "",

        # Logging
        "timestamp": "",
    }

    graph = build_graph()

    print("\n" + "=" * 60)
    print("Starting AI Workflow...")
    print("=" * 60)

    try:

        final_state = graph.invoke(initial_state)

    except Exception as e:

        timer.stop()

        print_error(str(e))

        return

    timer.stop()

    print_success("Workflow Completed Successfully")

    # --------------------------------------------------
    # Email
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("FINAL EMAIL")
    print("=" * 60)

    print("\nSubject:\n")

    print(final_state["subject"])

    print("\nBody:\n")

    print(final_state["email_body"])

    # --------------------------------------------------
    # Company Research
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("COMPANY RESEARCH")
    print("=" * 60)

    print()

    print(final_state["company_summary"])

    # --------------------------------------------------
    # Skill Match
    # --------------------------------------------------

    print("\n" + "=" * 60)
    print("SKILL MATCH ANALYSIS")
    print("=" * 60)

    print()

    print(final_state["skill_analysis"])

    # --------------------------------------------------
    # Summary
    # --------------------------------------------------

    print_workflow_summary(
        final_state,
        timer.duration(),
    )


if __name__ == "__main__":
    main()