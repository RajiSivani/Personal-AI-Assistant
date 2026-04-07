"""
Summary MCP Server
Exposes create_daily_summary as an MCP tool.
Takes structured data from other tools and formats it into
a readable daily briefing (plain text or HTML).
"""

import json
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Summary Server")


@mcp.tool()
def create_daily_summary(
    weather_json: str = "",
    news_json: str = "",
    calendar_json: str = "",
    format: str = "html",
) -> str:
    """
    Combine weather, news, and calendar data into a formatted daily briefing.
    Use this AFTER calling the weather, news, and/or calendar tools to combine
    their outputs into a single readable summary that can be displayed or emailed.
    Pass the raw JSON strings returned by the other tools.
    Set format to 'html' for an email-ready HTML version, or 'text' for plain text.
    Returns a formatted daily briefing string.
    """
    now = datetime.now()
    date_str = now.strftime("%A, %B %d, %Y")
    greeting = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 17 else "Good evening"

    if format == "html":
        return _build_html(date_str, greeting, weather_json, news_json, calendar_json)
    else:
        return _build_text(date_str, greeting, weather_json, news_json, calendar_json)


def _build_text(date_str, greeting, weather_json, news_json, calendar_json):
    lines = [f"=== Daily Briefing — {date_str} ===", f"{greeting}!", ""]

    if weather_json:
        try:
            w = json.loads(weather_json)
            lines += [
                "WEATHER",
                f"  {w.get('city', '')}, {w.get('country', '')}",
                f"  {w.get('temperature_c', '?')}°C — {w.get('description', '').title()}",
                f"  Feels like {w.get('feels_like_c', '?')}°C | Humidity {w.get('humidity_percent', '?')}% | Wind {w.get('wind_kmh', '?')} km/h",
                "",
            ]
        except Exception:
            pass

    if calendar_json:
        try:
            cal = json.loads(calendar_json)
            events = cal.get("events", [])
            lines.append("TODAY'S SCHEDULE")
            if events:
                for e in events:
                    loc = f" @ {e['location']}" if e.get("location") else ""
                    lines.append(f"  {e['time']}  {e['title']}{loc}")
            else:
                lines.append("  No events today.")
            lines.append("")
        except Exception:
            pass

    if news_json:
        try:
            n = json.loads(news_json)
            articles = n.get("articles", [])
            lines.append(f"TOP HEADLINES ({n.get('topics', 'General').title()})")
            for i, a in enumerate(articles, 1):
                lines.append(f"  {i}. {a['title']}")
                if a.get("description"):
                    lines.append(f"     {a['description'][:100]}...")
            lines.append("")
        except Exception:
            pass

    lines.append("— Sent by your Personal AI Daily Assistant")
    return "\n".join(lines)


def _build_html(date_str, greeting, weather_json, news_json, calendar_json):
    weather_section = ""
    if weather_json:
        try:
            w = json.loads(weather_json)
            icon_url = f"https://openweathermap.org/img/wn/{w.get('icon', '01d')}@2x.png"
            weather_section = f"""
<tr><td style="padding:24px 32px 0;">
  <h2 style="margin:0 0 12px;font-size:11px;font-weight:700;color:#999;letter-spacing:1.5px;text-transform:uppercase;">Today's Weather</h2>
  <table style="background:#f0f4ff;border-radius:10px;width:100%;" cellpadding="0" cellspacing="0"><tr>
    <td style="padding:16px 20px;vertical-align:middle;">
      <img src="{icon_url}" width="56" height="56" style="display:block;float:left;margin-right:12px;">
      <p style="margin:0;font-size:32px;font-weight:700;color:#111;">{w.get('temperature_c','?')}°C</p>
      <p style="margin:4px 0 0;color:#555;font-size:13px;text-transform:capitalize;">{w.get('description','')} · {w.get('city','')}</p>
      <p style="margin:4px 0 0;color:#888;font-size:12px;">Feels {w.get('feels_like_c','?')}°C · {w.get('humidity_percent','?')}% humidity · {w.get('wind_kmh','?')} km/h wind</p>
    </td>
  </tr></table>
</td></tr>"""
        except Exception:
            pass

    calendar_section = ""
    if calendar_json:
        try:
            cal = json.loads(calendar_json)
            events = cal.get("events", [])
            rows = ""
            if events:
                for e in events:
                    loc = f"<br><span style='color:#999;font-size:12px;'>📍 {e['location']}</span>" if e.get("location") else ""
                    rows += f"""<tr><td style="padding:10px 0;border-bottom:1px solid #f0f0f0;">
                      <span style="font-size:12px;color:#6366f1;font-weight:700;background:#eef2ff;padding:2px 8px;border-radius:4px;white-space:nowrap;margin-right:12px;">{e['time']}</span>
                      <span style="font-size:14px;font-weight:600;color:#111;">{e['title']}</span>{loc}
                    </td></tr>"""
            else:
                rows = '<tr><td style="padding:10px 0;color:#bbb;font-style:italic;">No events today</td></tr>'
            calendar_section = f"""
<tr><td style="padding:20px 32px 0;">
  <h2 style="margin:0 0 10px;font-size:11px;font-weight:700;color:#999;letter-spacing:1.5px;text-transform:uppercase;">Today's Schedule</h2>
  <table width="100%" cellpadding="0" cellspacing="0">{rows}</table>
</td></tr>"""
        except Exception:
            pass

    news_section = ""
    if news_json:
        try:
            n = json.loads(news_json)
            articles = n.get("articles", [])
            rows = ""
            for a in articles:
                rows += f"""<tr><td style="padding:14px 0;border-bottom:1px solid #f0f0f0;">
                  <a href="{a['url']}" style="font-size:14px;font-weight:700;color:#111;text-decoration:none;display:block;margin-bottom:4px;">{a['title']}</a>
                  <span style="font-size:12px;color:#999;">{a['source']} · {a['published']}</span>
                </td></tr>"""
            news_section = f"""
<tr><td style="padding:20px 32px 0;">
  <h2 style="margin:0 0 10px;font-size:11px;font-weight:700;color:#999;letter-spacing:1.5px;text-transform:uppercase;">Top Headlines</h2>
  <table width="100%" cellpadding="0" cellspacing="0">{rows}</table>
</td></tr>"""
        except Exception:
            pass

    return f"""<!DOCTYPE html><html><body style="margin:0;padding:0;background:#f5f5f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f5f5f5;padding:24px 0;">
<tr><td align="center"><table width="580" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:14px;overflow:hidden;box-shadow:0 4px 20px rgba(0,0,0,0.08);">
  <tr><td style="background:linear-gradient(135deg,#1a1a2e,#0f3460);padding:28px 32px;text-align:center;">
    <p style="margin:0 0 6px;color:rgba(255,255,255,0.55);font-size:12px;letter-spacing:2px;text-transform:uppercase;">{date_str}</p>
    <h1 style="margin:0;color:#fff;font-size:26px;font-weight:700;">☀️ Daily Briefing</h1>
    <p style="margin:8px 0 0;color:rgba(255,255,255,0.7);font-size:14px;">{greeting}!</p>
  </td></tr>
  {weather_section}
  {calendar_section}
  {news_section}
  <tr><td style="padding:24px 32px;text-align:center;border-top:1px solid #f0f0f0;">
    <p style="margin:0;color:#ccc;font-size:11px;">Personal AI Daily Assistant · MCP Architecture</p>
  </td></tr>
</table></td></tr></table></body></html>"""


if __name__ == "__main__":
    mcp.run()
