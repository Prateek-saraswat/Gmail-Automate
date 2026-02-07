"""
MCP Client Manager - Connects to MCP servers and exposes tools locally.
"""
import asyncio
import json
import os
import sys
from threading import Thread
from typing import Any, Dict, List, Optional, Tuple

from mcp.client.stdio import stdio_client, StdioServerParameters
from mcp.client.session import ClientSession


class MCPClientManager:
    def __init__(self, config_path: str):
        with open(config_path, "r") as f:
            self.config = json.load(f)

        self.loop = asyncio.new_event_loop()
        self.thread = Thread(target=self.loop.run_forever, daemon=True)
        self.thread.start()

        self._stdio_cms: Dict[str, Any] = {}
        self._sessions: Dict[str, ClientSession] = {}
        self._tool_to_server: Dict[str, str] = {}
        self._tools: Dict[str, Any] = {}

        self._run(self._connect_all())

    def _run(self, coro):
        future = asyncio.run_coroutine_threadsafe(coro, self.loop)
        return future.result()

    async def _connect_all(self):
        servers = self.config.get("mcpServers", {})
        for name, cfg in servers.items():
            await self._connect_server(name, cfg)
            await self._load_tools(name)

    async def _connect_server(self, name: str, cfg: Dict[str, Any]):
        env = {**os.environ, **cfg.get("env", {})}
        command = cfg.get("command", sys.executable)
        if command == "python":
            command = sys.executable
        params = StdioServerParameters(
            command=command,
            args=cfg.get("args", []),
            env=env
        )

        stdio_cm = stdio_client(params)
        read, write = await stdio_cm.__aenter__()

        session = ClientSession(read, write)
        await session.__aenter__()
        await session.initialize()

        self._stdio_cms[name] = stdio_cm
        self._sessions[name] = session

    async def _load_tools(self, server_name: str):
        session = self._sessions[server_name]
        tool_list = await session.list_tools()

        for tool in tool_list.tools:
            if tool.name in self._tool_to_server:
                raise ValueError(f"Duplicate tool name across MCP servers: {tool.name}")

            self._tool_to_server[tool.name] = server_name
            self._tools[tool.name] = tool

    def list_tools(self) -> List[Any]:
        return list(self._tools.values())

    def get_tool_schema(self, name: str) -> Optional[Dict[str, Any]]:
        tool = self._tools.get(name)
        if not tool:
            return None
        schema = getattr(tool, "inputSchema", None) or {"type": "object", "properties": {}}
        if "properties" not in schema:
            schema["properties"] = {}
        return schema

    def get_tool_description(self, name: str) -> Optional[str]:
        tool = self._tools.get(name)
        return getattr(tool, "description", None) if tool else None

    def call_tool(self, name: str, arguments: Dict[str, Any]) -> Any:
        server = self._tool_to_server.get(name)
        if not server:
            raise ValueError(f"Tool not found in MCP servers: {name}")

        result = self._run(self._call_tool_async(server, name, arguments))
        return self._extract_result(result)

    async def _call_tool_async(self, server: str, name: str, arguments: Dict[str, Any]):
        session = self._sessions[server]
        return await session.call_tool(name, arguments)

    def _extract_result(self, result: Any) -> Any:
        structured = getattr(result, "structuredContent", None)
        if structured is not None:
            return structured

        content = getattr(result, "content", None)
        if not content:
            return None

        # MCP content can be a list of items; try to parse text/json
        try:
            if isinstance(content, list) and content:
                item = content[0]
                text = getattr(item, "text", None) or item.get("text")
                if text:
                    return json.loads(text)
            elif isinstance(content, str):
                return json.loads(content)
        except Exception:
            pass

        return content

    def close(self):
        for session in self._sessions.values():
            try:
                self._run(session.__aexit__(None, None, None))
            except Exception:
                pass
        for cm in self._stdio_cms.values():
            try:
                self._run(cm.__aexit__(None, None, None))
            except Exception:
                pass
