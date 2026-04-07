"""
Email MCP Server
Exposes send_email as an MCP tool.
Uses SMTP via smtplib (no extra library needed beyond standard Python).
"""

import os
import smtplib
import json
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Email Server")

SMTP_HOST = os.getenv("SMTP_HOST", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER", "")
SMTP_PASS = os.getenv("SMTP_PASS", "")


@mcp.tool()
def send_email(to: str, subject: str, body: str, html: bool = False) -> str:
    """
    Send an email to a specified address with a subject and body.
    Use this when the user wants to email themselves a summary, briefing,
    news digest, schedule, or any other content.
    The 'body' should be a well-formatted readable message.
    Set html=True if the body contains HTML formatting.
    Returns confirmation that the email was sent or an error message.
    """
    if not SMTP_USER or not SMTP_PASS:
        return "Error: Email credentials (SMTP_USER, SMTP_PASS) not configured in .env"

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"Daily Assistant <{SMTP_USER}>"
        msg["To"] = to

        content_type = "html" if html else "plain"
        msg.attach(MIMEText(body, content_type))

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
            server.ehlo()
            server.starttls()
            server.login(SMTP_USER, SMTP_PASS)
            server.sendmail(SMTP_USER, to, msg.as_string())

        return json.dumps({
            "status": "sent",
            "to": to,
            "subject": subject,
            "message": f"Email successfully sent to {to}",
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


if __name__ == "__main__":
    mcp.run()
