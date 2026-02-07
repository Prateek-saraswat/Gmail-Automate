"""
Tool Registry - Central registry for all available tools
"""
from typing import Dict, List, Callable, Any
import inspect


class ToolRegistry:
    """Registry for managing and calling tools"""
    
    def __init__(self):
        self.tools: Dict[str, Dict[str, Any]] = {}
        
    def register_tool(
        self,
        name: str,
        func: Callable,
        description: str,
        parameters: Dict[str, Any],
        category: str = "general"
    ):
        """Register a new tool"""
        self.tools[name] = {
            "function": func,
            "description": description,
            "parameters": parameters,
            "category": category
        }
    
    def get_tool(self, name: str) -> Dict[str, Any]:
        """Get tool by name"""
        return self.tools.get(name)
    
    def call_tool(self, name: str, **kwargs) -> Any:
        """Execute a tool with given parameters"""
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found")
        
        return tool["function"](**kwargs)
    
    def list_tools(self, category: str = None) -> List[str]:
        """List all available tools, optionally filtered by category"""
        if category:
            return [
                name for name, tool in self.tools.items()
                if tool["category"] == category
            ]
        return list(self.tools.keys())
    
    def get_tools_schema(self) -> List[Dict[str, Any]]:
        """Get OpenAPI-style schema for all tools"""
        schema = []
        for name, tool in self.tools.items():
            schema.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool["description"],
                    "parameters": tool["parameters"]
                }
            })
        return schema
    
    def get_tool_descriptions(self) -> str:
        """Get human-readable descriptions of all tools"""
        descriptions = []
        categories = {}
        
        # Group by category
        for name, tool in self.tools.items():
            cat = tool["category"]
            if cat not in categories:
                categories[cat] = []
            categories[cat].append(f"  - {name}: {tool['description']}")
        
        # Format output
        for category, tools in sorted(categories.items()):
            descriptions.append(f"\n{category.upper()}:")
            descriptions.extend(sorted(tools))
        
        return "\n".join(descriptions)


# Global registry instance
tool_registry = ToolRegistry()
