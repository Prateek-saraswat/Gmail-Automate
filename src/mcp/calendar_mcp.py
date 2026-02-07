"""
Calendar MCP Server
"""
from typing import List, Dict, Any, Optional

from mcp.server.fastmcp import FastMCP

from ..tools.calendar_tools import CalendarTools

mcp = FastMCP("Calendar", json_response=True)
calendar = CalendarTools()


@mcp.tool()
def schedule_meeting(
    title: str,
    attendees: List[str],
    start_time: str,
    duration_minutes: int = 60,
    description: str = "",
    location: str = "",
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    return calendar.schedule_meeting(
        title=title,
        attendees=attendees,
        start_time=start_time,
        duration_minutes=duration_minutes,
        description=description,
        location=location
    )


@mcp.tool()
def get_events(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    attendee: Optional[str] = None,
    user_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    return calendar.get_events(
        start_date=start_date,
        end_date=end_date,
        attendee=attendee
    )


@mcp.tool()
def update_event(event_id: str = "", updates: Dict[str, Any] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
    updates = updates or {}
    return calendar.update_event(event_id=event_id, updates=updates)


@mcp.tool()
def cancel_event(event_id: str = "", user_id: Optional[str] = None) -> Dict[str, Any]:
    return calendar.cancel_event(event_id=event_id)


@mcp.tool()
def find_free_slots(
    date: str,
    duration_minutes: int = 60,
    working_hours: List[int] = None,
    user_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    hours = tuple(working_hours) if working_hours else (9, 17)
    return calendar.find_free_slots(
        date=date,
        duration_minutes=duration_minutes,
        working_hours=hours
    )


@mcp.tool()
def get_upcoming_events(days: int = 7, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    return calendar.get_upcoming_events(days=days)


if __name__ == "__main__":
    mcp.run(transport="stdio")
