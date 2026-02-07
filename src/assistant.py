"""
AI Personal Assistant - Main orchestrator (OpenAI Version)
"""
import os
import json
import yaml
from typing import List, Dict, Any, Optional
from pathlib import Path
from openai import OpenAI
from dotenv import load_dotenv

from src.memory_manager import MemoryManager
from src.memory_manager_mongo import MongoMemoryManager
from src.tool_registry import tool_registry
from src.tools.calendar_tools import register_calendar_tools
from src.tools.email_tools import register_email_tools
from src.tools.slack_tools import register_slack_tools
from src.tools.task_tools import register_task_tools
from src.mcp_client import MCPClientManager


class AIPersonalAssistant:
    """Main AI Personal Assistant with Context (OpenAI Version)"""
    
    def __init__(
        self,
        config_path: str = "config/config.yaml",
        user_id: Optional[str] = None,
        memory_manager: Optional[Any] = None,
        user_profile: Optional[Dict[str, Any]] = None,
        mcp_manager: Optional[MCPClientManager] = None
    ):
        load_dotenv()
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = yaml.safe_load(f)
        
        # Initialize OpenAI client
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not found in environment variables")
        
        self.client = OpenAI(api_key=api_key)
        self.model = self.config["assistant"]["model"]
        self.max_tokens = self.config["assistant"]["max_tokens"]
        
        # Initialize memory
        if memory_manager:
            self.memory = memory_manager
        elif user_id:
            self.memory = MongoMemoryManager(user_id)
        else:
            memory_path = self.config["memory"]["storage_path"]
            self.memory = MemoryManager(memory_path)

        self.user_id = user_id
        self.user_profile = user_profile or {}
        
        # Register all tools
        self.mcp_manager: Optional[MCPClientManager] = mcp_manager
        self._register_tools()
        
        # Conversation history
        self.conversation_history = []
        
    def _register_tools(self):
        """Register all available tools"""
        use_mcp = os.getenv("USE_MCP", "false").lower() == "true"

        if use_mcp:
            if not self.mcp_manager:
                self.mcp_manager = MCPClientManager("config/mcp_config.json")
            self._register_mcp_tools()
            return

        if self.config["tools"]["calendar"]["enabled"]:
            register_calendar_tools(tool_registry)
        
        if self.config["tools"]["email"]["enabled"]:
            register_email_tools(tool_registry)
        
        if self.config["tools"]["slack"]["enabled"]:
            register_slack_tools(tool_registry)
        
        if self.config["tools"]["tasks"]["enabled"]:
            register_task_tools(tool_registry)

    def _register_mcp_tools(self):
        """Register tools exposed by MCP servers"""
        if not self.mcp_manager:
            return

        for tool in self.mcp_manager.list_tools():
            name = tool.name
            description = tool.description or "MCP tool"
            parameters = self.mcp_manager.get_tool_schema(name) or {"type": "object", "properties": {}}
            if "properties" not in parameters:
                parameters["properties"] = {}
            if "additionalProperties" not in parameters:
                parameters["additionalProperties"] = False

            def make_proxy(tool_name: str):
                def proxy(**kwargs):
                    return self.mcp_manager.call_tool(tool_name, kwargs)
                return proxy

            tool_registry.register_tool(
                name=name,
                func=make_proxy(name),
                description=description,
                parameters=parameters,
                category="mcp"
            )
    
    def _build_system_prompt(self) -> str:
        """Build system prompt with memory context"""
        user_name = self.user_profile.get("name") or self.config["preferences"]["user_name"]
        assistant_name = self.config["assistant"]["name"]
        
        # Get relevant memory context
        memory_summary = self.memory.summarize_memory()
        active_projects = self.memory.get_active_projects()
        frequent_contacts = self.memory.get_frequent_contacts(5)
        active_goals = self.memory.get_goals("active")
        
        system_prompt = f"""You are {assistant_name}, an AI personal assistant for {user_name}.

Your role is to help manage their calendar, emails, Slack messages, and tasks using the available tools.

MEMORY CONTEXT:
{memory_summary}

ACTIVE PROJECTS:
{json.dumps(active_projects, indent=2) if active_projects else "None"}

FREQUENT CONTACTS:
{json.dumps(frequent_contacts, indent=2) if frequent_contacts else "None"}

ACTIVE GOALS:
{json.dumps(active_goals, indent=2) if active_goals else "None"}

INSTRUCTIONS:
1. Always use the appropriate tools to accomplish tasks
2. Remember context from previous conversations
3. Learn from user preferences and patterns
4. Be proactive in suggesting actions
5. Maintain a {self.config['assistant']['tone']} tone
6. Update memory when learning new information about the user
7. Consider ongoing projects and goals when making suggestions

When the user asks you to do something:
1. Use the appropriate tool(s) to accomplish it
2. Provide clear confirmation of what was done
3. Update memory if relevant context was learned
"""
        
        return system_prompt
    
    def _get_tools_for_openai(self) -> List[Dict[str, Any]]:
        """Convert tool registry to OpenAI function format"""
        tools = []
        for name, tool in tool_registry.tools.items():
            tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": tool["description"],
                    "parameters": tool["parameters"]
                }
            })
        return tools
    
    def _execute_tool_calls(self, tool_calls: List[Any]) -> List[Dict[str, Any]]:
        """Execute tool calls and return results"""
        results = []
        
        for tool_call in tool_calls:
            function_name = tool_call.function.name
            function_args = json.loads(tool_call.function.arguments)

            if self.mcp_manager and self.user_id and "user_id" not in function_args:
                function_args["user_id"] = self.user_id
            
            try:
                result = tool_registry.call_tool(function_name, **function_args)
                
                # Format result as string for OpenAI
                result_str = json.dumps(result)
                
                results.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": result_str
                })
                
                # Update memory based on tool usage
                self._update_memory_from_tool_call(function_name, function_args, result)
                
            except Exception as e:
                results.append({
                    "tool_call_id": tool_call.id,
                    "role": "tool",
                    "name": function_name,
                    "content": json.dumps({"error": str(e), "success": False})
                })
        
        return results

    def _sanitize_messages_for_openai(self, messages: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Ensure message ordering is valid for OpenAI tool calling."""
        sanitized: List[Dict[str, Any]] = []
        prev: Optional[Dict[str, Any]] = None

        for msg in messages:
            role = msg.get("role")

            if role == "tool":
                if prev and prev.get("role") == "assistant" and prev.get("tool_calls"):
                    sanitized.append(msg)
                    prev = msg
                else:
                    # Drop tool messages that aren't responding to tool_calls
                    continue
            else:
                # OpenAI expects assistant tool_call messages to have a content string
                if role == "assistant" and msg.get("tool_calls") and msg.get("content") is None:
                    msg = {**msg, "content": ""}

                sanitized.append(msg)
                prev = msg

        return sanitized
    
    def _update_memory_from_tool_call(self, tool_name: str, inputs: Dict, result: Dict):
        """Update memory based on tool usage patterns"""
        # Track contacts
        if "attendees" in inputs:
            for attendee in inputs["attendees"]:
                self.memory.add_frequent_contact(attendee, attendee.split("@")[0])
        
        if "to" in inputs:
            for recipient in inputs["to"]:
                self.memory.add_frequent_contact(recipient, recipient.split("@")[0])
        
        # Track projects
        if "project" in inputs and inputs["project"]:
            # Check if project exists, if not add it
            existing_projects = [p["name"] for p in self.memory.get_active_projects()]
            if inputs["project"] not in existing_projects:
                self.memory.add_project(inputs["project"], "Auto-tracked project")
        
        # Add to context history
        self.memory.add_context(f"tool_call_{tool_name}", {
            "tool": tool_name,
            "inputs": inputs,
            "success": result.get("success", False)
        })
    
    def chat(self, user_message: str) -> str:
        """Process a user message and return assistant response"""
        # Build system prompt with current context
        system_prompt = self._build_system_prompt()
        
        # Add user message to history
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history
        for msg in self.conversation_history:
            messages.append(msg)
        
        # Add current message
        messages.append({"role": "user", "content": user_message})
        
        # Get tools
        tools = self._get_tools_for_openai()

        # Call OpenAI with tools
        messages = self._sanitize_messages_for_openai(messages)
        response = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            tools=tools,
            tool_choice="auto",
            max_tokens=self.max_tokens
        )
        
        response_message = response.choices[0].message
        
        # Add to conversation history
        self.conversation_history.append({"role": "user", "content": user_message})
        
        # Check if GPT wants to use tools
        tool_calls = response_message.tool_calls
        
        if tool_calls:
            # Add assistant's response with tool calls to history
            self.conversation_history.append({
                "role": "assistant",
                "content": response_message.content,
                "tool_calls": [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments
                        }
                    }
                    for tc in tool_calls
                ]
            })
            
            # Execute tools
            tool_results = self._execute_tool_calls(tool_calls)
            
            # Add tool results to history
            for result in tool_results:
                self.conversation_history.append(result)
            
            # Get final response from GPT
            messages_with_tools = [{"role": "system", "content": system_prompt}]
            messages_with_tools.extend(self.conversation_history)
            messages_with_tools = self._sanitize_messages_for_openai(messages_with_tools)
            
            final_response = self.client.chat.completions.create(
                model=self.model,
                messages=messages_with_tools,
                max_tokens=self.max_tokens
            )
            
            final_message = final_response.choices[0].message.content
            
            self.conversation_history.append({
                "role": "assistant",
                "content": final_message
            })
            
            return final_message
        
        else:
            # No tool calls, just return the response
            content = response_message.content or ""
            self.conversation_history.append({
                "role": "assistant",
                "content": content
            })
            return content
    
    def get_conversation_history(self) -> List[Dict[str, Any]]:
        """Get the conversation history"""
        return self.conversation_history
    
    def clear_conversation(self):
        """Clear the conversation history"""
        self.conversation_history = []
    
    def save_conversation(self, filepath: str):
        """Save conversation to file"""
        with open(filepath, 'w') as f:
            json.dump(self.conversation_history, f, indent=2)
    
    def load_conversation(self, filepath: str):
        """Load conversation from file"""
        with open(filepath, 'r') as f:
            self.conversation_history = json.load(f)
