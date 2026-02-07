"""
Slack MCP Server
"""
from typing import List, Dict, Any, Optional

from mcp.server.fastmcp import FastMCP

from ..tools.slack_tools import SlackTools

mcp = FastMCP("Slack", json_response=True)
slack = SlackTools()


@mcp.tool()
def send_slack_message(channel: str = "", text: str = "", thread_ts: Optional[str] = None, user_id: Optional[str] = None) -> Dict[str, Any]:
    return slack.send_message(channel=channel, text=text, thread_ts=thread_ts)


@mcp.tool()
def get_slack_messages(channel: str = "", limit: int = 20, after_date: Optional[str] = None, user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    return slack.get_channel_messages(channel=channel, limit=limit, after_date=after_date)


@mcp.tool()
def search_slack_messages(
    query: str,
    channel: Optional[str] = None,
    user: Optional[str] = None,
    after_date: Optional[str] = None,
    user_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    return slack.search_messages(query=query, channel=channel, user=user, after_date=after_date)


@mcp.tool()
def get_slack_channels(user_id: Optional[str] = None) -> List[Dict[str, Any]]:
    return slack.get_channels()


@mcp.tool()
def get_slack_channel_info(channel: str = "", user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
    return slack.get_channel_info(channel=channel)


@mcp.tool()
def add_slack_reaction(message_id: str = "", emoji: str = "", user_id: Optional[str] = None) -> Dict[str, Any]:
    return slack.add_reaction(message_id=message_id, emoji=emoji)


@mcp.tool()
def get_slack_user_activity(user: str = "", days: int = 7, user_id: Optional[str] = None) -> Dict[str, Any]:
    return slack.get_user_activity(user=user, days=days)


@mcp.tool()
def create_slack_channel(name: str = "", is_private: bool = False, user_id: Optional[str] = None) -> Dict[str, Any]:
    return slack.create_channel(name=name, is_private=is_private)


if __name__ == "__main__":
    mcp.run(transport="stdio")
