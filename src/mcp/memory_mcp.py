"""
Memory MCP Server (Mongo-backed)
"""
from typing import Dict, Any, Optional, List

from mcp.server.fastmcp import FastMCP

from src.memory_manager_mongo import MongoMemoryManager

mcp = FastMCP("Memory", json_response=True)


@mcp.tool()
def memory_summary(user_id: str) -> Dict[str, Any]:
    memory = MongoMemoryManager(user_id)
    return {"summary": memory.summarize_memory()}


@mcp.tool()
def memory_add_context(user_id: str, context_type: str, data: Dict[str, Any]) -> Dict[str, Any]:
    memory = MongoMemoryManager(user_id)
    memory.add_context(context_type, data)
    return {"success": True}


@mcp.tool()
def memory_add_project(user_id: str, project_name: str, description: str) -> Dict[str, Any]:
    memory = MongoMemoryManager(user_id)
    memory.add_project(project_name, description)
    return {"success": True}


@mcp.tool()
def memory_add_contact(user_id: str, email: str, name: str) -> Dict[str, Any]:
    memory = MongoMemoryManager(user_id)
    memory.add_frequent_contact(email, name)
    return {"success": True}


if __name__ == "__main__":
    mcp.run(transport="stdio")
