# AI Personal Assistant with Context (OpenAI Version)

A fully-featured AI personal assistant that leverages OpenAI's GPT-4, function calling, and memory to manage your calendar, emails, tasks, and Slack communications.

## Features

- 📅 **Calendar Management**: Schedule, update, and query meetings
- 📧 **Email Integration**: Draft, send, and search emails
- 💬 **Slack Integration**: Send messages, search conversations, get channel info
- ✅ **Task Management**: Create, update, and track tasks
- 🧠 **Memory System**: Remembers your preferences, work style, and context
- 🔧 **Function Calling**: Natural language commands execute actual actions via GPT-4
- 🎯 **GPT-4 Powered**: Uses OpenAI's GPT-4 Turbo for intelligent responses

## Architecture

```
ai-personal-assistant/
├── src/
│   ├── assistant.py          # Main assistant orchestrator
│   ├── memory_manager.py     # Memory and context management
│   ├── tool_registry.py      # Tool calling registry
│   ├── mcp/
│   │   ├── calendar_mcp.py   # Calendar MCP server
│   │   ├── email_mcp.py      # Email MCP server
│   │   ├── slack_mcp.py      # Slack MCP server
│   │   └── tasks_mcp.py      # Task management MCP server
│   └── tools/
│       ├── calendar_tools.py # Calendar tool implementations
│       ├── email_tools.py    # Email tool implementations
│       ├── slack_tools.py    # Slack tool implementations
│       └── task_tools.py     # Task tool implementations
├── config/
│   ├── config.yaml           # Configuration file
│   └── mcp_config.json       # MCP server configurations
├── data/
│   ├── memory.json           # Persistent memory storage
│   └── conversations.json    # Conversation history
├── tests/
│   └── test_assistant.py     # Test suite
├── requirements.txt          # Python dependencies
├── setup.py                  # Package setup
├── .env.example              # Environment variables template
└── run_assistant.py          # Main entry point
```

## Installation

1. **Clone or extract the project**

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your API keys
```

4. **Configure MCPs**:
Edit `config/config.yaml` with your preferences

5. **Run the assistant**:
```bash
python run_assistant.py
```

## Usage Examples

### Calendar Management
```
> Schedule a meeting with John tomorrow at 2pm about Q1 planning
✓ Meeting scheduled: Q1 Planning with John on Feb 7, 2026 at 2:00 PM

> What meetings do I have this week?
📅 Your meetings this week:
- Q1 Planning with John - Feb 7, 2:00 PM
- Team Standup - Feb 8, 10:00 AM
...
```

### Email Management
```
> Draft an email to sarah@company.com about the project update
✓ Email drafted. Subject: Project Update
[Shows draft]
Send it? (yes/no)

> Search emails from last week about budget
📧 Found 3 emails about budget...
```

### Task Management
```
> Add a task to finish the presentation by Friday
✓ Task created: Finish presentation (Due: Feb 9, 2026)

> Show my high priority tasks
⚡ High Priority Tasks:
1. Finish presentation - Due Friday
2. Review code changes - Due tomorrow
```

### Slack Integration
```
> Send a message to #engineering channel about the deployment
✓ Message sent to #engineering

> What was discussed in #product yesterday?
💬 Yesterday in #product:
- New feature proposals
- Sprint planning discussion
...
```

## Memory Features

The assistant remembers:
- Your communication style and preferences
- Frequently contacted people
- Ongoing projects and their context
- Meeting patterns and scheduling preferences
- Task priorities and work habits
- Common phrases and terminology you use

## MCP Architecture

Each MCP server runs independently and provides:
- **Resources**: Access to underlying data (calendars, emails, etc.)
- **Tools**: Actions that can be performed
- **Prompts**: Context-aware templates

## Configuration

### API Keys Required
- Anthropic API key (for Claude)
- Google Calendar API (optional, for real calendar)
- Gmail API (optional, for real email)
- Slack API (optional, for real Slack)

### Using Mock Mode
By default, the assistant runs in mock mode with simulated data - perfect for testing without real API connections.

## Security

- All API keys stored in `.env` (never commit)
- Memory data stored locally
- Encrypted connections for all API calls
- User data never leaves your machine (except API calls)

## Extending

Add new MCPs by:
1. Creating a new MCP server in `src/mcp/`
2. Implementing tools in `src/tools/`
3. Registering in `tool_registry.py`
4. Adding configuration to `config/mcp_config.json`

## License

MIT License - See LICENSE file

## Support

For issues or questions, please open an issue on GitHub.
