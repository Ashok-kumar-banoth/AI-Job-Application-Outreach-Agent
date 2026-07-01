"""
utils.py

Utility functions for the AI Job Application Agent.
Adds professional logging, formatting, and UX polish.
"""

import os
import time
from datetime import datetime


# ==========================================================
# Header
# ==========================================================

def print_header():
    print("\n" + "=" * 60)
    print("      AI Job Application & Outreach Agent")
    print("=" * 60)


# ==========================================================
# Output Directory
# ==========================================================

def create_output_directory():
    if not os.path.exists("outputs"):
        os.makedirs("outputs")


# ==========================================================
# Success Message
# ==========================================================

def print_success(message: str):
    print("\n" + "✓" * 60)
    print(f"[SUCCESS] {message}")
    print("✓" * 60 + "\n")


# ==========================================================
# Error Message
# ==========================================================

def print_error(message: str):
    print("\n" + "✗" * 60)
    print(f"[ERROR] {message}")
    print("✗" * 60 + "\n")


# ==========================================================
# Timer Utility
# ==========================================================

class Timer:
    """
    Measures execution time of workflow.
    """

    def __init__(self):
        self.start_time = None
        self.end_time = None

    def start(self):
        self.start_time = time.time()

    def stop(self):
        self.end_time = time.time()

    def duration(self):
        if self.start_time and self.end_time:
            return round(self.end_time - self.start_time, 2)
        return 0


# ==========================================================
# Workflow Summary
# ==========================================================

def print_workflow_summary(state: dict, duration: float):
    print("\n" + "=" * 60)
    print("            WORKFLOW SUMMARY")
    print("=" * 60)

    print(f"\nReview Status : {state.get('review_status', 'N/A')}")
    print(f"Email Score    : {state.get('email_score', 'N/A')}")
    print(f"Iterations     : {state.get('iterations', 0)}")
    print(f"Send Status    : {state.get('send_status', 'N/A')}")
    print(f"Timestamp      : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Execution Time : {duration}s")

    print("\n" + "=" * 60)
    print("AI Job Application Agent Completed Successfully")
    print("=" * 60 + "\n")