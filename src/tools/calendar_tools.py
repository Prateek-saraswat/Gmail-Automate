"""
Calendar Tools - Calendar management functionality
"""
import json
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from pathlib import Path

from dateutil import parser as dt_parser
from dateutil import tz
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .google_auth import get_google_credentials


class CalendarTools:
    """Tools for calendar management"""
    
    def __init__(self, data_path: str = "data/calendar_data.json"):
        self.use_mock = os.getenv("USE_MOCK_DATA", "true").lower() == "true"
        self.data_path = Path(data_path)
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        self.events = []
        self.service = None
        self.calendar_id = os.getenv("GOOGLE_CALENDAR_ID", "primary")
        self.timezone = os.getenv("TIMEZONE", "America/New_York")

        if self.use_mock:
            self.events = self._load_events()
        else:
            self.service = self._init_calendar_service()

    def _init_calendar_service(self):
        credentials_path = os.getenv("GOOGLE_CALENDAR_CREDENTIALS_PATH")
        if not credentials_path:
            raise ValueError("GOOGLE_CALENDAR_CREDENTIALS_PATH not set in environment variables")

        token_path = os.getenv("GOOGLE_CALENDAR_TOKEN_PATH") or os.getenv("GOOGLE_TOKEN_PATH", "data/calendar_token.json")
        scopes = ["https://www.googleapis.com/auth/calendar"]
        creds = get_google_credentials(credentials_path, token_path, scopes)
        return build("calendar", "v3", credentials=creds)

    def _ensure_tz(self, dt: datetime) -> datetime:
        if dt.tzinfo is None:
            return dt.replace(tzinfo=tz.gettz(self.timezone))
        return dt
    
    def _load_events(self) -> List[Dict[str, Any]]:
        """Load events from storage"""
        if self.data_path.exists():
            with open(self.data_path, 'r') as f:
                return json.load(f)
        return []
    
    def _save_events(self):
        """Save events to storage"""
        with open(self.data_path, 'w') as f:
            json.dump(self.events, f, indent=2)
    
    def schedule_meeting(
        self,
        title: str,
        attendees: List[str],
        start_time: str,
        duration_minutes: int = 60,
        description: str = "",
        location: str = ""
    ) -> Dict[str, Any]:
        """Schedule a new meeting"""
        if not self.use_mock:
            start_dt = self._ensure_tz(dt_parser.isoparse(start_time))
            end_dt = start_dt + timedelta(minutes=duration_minutes)

            event_body = {
                "summary": title,
                "description": description,
                "location": location,
                "start": {"dateTime": start_dt.isoformat(), "timeZone": self.timezone},
                "end": {"dateTime": end_dt.isoformat(), "timeZone": self.timezone},
                "attendees": [{"email": a} for a in attendees]
            }

            event = self.service.events().insert(
                calendarId=self.calendar_id,
                body=event_body
            ).execute()

            return {
                "success": True,
                "event": event,
                "message": f"Meeting '{title}' scheduled for {start_dt.strftime('%B %d, %Y at %I:%M %p')}"
            }

        start_dt = datetime.fromisoformat(start_time)
        end_dt = start_dt + timedelta(minutes=duration_minutes)
        
        event = {
            "id": f"event_{len(self.events) + 1}",
            "title": title,
            "attendees": attendees,
            "start_time": start_dt.isoformat(),
            "end_time": end_dt.isoformat(),
            "duration_minutes": duration_minutes,
            "description": description,
            "location": location,
            "status": "scheduled",
            "created_at": datetime.now().isoformat()
        }
        
        self.events.append(event)
        self._save_events()
        
        return {
            "success": True,
            "event": event,
            "message": f"Meeting '{title}' scheduled for {start_dt.strftime('%B %d, %Y at %I:%M %p')}"
        }
    
    def get_events(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        attendee: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get events with optional filters"""
        if not self.use_mock:
            params: Dict[str, Any] = {
                "calendarId": self.calendar_id,
                "singleEvents": True,
                "orderBy": "startTime",
                "maxResults": 50
            }
            if start_date:
                start_dt = self._ensure_tz(dt_parser.isoparse(start_date))
                params["timeMin"] = start_dt.isoformat()
            if end_date:
                end_dt = self._ensure_tz(dt_parser.isoparse(end_date))
                params["timeMax"] = end_dt.isoformat()

            response = self.service.events().list(**params).execute()
            events = response.get("items", [])
            if attendee:
                events = [
                    e for e in events
                    if any(a.get("email") == attendee for a in e.get("attendees", []))
                ]
            return events

        filtered_events = self.events
        
        if start_date:
            start_dt = datetime.fromisoformat(start_date)
            filtered_events = [
                e for e in filtered_events
                if datetime.fromisoformat(e["start_time"]) >= start_dt
            ]
        
        if end_date:
            end_dt = datetime.fromisoformat(end_date)
            filtered_events = [
                e for e in filtered_events
                if datetime.fromisoformat(e["start_time"]) <= end_dt
            ]
        
        if attendee:
            filtered_events = [
                e for e in filtered_events
                if attendee in e["attendees"]
            ]
        
        # Sort by start time
        filtered_events.sort(key=lambda x: x["start_time"])
        
        return filtered_events
    
    def update_event(self, event_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing event"""
        if not self.use_mock:
            try:
                event = self.service.events().patch(
                    calendarId=self.calendar_id,
                    eventId=event_id,
                    body=updates
                ).execute()
                return {
                    "success": True,
                    "event": event,
                    "message": f"Event '{event.get('summary', event_id)}' updated successfully"
                }
            except HttpError as e:
                return {"success": False, "message": f"Update failed: {e}"}

        for event in self.events:
            if event["id"] == event_id:
                event.update(updates)
                self._save_events()
                return {
                    "success": True,
                    "event": event,
                    "message": f"Event '{event['title']}' updated successfully"
                }
        
        return {
            "success": False,
            "message": f"Event with ID '{event_id}' not found"
        }
    
    def cancel_event(self, event_id: str) -> Dict[str, Any]:
        """Cancel an event"""
        if not self.use_mock:
            try:
                event = self.service.events().patch(
                    calendarId=self.calendar_id,
                    eventId=event_id,
                    body={"status": "cancelled"}
                ).execute()
                return {
                    "success": True,
                    "message": f"Event '{event.get('summary', event_id)}' cancelled"
                }
            except HttpError as e:
                return {"success": False, "message": f"Cancel failed: {e}"}

        for event in self.events:
            if event["id"] == event_id:
                event["status"] = "cancelled"
                self._save_events()
                return {
                    "success": True,
                    "message": f"Event '{event['title']}' cancelled"
                }
        
        return {
            "success": False,
            "message": f"Event with ID '{event_id}' not found"
        }
    
    def find_free_slots(
        self,
        date: str,
        duration_minutes: int = 60,
        working_hours: tuple = (9, 17)
    ) -> List[Dict[str, str]]:
        """Find available time slots on a given date"""
        if not self.use_mock:
            target_date = dt_parser.isoparse(date).date()
            start_dt = datetime.combine(target_date, datetime.min.time()).replace(
                hour=working_hours[0], tzinfo=tz.gettz(self.timezone)
            )
            end_dt = datetime.combine(target_date, datetime.min.time()).replace(
                hour=working_hours[1], tzinfo=tz.gettz(self.timezone)
            )

            body = {
                "timeMin": start_dt.isoformat(),
                "timeMax": end_dt.isoformat(),
                "items": [{"id": self.calendar_id}]
            }
            fb = self.service.freebusy().query(body=body).execute()
            busy = fb.get("calendars", {}).get(self.calendar_id, {}).get("busy", [])
            busy_periods = [
                (dt_parser.isoparse(b["start"]), dt_parser.isoparse(b["end"]))
                for b in busy
            ]
            busy_periods.sort(key=lambda x: x[0])

            free_slots = []
            current_time = start_dt
            for b_start, b_end in busy_periods:
                if (b_start - current_time).total_seconds() / 60 >= duration_minutes:
                    free_slots.append({
                        "start": current_time.isoformat(),
                        "end": b_start.isoformat(),
                        "duration_minutes": int((b_start - current_time).total_seconds() / 60)
                    })
                current_time = max(current_time, b_end)

            if (end_dt - current_time).total_seconds() / 60 >= duration_minutes:
                free_slots.append({
                    "start": current_time.isoformat(),
                    "end": end_dt.isoformat(),
                    "duration_minutes": int((end_dt - current_time).total_seconds() / 60)
                })

            return free_slots

        target_date = datetime.fromisoformat(date).date()
        
        # Get all events on that day
        day_events = [
            e for e in self.events
            if datetime.fromisoformat(e["start_time"]).date() == target_date
            and e["status"] == "scheduled"
        ]
        
        # Sort by start time
        day_events.sort(key=lambda x: x["start_time"])
        
        # Find gaps
        free_slots = []
        current_time = datetime.combine(target_date, datetime.min.time()).replace(hour=working_hours[0])
        end_of_day = datetime.combine(target_date, datetime.min.time()).replace(hour=working_hours[1])
        
        for event in day_events:
            event_start = datetime.fromisoformat(event["start_time"])
            event_end = datetime.fromisoformat(event["end_time"])
            
            # Check if there's a gap before this event
            if (event_start - current_time).total_seconds() / 60 >= duration_minutes:
                free_slots.append({
                    "start": current_time.isoformat(),
                    "end": event_start.isoformat(),
                    "duration_minutes": int((event_start - current_time).total_seconds() / 60)
                })
            
            current_time = max(current_time, event_end)
        
        # Check for slot after last event
        if (end_of_day - current_time).total_seconds() / 60 >= duration_minutes:
            free_slots.append({
                "start": current_time.isoformat(),
                "end": end_of_day.isoformat(),
                "duration_minutes": int((end_of_day - current_time).total_seconds() / 60)
            })
        
        return free_slots
    
    def get_upcoming_events(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get upcoming events for the next N days"""
        if not self.use_mock:
            now = datetime.now(tz=tz.gettz(self.timezone))
            end_date = now + timedelta(days=days)
            response = self.service.events().list(
                calendarId=self.calendar_id,
                timeMin=now.isoformat(),
                timeMax=end_date.isoformat(),
                singleEvents=True,
                orderBy="startTime"
            ).execute()
            return response.get("items", [])

        now = datetime.now()
        end_date = now + timedelta(days=days)
        
        upcoming = [
            e for e in self.events
            if now <= datetime.fromisoformat(e["start_time"]) <= end_date
            and e["status"] == "scheduled"
        ]
        
        upcoming.sort(key=lambda x: x["start_time"])
        return upcoming


def register_calendar_tools(registry):
    """Register all calendar tools with the registry"""
    calendar = CalendarTools()
    
    registry.register_tool(
        name="schedule_meeting",
        func=calendar.schedule_meeting,
        description="Schedule a new meeting with attendees",
        category="calendar",
        parameters={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Meeting title"},
                "attendees": {"type": "array", "items": {"type": "string"}, "description": "List of attendee emails"},
                "start_time": {"type": "string", "description": "Start time in ISO format"},
                "duration_minutes": {"type": "integer", "description": "Meeting duration in minutes"},
                "description": {"type": "string", "description": "Meeting description"},
                "location": {"type": "string", "description": "Meeting location"}
            },
            "required": ["title", "attendees", "start_time"]
        }
    )
    
    registry.register_tool(
        name="get_events",
        func=calendar.get_events,
        description="Get calendar events with optional filters",
        category="calendar",
        parameters={
            "type": "object",
            "properties": {
                "start_date": {"type": "string", "description": "Filter events after this date (ISO format)"},
                "end_date": {"type": "string", "description": "Filter events before this date (ISO format)"},
                "attendee": {"type": "string", "description": "Filter events by attendee email"}
            }
        }
    )
    
    registry.register_tool(
        name="update_event",
        func=calendar.update_event,
        description="Update an existing calendar event",
        category="calendar",
        parameters={
            "type": "object",
            "properties": {
                "event_id": {"type": "string", "description": "Event ID"},
                "updates": {"type": "object", "description": "Fields to update"}
            },
            "required": ["event_id", "updates"]
        }
    )
    
    registry.register_tool(
        name="cancel_event",
        func=calendar.cancel_event,
        description="Cancel a calendar event",
        category="calendar",
        parameters={
            "type": "object",
            "properties": {
                "event_id": {"type": "string", "description": "Event ID to cancel"}
            },
            "required": ["event_id"]
        }
    )
    
    registry.register_tool(
        name="find_free_slots",
        func=calendar.find_free_slots,
        description="Find available time slots on a given date",
        category="calendar",
        parameters={
            "type": "object",
            "properties": {
                "date": {"type": "string", "description": "Date to check (ISO format)"},
                "duration_minutes": {"type": "integer", "description": "Required slot duration"},
                "working_hours": {"type": "array", "items": {"type": "integer"}, "description": "Working hours tuple"}
            },
            "required": ["date"]
        }
    )
    
    registry.register_tool(
        name="get_upcoming_events",
        func=calendar.get_upcoming_events,
        description="Get upcoming events for the next N days",
        category="calendar",
        parameters={
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "Number of days to look ahead"}
            }
        }
    )
