"""
test_gmail.py

Tests Gmail authentication and sending.
"""

from gmail_tools import send_email


def main():

    recipient = input("Recipient Email: ")

    subject = "Testing Gmail API"

    body = """
Hello,

This is a test email sent using the Gmail API.

If you received this email, the authentication and Gmail API integration
are working correctly.

Regards,
AI Outreach Agent
"""

    send_email(
        to_email=recipient,
        subject=subject,
        body=body,
    )


if __name__ == "__main__":
    main()