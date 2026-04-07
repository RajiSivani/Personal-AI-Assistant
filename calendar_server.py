"""
Calendar MCP Server
Exposes get_today_events as an MCP tool.
Uses Google Calendar API via OAuth2.
"""

import os
import json
import pickle
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Calendar Server")

TOKEN_PATH = Path(__file__).parent.parent / "tokens.json"
CREDS_PATH = Path(__file__).parent.parent / "credentials.json"


def _get_service():
    """Build and return an authenticated Google Calendar service."""
    try:
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build

        SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]
        creds = None

        if TOKEN_PATH.exists():
            creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                return None  # Not authenticated yet
            with open(TOKEN_PATH, "w") as f:
                f.write(creds.to_json())

        return build("calendar", "v3", credentials=creds)
    except Exception:
        return None


@mcp.tool()
def get_today_events() -> str:
    """
    Get all calendar events scheduled for today from Google Calendar.
    Use this when the user asks about their schedule, meetings, appointments,
    or what they have planned for today.
    Returns a list of events with titles, times, and locations.
    If Google Calendar is not connected, returns a message explaining how to connect.
    """
    service = _get_service()
    if service is None:
        return json.dumps({
            "status": "not_connected",
            "message": "Google Calendar is not connected. Visit http://localhost:3000/auth/google to connect.",
            "events": []
        })

    try:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        start = datetime(now.year, now.month, now.day, tzinfo=timezone.utc)
        end = datetime(now.year, now.month, now.day, 23, 59, 59, tzinfo=timezone.utc)

        result = service.events().list(
            calendarId="primary",
            timeMin=start.isoformat(),
            timeMax=end.isoformat(),
            singleEvents=True,
            orderBy="startTime",
            maxResults=15,
        ).execute()

        events = []
        for e in result.get("items", []):
            is_all_day = "date" in e["start"] and "dateTime" not in e["start"]
            time_str = "All day"
            if not is_all_day:
                s = datetime.fromisoformat(e["start"]["dateTime"]).strftime("%I:%M %p")
                en = datetime.fromisoformat(e["end"]["dateTime"]).strftime("%I:%M %p")
                time_str = f"{s} – {en}"
            events.append({
                "title": e.get("summary", "Untitled"),
                "time": time_str,
                "location": e.get("location", ""),
                "all_day": is_all_day,
            })

        return json.dumps({
            "status": "ok",
            "date": now.strftime("%A, %B %d %Y"),
            "event_count": len(events),
            "events": events,
        })
    except Exception as ex:
        return json.dumps({"status": "error", "message": str(ex), "events": []})


if __name__ == "__main__":
    mcp.run()
