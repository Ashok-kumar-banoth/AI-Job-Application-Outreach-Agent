"""
gmail_tools.py

Handles Gmail authentication and email sending
using the official Gmail API.
"""

import os
import base64
import mimetypes

from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build


# Gmail permission
SCOPES = ["https://www.googleapis.com/auth/gmail.send"]

# OAuth files
CREDENTIALS_FILE = "credentials.json"
TOKEN_FILE = "token.json"


def authenticate_gmail():
    """
    Authenticates the user and returns Gmail service.
    """

    creds = None

    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(
            TOKEN_FILE,
            SCOPES,
        )

    if not creds or not creds.valid:

        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())

        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CREDENTIALS_FILE,
                SCOPES,
            )

            creds = flow.run_local_server(port=0)

        with open(TOKEN_FILE, "w") as token:
            token.write(creds.to_json())

    service = build("gmail", "v1", credentials=creds)
    return service


def send_email(
    to_email,
    subject,
    body,
    attachment_path=None,
):
    """
    Sends email using Gmail API with optional PDF attachment.
    """

    service = authenticate_gmail()

    message = MIMEMultipart()
    message["To"] = to_email
    message["Subject"] = subject

    # Email body
    message.attach(MIMEText(body, "plain"))

    # ==================================================
    # Attach Resume (if provided)
    # ==================================================

    if attachment_path and os.path.exists(attachment_path):

        content_type, encoding = mimetypes.guess_type(attachment_path)

        if content_type is None:
            content_type = "application/octet-stream"

        maintype, subtype = content_type.split("/", 1)

        with open(attachment_path, "rb") as file:

            attachment = MIMEBase(maintype, subtype)
            attachment.set_payload(file.read())

        encoders.encode_base64(attachment)

        filename = os.path.basename(attachment_path)

        attachment.add_header(
            "Content-Disposition",
            f'attachment; filename="{filename}"',
        )

        message.attach(attachment)

    # ==================================================
    # Encode message
    # ==================================================

    raw_message = base64.urlsafe_b64encode(
        message.as_bytes()
    ).decode()

    # ==================================================
    # Send email
    # ==================================================

    try:
        result = service.users().messages().send(
            userId="me",
            body={"raw": raw_message},
        ).execute()

        print("\nGmail API Response:")
        print(result)

        print("\nEmail sent successfully with attachment.")

        return result

    except Exception as e:

        print("\nFULL ERROR:")
        print(type(e))
        print(e)

        raise