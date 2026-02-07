"""
Task Tools - Task management functionality
"""
import json
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path


class TaskTools:
    """Tools for task management"""
    
    def __init__(self, data_path: str = "data/tasks_data.json"):
        self.data_path = Path(data_path)
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        self.tasks = self._load_tasks()
    
    def _load_tasks(self) -> List[Dict[str, Any]]:
        """Load tasks from storage"""
        if self.data_path.exists():
            with open(self.data_path, 'r') as f:
                return json.load(f)
        return []
    
    def _save_tasks(self):
        """Save tasks to storage"""
        with open(self.data_path, 'w') as f:
            json.dump(self.tasks, f, indent=2)
    
    def create_task(
        self,
        title: str,
        description: str = "",
        priority: str = "medium",
        due_date: Optional[str] = None,
        project: Optional[str] = None,
        tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create a new task"""
        task = {
            "id": f"task_{len(self.tasks) + 1}",
            "title": title,
            "description": description,
            "priority": priority,
            "status": "todo",
            "due_date": due_date,
            "project": project,
            "tags": tags or [],
            "created_at": datetime.now().isoformat(),
            "updated_at": datetime.now().isoformat(),
            "completed_at": None
        }
        
        self.tasks.append(task)
        self._save_tasks()
        
        return {
            "success": True,
            "task": task,
            "message": f"Task created: '{title}'"
        }
    
    def update_task(self, task_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing task"""
        for task in self.tasks:
            if task["id"] == task_id:
                task.update(updates)
                task["updated_at"] = datetime.now().isoformat()
                
                # Update completed_at if status changed to done
                if updates.get("status") == "done" and not task.get("completed_at"):
                    task["completed_at"] = datetime.now().isoformat()
                
                self._save_tasks()
                
                return {
                    "success": True,
                    "task": task,
                    "message": f"Task '{task['title']}' updated"
                }
        
        return {
            "success": False,
            "message": f"Task with ID '{task_id}' not found"
        }
    
    def delete_task(self, task_id: str) -> Dict[str, Any]:
        """Delete a task"""
        for i, task in enumerate(self.tasks):
            if task["id"] == task_id:
                deleted_task = self.tasks.pop(i)
                self._save_tasks()
                return {
                    "success": True,
                    "message": f"Task '{deleted_task['title']}' deleted"
                }
        
        return {
            "success": False,
            "message": f"Task with ID '{task_id}' not found"
        }
    
    def get_tasks(
        self,
        status: Optional[str] = None,
        priority: Optional[str] = None,
        project: Optional[str] = None,
        tag: Optional[str] = None,
        overdue: bool = False
    ) -> List[Dict[str, Any]]:
        """Get tasks with optional filters"""
        filtered_tasks = self.tasks
        
        if status:
            filtered_tasks = [t for t in filtered_tasks if t["status"] == status]
        
        if priority:
            filtered_tasks = [t for t in filtered_tasks if t["priority"] == priority]
        
        if project:
            filtered_tasks = [t for t in filtered_tasks if t["project"] == project]
        
        if tag:
            filtered_tasks = [t for t in filtered_tasks if tag in t["tags"]]
        
        if overdue:
            now = datetime.now()
            filtered_tasks = [
                t for t in filtered_tasks
                if t["due_date"] and datetime.fromisoformat(t["due_date"]) < now
                and t["status"] != "done"
            ]
        
        # Sort by priority and due date
        priority_order = {"high": 0, "medium": 1, "low": 2}
        filtered_tasks.sort(
            key=lambda x: (
                priority_order.get(x["priority"], 3),
                x["due_date"] or "9999-12-31"
            )
        )
        
        return filtered_tasks
    
    def get_task(self, task_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific task by ID"""
        for task in self.tasks:
            if task["id"] == task_id:
                return task
        return None
    
    def complete_task(self, task_id: str) -> Dict[str, Any]:
        """Mark a task as complete"""
        return self.update_task(task_id, {
            "status": "done",
            "completed_at": datetime.now().isoformat()
        })
    
    def get_task_summary(self) -> Dict[str, Any]:
        """Get summary of all tasks"""
        total = len(self.tasks)
        by_status = {}
        by_priority = {}
        overdue = 0
        
        now = datetime.now()
        
        for task in self.tasks:
            # Count by status
            status = task["status"]
            by_status[status] = by_status.get(status, 0) + 1
            
            # Count by priority
            priority = task["priority"]
            by_priority[priority] = by_priority.get(priority, 0) + 1
            
            # Count overdue
            if (task["due_date"] and 
                datetime.fromisoformat(task["due_date"]) < now and
                task["status"] != "done"):
                overdue += 1
        
        return {
            "total_tasks": total,
            "by_status": by_status,
            "by_priority": by_priority,
            "overdue": overdue
        }
    
    def search_tasks(self, query: str) -> List[Dict[str, Any]]:
        """Search tasks by title or description"""
        query_lower = query.lower()
        results = [
            t for t in self.tasks
            if query_lower in t["title"].lower() or query_lower in t["description"].lower()
        ]
        return results
    
    def get_upcoming_tasks(self, days: int = 7) -> List[Dict[str, Any]]:
        """Get tasks due in the next N days"""
        from datetime import timedelta
        
        now = datetime.now()
        end_date = now + timedelta(days=days)
        
        upcoming = [
            t for t in self.tasks
            if t["due_date"] and now <= datetime.fromisoformat(t["due_date"]) <= end_date
            and t["status"] != "done"
        ]
        
        upcoming.sort(key=lambda x: x["due_date"])
        return upcoming


def register_task_tools(registry):
    """Register all task tools with the registry"""
    tasks = TaskTools()
    
    registry.register_tool(
        name="create_task",
        func=tasks.create_task,
        description="Create a new task",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "Task title"},
                "description": {"type": "string", "description": "Task description"},
                "priority": {"type": "string", "enum": ["low", "medium", "high"], "description": "Task priority"},
                "due_date": {"type": "string", "description": "Due date in ISO format"},
                "project": {"type": "string", "description": "Project name"},
                "tags": {"type": "array", "items": {"type": "string"}, "description": "Task tags"}
            },
            "required": ["title"]
        }
    )
    
    registry.register_tool(
        name="update_task",
        func=tasks.update_task,
        description="Update an existing task",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "Task ID"},
                "updates": {"type": "object", "description": "Fields to update"}
            },
            "required": ["task_id", "updates"]
        }
    )
    
    registry.register_tool(
        name="delete_task",
        func=tasks.delete_task,
        description="Delete a task",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "Task ID to delete"}
            },
            "required": ["task_id"]
        }
    )
    
    registry.register_tool(
        name="get_tasks",
        func=tasks.get_tasks,
        description="Get tasks with optional filters",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "status": {"type": "string", "description": "Filter by status"},
                "priority": {"type": "string", "description": "Filter by priority"},
                "project": {"type": "string", "description": "Filter by project"},
                "tag": {"type": "string", "description": "Filter by tag"},
                "overdue": {"type": "boolean", "description": "Show only overdue tasks"}
            }
        }
    )
    
    registry.register_tool(
        name="get_task",
        func=tasks.get_task,
        description="Get a specific task by ID",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "Task ID"}
            },
            "required": ["task_id"]
        }
    )
    
    registry.register_tool(
        name="complete_task",
        func=tasks.complete_task,
        description="Mark a task as complete",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "task_id": {"type": "string", "description": "Task ID to complete"}
            },
            "required": ["task_id"]
        }
    )
    
    registry.register_tool(
        name="get_task_summary",
        func=tasks.get_task_summary,
        description="Get summary of all tasks",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False
        }
    )
    
    registry.register_tool(
        name="search_tasks",
        func=tasks.search_tasks,
        description="Search tasks by title or description",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"}
            },
            "required": ["query"]
        }
    )
    
    registry.register_tool(
        name="get_upcoming_tasks",
        func=tasks.get_upcoming_tasks,
        description="Get tasks due in the next N days",
        category="tasks",
        parameters={
            "type": "object",
            "properties": {
                "days": {"type": "integer", "description": "Number of days to look ahead"}
            }
        }
    )
