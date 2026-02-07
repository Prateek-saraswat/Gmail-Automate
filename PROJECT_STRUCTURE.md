# AI Personal Assistant - Project Structure

## Complete File Tree

```
ai-personal-assistant/
├── README.md                    # Main project documentation
├── QUICKSTART.md               # 5-minute setup guide
├── USAGE_GUIDE.md              # Comprehensive usage examples
├── LICENSE                     # MIT License
├── requirements.txt            # Python dependencies
├── setup.py                    # Package installation script
├── run_assistant.py           # Main entry point (executable)
├── .env.example               # Environment variables template
│
├── config/                    # Configuration files
│   ├── config.yaml           # Main configuration
│   └── mcp_config.json       # MCP server configurations
│
├── src/                      # Source code
│   ├── __init__.py
│   ├── assistant.py          # Main AI assistant orchestrator
│   ├── memory_manager.py     # Persistent memory & context
│   ├── tool_registry.py      # Central tool registry
│   │
│   ├── tools/                # Tool implementations
│   │   ├── __init__.py
│   │   ├── calendar_tools.py # Calendar management
│   │   ├── email_tools.py    # Email operations
│   │   ├── slack_tools.py    # Slack integration
│   │   └── task_tools.py     # Task management
│   │
│   └── mcp/                  # MCP server implementations
│       └── (MCP servers can be added here)
│
├── data/                     # Persistent data storage
│   ├── memory.json           # (Created at runtime)
│   ├── calendar_data.json    # (Created at runtime)
│   ├── email_data.json       # (Created at runtime)
│   ├── slack_data.json       # (Created at runtime)
│   └── tasks_data.json       # (Created at runtime)
│
├── logs/                     # Log files
│   └── assistant.log         # (Created at runtime)
│
└── tests/                    # Test suite
    ├── test_assistant.py     # Comprehensive tests
    └── data/                 # Test data directory
```

## Key Components

### Core Files

| File | Description | Lines of Code |
|------|-------------|---------------|
| `src/assistant.py` | Main orchestrator, handles Claude API calls | ~200 |
| `src/memory_manager.py` | Persistent memory and context | ~180 |
| `src/tool_registry.py` | Tool registration and execution | ~90 |

### Tool Implementations

| File | Tools Provided | Lines of Code |
|------|----------------|---------------|
| `src/tools/calendar_tools.py` | 6 calendar tools | ~260 |
| `src/tools/email_tools.py` | 8 email tools | ~250 |
| `src/tools/slack_tools.py` | 8 Slack tools | ~230 |
| `src/tools/task_tools.py` | 9 task tools | ~260 |

**Total Tools:** 31 different tool functions

### Configuration Files

| File | Purpose |
|------|---------|
| `config/config.yaml` | Assistant settings, tool preferences, working hours |
| `config/mcp_config.json` | MCP server command configurations |
| `.env.example` | API keys and environment variables template |

### Documentation

| File | Purpose |
|------|---------|
| `README.md` | Project overview and architecture |
| `QUICKSTART.md` | 5-minute setup guide |
| `USAGE_GUIDE.md` | Detailed usage examples and tips |
| `PROJECT_STRUCTURE.md` | This file - project structure |

## Total Project Stats

- **Total Files:** 25+
- **Total Lines of Code:** ~2,000+
- **Tool Functions:** 31
- **Test Cases:** 15+
- **Documentation Pages:** 4

## Component Relationships

```
run_assistant.py
    └── assistant.py (AIPersonalAssistant)
        ├── memory_manager.py (MemoryManager)
        ├── tool_registry.py (ToolRegistry)
        └── Anthropic API (Claude)
            │
            ├── tool_use → calendar_tools.py
            ├── tool_use → email_tools.py
            ├── tool_use → slack_tools.py
            └── tool_use → task_tools.py
                    │
                    └── Data Storage (JSON files)
```

## Data Flow

1. **User Input** → run_assistant.py
2. **Assistant** → Loads memory context
3. **Claude API** → Receives system prompt + user message + tools
4. **Tool Execution** → Calls appropriate tool functions
5. **Memory Update** → Stores context and patterns
6. **Response** → Returns to user

## Extensibility Points

### Adding New Tools

1. Create `src/tools/new_tool.py`
2. Implement tool functions
3. Create registration function
4. Update `src/assistant.py` to register tools
5. Add configuration to `config/config.yaml`

### Adding MCP Servers

1. Create `src/mcp/new_mcp.py`
2. Implement MCP server protocol
3. Add to `config/mcp_config.json`
4. Update tool registry

### Customizing Memory

1. Edit `src/memory_manager.py`
2. Add new memory categories
3. Implement search/retrieval logic
4. Update system prompt template

## File Permissions

```bash
# Executable
-rwxr-xr-x  run_assistant.py

# Configuration (read-only recommended)
-rw-r--r--  config/*.yaml
-rw-r--r--  config/*.json

# Data files (read-write)
-rw-r--r--  data/*.json

# Source code
-rw-r--r--  src/**/*.py
```

## Environment Setup

Required environment variables in `.env`:
- `ANTHROPIC_API_KEY` - **Required**
- `GOOGLE_CALENDAR_CREDENTIALS_PATH` - Optional
- `GOOGLE_GMAIL_CREDENTIALS_PATH` - Optional
- `SLACK_BOT_TOKEN` - Optional
- `USE_MOCK_DATA` - Default: true

## Dependencies

See `requirements.txt` for full list. Key dependencies:
- `anthropic` - Claude API client
- `pyyaml` - Configuration parsing
- `rich` - Terminal UI
- `prompt-toolkit` - Interactive CLI
- `pytest` - Testing framework

## Development Workflow

1. **Setup:** `pip install -r requirements.txt`
2. **Configure:** Copy `.env.example` to `.env`
3. **Run:** `python run_assistant.py`
4. **Test:** `pytest tests/`
5. **Customize:** Edit `config/config.yaml`

## Production Deployment

For production use:
1. Set `DEBUG=false` in `.env`
2. Configure real API credentials
3. Set up proper logging
4. Implement database instead of JSON
5. Add authentication layer
6. Deploy behind a web interface

---

**Last Updated:** February 6, 2026
**Version:** 1.0.0
**License:** MIT
