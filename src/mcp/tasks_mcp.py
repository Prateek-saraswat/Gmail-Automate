"""
Tasks MCP Server
"""
from typing import List, Dict, Any, Optional

from mcp.server.fastmcp import FastMCP

from ..tools.task_tools import TaskTools

mcp = FastMCP("Tasks", json_response=True)
tasks = TaskTools()


@mcp.tool()
def create_task(
    title: str,
    description: str = "",
    priority: str = "medium",
    due_date: Optional[str] = None,
    project: Optional[str] = None,
    tags: Optional[List[str]] = None,
    user_id: Optional[str] = None
) -> Dict[str, Any]:
    return tasks.create_task(
        title=title,
        description=description,
        priority=priority,
        due_date=due_date,
        project=project,
        tags=tags
    )


@mcp.tool()
def update_task(task_id: str = "", updates: Dict[str, Any] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
    updates = updates or {}
    return tasks.update_task(task_id=task_id, updates=updates)


@mcp.tool()
def delete_task(task_id: str = "", user_id: Optional[str] = None) -> Dict[str, Any]:
    return tasks.delete_task(task_id=task_id)


@mcp.tool()
def get_tasks(
    status: Optional[str] = None,
    priority: Optional[str] = None,
    project: Optional[str] = None,
    tag: Optional[str] = None,
    overdue: bool = False,
    user_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    return tasks.get_tasks(status=status, priority=priority, project=project, tag=tag, overdue=overdue)


@mcp.tool()
def get_task(task_id: str = "", user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    return tasks.get_task(task_id=task_id)


@mcp.tool()
def complete_task(task_id: str = "", user_id: Optional[str] = None) -> Dict[str, Any]:
    return tasks.complete_task(task_id=task_id)


@mcp.tool()
def get_task_summary(user_id: Optional[str] = None) -> Dict[str, Any]:
    return tasks.get_task_summary()


@mcp.tool()
def search_tasks(query: str = "", user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    return tasks.search_tasks(query=query)


@mcp.tool()
def get_upcoming_tasks(days: int = 7, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    return tasks.get_upcoming_tasks(days=days)


if __name__ == "__main__":
    mcp.run(transport="stdio")
