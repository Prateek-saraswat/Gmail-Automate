"""
Test Suite for AI Personal Assistant
"""
import pytest
import json
import sys
from pathlib import Path
from datetime import datetime, timedelta

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from memory_manager import MemoryManager
from tool_registry import tool_registry
from tools.calendar_tools import CalendarTools
from tools.email_tools import EmailTools
from tools.slack_tools import SlackTools
from tools.task_tools import TaskTools


class TestMemoryManager:
    """Test memory management functionality"""
    
    def test_memory_creation(self, tmp_path):
        """Test creating new memory"""
        memory_file = tmp_path / "test_memory.json"
        memory = MemoryManager(str(memory_file))
        
        assert memory.memory["user_profile"]["name"] == "User"
        assert len(memory.memory["context_history"]) == 0
    
    def test_add_context(self, tmp_path):
        """Test adding context to memory"""
        memory_file = tmp_path / "test_memory.json"
        memory = MemoryManager(str(memory_file))
        
        memory.add_context("test", {"key": "value"})
        
        assert len(memory.memory["context_history"]) == 1
        assert memory.memory["context_history"][0]["type"] == "test"
    
    def test_frequent_contacts(self, tmp_path):
        """Test tracking frequent contacts"""
        memory_file = tmp_path / "test_memory.json"
        memory = MemoryManager(str(memory_file))
        
        memory.add_frequent_contact("test@example.com", "Test User")
        
        contacts = memory.get_frequent_contacts()
        assert len(contacts) == 1
        assert contacts[0]["email"] == "test@example.com"
    
    def test_projects(self, tmp_path):
        """Test project tracking"""
        memory_file = tmp_path / "test_memory.json"
        memory = MemoryManager(str(memory_file))
        
        memory.add_project("Test Project", "A test project")
        
        projects = memory.get_active_projects()
        assert len(projects) == 1
        assert projects[0]["name"] == "Test Project"


class TestCalendarTools:
    """Test calendar functionality"""
    
    def test_schedule_meeting(self, tmp_path):
        """Test scheduling a meeting"""
        calendar_file = tmp_path / "calendar.json"
        calendar = CalendarTools(str(calendar_file))
        
        start_time = (datetime.now() + timedelta(days=1)).isoformat()
        result = calendar.schedule_meeting(
            title="Test Meeting",
            attendees=["test@example.com"],
            start_time=start_time,
            duration_minutes=60
        )
        
        assert result["success"] is True
        assert "Test Meeting" in result["message"]
    
    def test_get_events(self, tmp_path):
        """Test retrieving events"""
        calendar_file = tmp_path / "calendar.json"
        calendar = CalendarTools(str(calendar_file))
        
        # Schedule a meeting
        start_time = (datetime.now() + timedelta(days=1)).isoformat()
        calendar.schedule_meeting(
            title="Test Meeting",
            attendees=["test@example.com"],
            start_time=start_time
        )
        
        # Get events
        events = calendar.get_events()
        assert len(events) == 1
        assert events[0]["title"] == "Test Meeting"
    
    def test_find_free_slots(self, tmp_path):
        """Test finding free time slots"""
        calendar_file = tmp_path / "calendar.json"
        calendar = CalendarTools(str(calendar_file))
        
        tomorrow = (datetime.now() + timedelta(days=1)).date().isoformat()
        slots = calendar.find_free_slots(tomorrow)
        
        assert len(slots) > 0


class TestEmailTools:
    """Test email functionality"""
    
    def test_draft_email(self, tmp_path):
        """Test drafting an email"""
        email_file = tmp_path / "email.json"
        email = EmailTools(str(email_file))
        
        result = email.draft_email(
            to=["test@example.com"],
            subject="Test Email",
            body="This is a test."
        )
        
        assert result["success"] is True
        assert result["email"]["status"] == "draft"
    
    def test_search_emails(self, tmp_path):
        """Test searching emails"""
        email_file = tmp_path / "email.json"
        email = EmailTools(str(email_file))
        
        # Create test emails
        email.draft_email(
            to=["test@example.com"],
            subject="Test Email",
            body="This is about testing."
        )
        
        # Search
        results = email.search_emails(query="testing")
        assert len(results) == 1


class TestSlackTools:
    """Test Slack functionality"""
    
    def test_send_message(self, tmp_path):
        """Test sending a Slack message"""
        slack_file = tmp_path / "slack.json"
        slack = SlackTools(str(slack_file))
        
        result = slack.send_message(
            channel="#general",
            text="Test message"
        )
        
        assert result["success"] is True
    
    def test_get_channels(self, tmp_path):
        """Test getting channel list"""
        slack_file = tmp_path / "slack.json"
        slack = SlackTools(str(slack_file))
        
        channels = slack.get_channels()
        assert len(channels) >= 3  # Default channels


class TestTaskTools:
    """Test task management functionality"""
    
    def test_create_task(self, tmp_path):
        """Test creating a task"""
        task_file = tmp_path / "tasks.json"
        tasks = TaskTools(str(task_file))
        
        result = tasks.create_task(
            title="Test Task",
            description="A test task",
            priority="high"
        )
        
        assert result["success"] is True
        assert result["task"]["priority"] == "high"
    
    def test_get_tasks(self, tmp_path):
        """Test retrieving tasks"""
        task_file = tmp_path / "tasks.json"
        tasks = TaskTools(str(task_file))
        
        # Create test tasks
        tasks.create_task(title="Task 1", priority="high")
        tasks.create_task(title="Task 2", priority="low")
        
        # Get high priority tasks
        high_priority = tasks.get_tasks(priority="high")
        assert len(high_priority) == 1
    
    def test_complete_task(self, tmp_path):
        """Test completing a task"""
        task_file = tmp_path / "tasks.json"
        tasks = TaskTools(str(task_file))
        
        # Create and complete a task
        result = tasks.create_task(title="Test Task")
        task_id = result["task"]["id"]
        
        complete_result = tasks.complete_task(task_id)
        assert complete_result["success"] is True


class TestToolRegistry:
    """Test tool registry functionality"""
    
    def test_register_tool(self):
        """Test registering a tool"""
        registry = tool_registry
        
        def dummy_tool(arg1: str):
            return f"Result: {arg1}"
        
        registry.register_tool(
            name="dummy_tool",
            func=dummy_tool,
            description="A dummy tool",
            parameters={"type": "object", "properties": {"arg1": {"type": "string"}}},
            category="test"
        )
        
        assert "dummy_tool" in registry.list_tools()
    
    def test_call_tool(self):
        """Test calling a registered tool"""
        registry = tool_registry
        
        def dummy_tool(arg1: str):
            return f"Result: {arg1}"
        
        registry.register_tool(
            name="dummy_tool_2",
            func=dummy_tool,
            description="A dummy tool",
            parameters={"type": "object", "properties": {"arg1": {"type": "string"}}},
            category="test"
        )
        
        result = registry.call_tool("dummy_tool_2", arg1="test")
        assert result == "Result: test"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
