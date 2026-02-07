"""
Slack Tools - Slack integration functionality
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path

from dateutil import parser as dt_parser
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError


class SlackTools:
    """Tools for Slack integration"""
    
    def __init__(self, data_path: str = "data/slack_data.json"):
        self.use_mock = os.getenv("USE_MOCK_DATA", "true").lower() == "true"
        self.data_path = Path(data_path)
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        self.data = {}
        self.client = None

        if self.use_mock:
            self.data = self._load_data()
        else:
            token = os.getenv("SLACK_BOT_TOKEN")
            if not token:
                raise ValueError("SLACK_BOT_TOKEN not set in environment variables")
            self.client = WebClient(token=token)
    
    def _load_data(self) -> Dict[str, Any]:
        """Load Slack data from storage"""
        if self.data_path.exists():
            with open(self.data_path, 'r') as f:
                return json.load(f)
        return {
            "channels": [
                {"id": "C001", "name": "general", "members": []},
                {"id": "C002", "name": "engineering", "members": []},
                {"id": "C003", "name": "product", "members": []}
            ],
            "messages": [],
            "users": []
        }
    
    def _save_data(self):
        """Save Slack data to storage"""
        with open(self.data_path, 'w') as f:
            json.dump(self.data, f, indent=2)

    def _resolve_channel_id(self, channel: str) -> str:
        if channel.startswith("C") or channel.startswith("G"):
            return channel

        name = channel.lstrip("#")
        resp = self.client.conversations_list(types="public_channel,private_channel")
        for ch in resp.get("channels", []):
            if ch.get("name") == name:
                return ch["id"]
        raise ValueError(f"Channel not found: {channel}")
    
    def send_message(
        self,
        channel: str,
        text: str,
        thread_ts: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send a message to a Slack channel"""
        if not self.use_mock:
            try:
                channel_id = self._resolve_channel_id(channel)
                resp = self.client.chat_postMessage(
                    channel=channel_id,
                    text=text,
                    thread_ts=thread_ts
                )
                ts = resp.get("ts")
                message_id = f"{channel_id}|{ts}" if ts else None
                return {
                    "success": True,
                    "message": {
                        "id": message_id,
                        "channel": channel_id,
                        "text": text,
                        "timestamp": ts
                    },
                    "response": f"Message sent to {channel}"
                }
            except SlackApiError as e:
                return {"success": False, "message": f"Slack error: {e.response['error']}"}

        message = {
            "id": f"msg_{len(self.data['messages']) + 1}",
            "channel": channel,
            "text": text,
            "user": "assistant",
            "timestamp": datetime.now().isoformat(),
            "thread_ts": thread_ts,
            "reactions": []
        }
        
        self.data["messages"].append(message)
        self._save_data()
        
        return {
            "success": True,
            "message": message,
            "response": f"Message sent to {channel}"
        }
    
    def get_channel_messages(
        self,
        channel: str,
        limit: int = 20,
        after_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get messages from a channel"""
        if not self.use_mock:
            channel_id = self._resolve_channel_id(channel)
            params: Dict[str, Any] = {"channel": channel_id, "limit": limit}
            if after_date:
                after_dt = dt_parser.isoparse(after_date)
                params["oldest"] = after_dt.timestamp()
            resp = self.client.conversations_history(**params)
            messages = []
            for m in resp.get("messages", []):
                message_id = f"{channel_id}|{m.get('ts')}"
                messages.append({
                    "id": message_id,
                    "channel": channel_id,
                    "text": m.get("text", ""),
                    "user": m.get("user"),
                    "timestamp": m.get("ts")
                })
            return messages

        messages = [
            m for m in self.data["messages"]
            if m["channel"] == channel
        ]
        
        if after_date:
            after_dt = datetime.fromisoformat(after_date)
            messages = [
                m for m in messages
                if datetime.fromisoformat(m["timestamp"]) >= after_dt
            ]
        
        # Sort by timestamp, newest first
        messages.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return messages[:limit]
    
    def search_messages(
        self,
        query: str,
        channel: Optional[str] = None,
        user: Optional[str] = None,
        after_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search messages across channels"""
        if not self.use_mock:
            q_parts = [query] if query else []
            if channel:
                q_parts.append(f"in:#{channel.lstrip('#')}")
            if user:
                q_parts.append(f"from:{user}")
            if after_date:
                after_dt = dt_parser.isoparse(after_date)
                q_parts.append(f"after:{after_dt.strftime('%Y-%m-%d')}")

            q = " ".join(q_parts).strip()
            try:
                resp = self.client.search_messages(query=q, count=20)
                matches = resp.get("messages", {}).get("matches", [])
                results = []
                for m in matches:
                    results.append({
                        "id": f"{m.get('channel', {}).get('id')}|{m.get('ts')}",
                        "channel": m.get("channel", {}).get("id"),
                        "text": m.get("text", ""),
                        "user": m.get("username") or m.get("user"),
                        "timestamp": m.get("ts")
                    })
                return results
            except SlackApiError as e:
                return [{"error": f"Slack search failed: {e.response['error']}"}]

        results = self.data["messages"]
        
        if query:
            query_lower = query.lower()
            results = [
                m for m in results
                if query_lower in m["text"].lower()
            ]
        
        if channel:
            results = [m for m in results if m["channel"] == channel]
        
        if user:
            results = [m for m in results if m["user"] == user]
        
        if after_date:
            after_dt = datetime.fromisoformat(after_date)
            results = [
                m for m in results
                if datetime.fromisoformat(m["timestamp"]) >= after_dt
            ]
        
        results.sort(key=lambda x: x["timestamp"], reverse=True)
        
        return results
    
    def get_channels(self) -> List[Dict[str, Any]]:
        """Get list of all channels"""
        if not self.use_mock:
            resp = self.client.conversations_list(types="public_channel,private_channel")
            return resp.get("channels", [])
        return self.data["channels"]
    
    def get_channel_info(self, channel: str) -> Optional[Dict[str, Any]]:
        """Get information about a specific channel"""
        if not self.use_mock:
            channel_id = self._resolve_channel_id(channel)
            resp = self.client.conversations_info(channel=channel_id)
            return resp.get("channel")

        for ch in self.data["channels"]:
            if ch["name"] == channel or ch["id"] == channel:
                # Add message count
                message_count = len([
                    m for m in self.data["messages"]
                    if m["channel"] == channel or m["channel"] == ch["name"]
                ])
                return {**ch, "message_count": message_count}
        return None
    
    def add_reaction(self, message_id: str, emoji: str) -> Dict[str, Any]:
        """Add a reaction to a message"""
        if not self.use_mock:
            if "|" not in message_id:
                return {
                    "success": False,
                    "message": "message_id must be in the form 'channel_id|timestamp'"
                }
            channel_id, ts = message_id.split("|", 1)
            try:
                self.client.reactions_add(channel=channel_id, name=emoji, timestamp=ts)
                return {"success": True, "message": f"Reaction {emoji} added"}
            except SlackApiError as e:
                return {"success": False, "message": f"Slack error: {e.response['error']}"}

        for message in self.data["messages"]:
            if message["id"] == message_id:
                if emoji not in message["reactions"]:
                    message["reactions"].append(emoji)
                    self._save_data()
                
                return {
                    "success": True,
                    "message": f"Reaction {emoji} added"
                }
        
        return {
            "success": False,
            "message": f"Message with ID '{message_id}' not found"
        }
    
    def get_user_activity(self, user: str, days: int = 7) -> Dict[str, Any]:
        """Get user activity summary"""
        if not self.use_mock:
            query = f"from:{user}"
            try:
                resp = self.client.search_messages(query=query, count=100)
                matches = resp.get("messages", {}).get("matches", [])
                channels_posted = {m.get("channel", {}).get("id") for m in matches}
                most_recent = matches[0] if matches else None
                return {
                    "user": user,
                    "days": days,
                    "message_count": len(matches),
                    "channels_active": list(channels_posted),
                    "most_recent": most_recent
                }
            except SlackApiError as e:
                return {"user": user, "error": f"Slack error: {e.response['error']}"}

        from datetime import timedelta
        
        cutoff = datetime.now() - timedelta(days=days)
        
        user_messages = [
            m for m in self.data["messages"]
            if m["user"] == user
            and datetime.fromisoformat(m["timestamp"]) >= cutoff
        ]
        
        channels_posted = set(m["channel"] for m in user_messages)
        
        return {
            "user": user,
            "days": days,
            "message_count": len(user_messages),
            "channels_active": list(channels_posted),
            "most_recent": user_messages[0] if user_messages else None
        }
    
    def create_channel(self, name: str, is_private: bool = False) -> Dict[str, Any]:
        """Create a new channel"""
        if not self.use_mock:
            try:
                resp = self.client.conversations_create(
                    name=name,
                    is_private=is_private
                )
                return {
                    "success": True,
                    "channel": resp.get("channel"),
                    "message": f"Channel #{name} created"
                }
            except SlackApiError as e:
                return {"success": False, "message": f"Slack error: {e.response['error']}"}

        # Check if channel already exists
        for ch in self.data["channels"]:
            if ch["name"] == name:
                return {
                    "success": False,
                    "message": f"Channel '{name}' already exists"
                }
        
        channel = {
            "id": f"C{len(self.data['channels']) + 1:03d}",
            "name": name,
            "is_private": is_private,
            "members": [],
            "created_at": datetime.now().isoformat()
        }
        
        self.data["channels"].append(channel)
        self._save_data()
        
        return {
            "success": True,
            "channel": channel,
            "message": f"Channel #{name} created"
        }


def register_slack_tools(registry):
    """Register all Slack tools with the registry"""
    slack = SlackTools()
    
    registry.register_tool(
        name="send_slack_message",
        func=slack.send_message,
        description="Send a message to a Slack channel",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "channel": {"type": "string", "description": "Channel name or ID"},
                "text": {"type": "string", "description": "Message text"},
                "thread_ts": {"type": "string", "description": "Thread timestamp for replies"}
            },
            "required": ["channel", "text"]
        }
    )
    
    registry.register_tool(
        name="get_slack_messages",
        func=slack.get_channel_messages,
        description="Get messages from a Slack channel",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "channel": {"type": "string", "description": "Channel name or ID"},
                "limit": {"type": "integer", "description": "Number of messages to retrieve"},
                "after_date": {"type": "string", "description": "Get messages after this date"}
            },
            "required": ["channel"]
        }
    )
    
    registry.register_tool(
        name="search_slack_messages",
        func=slack.search_messages,
        description="Search messages across Slack channels",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "channel": {"type": "string", "description": "Limit to specific channel"},
                "user": {"type": "string", "description": "Filter by user"},
                "after_date": {"type": "string", "description": "Filter messages after date"}
            },
            "required": ["query"]
        }
    )
    
    registry.register_tool(
        name="get_slack_channels",
        func=slack.get_channels,
        description="Get list of all Slack channels",
        category="slack",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False
        }
    )
    
    registry.register_tool(
        name="get_slack_channel_info",
        func=slack.get_channel_info,
        description="Get information about a specific Slack channel",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "channel": {"type": "string", "description": "Channel name or ID"}
            },
            "required": ["channel"]
        }
    )
    
    registry.register_tool(
        name="add_slack_reaction",
        func=slack.add_reaction,
        description="Add a reaction emoji to a Slack message",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "message_id": {"type": "string", "description": "Message ID"},
                "emoji": {"type": "string", "description": "Emoji name"}
            },
            "required": ["message_id", "emoji"]
        }
    )
    
    registry.register_tool(
        name="get_slack_user_activity",
        func=slack.get_user_activity,
        description="Get user activity summary on Slack",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "user": {"type": "string", "description": "Username"},
                "days": {"type": "integer", "description": "Number of days to analyze"}
            },
            "required": ["user"]
        }
    )
    
    registry.register_tool(
        name="create_slack_channel",
        func=slack.create_channel,
        description="Create a new Slack channel",
        category="slack",
        parameters={
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Channel name"},
                "is_private": {"type": "boolean", "description": "Whether channel is private"}
            },
            "required": ["name"]
        }
    )
