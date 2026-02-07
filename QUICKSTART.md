# Quick Start Guide

Get up and running with your AI Personal Assistant in 5 minutes!

## Prerequisites

- Python 3.8 or higher
- An OpenAI API key ([Get one here](https://platform.openai.com/api-keys))

## Installation Steps

### 1. Extract the Project
```bash
unzip ai-personal-assistant.zip
cd ai-personal-assistant
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure API Key
```bash
# Copy the example environment file
cp .env.example .env

# Edit .env and add your API key
# OPENAI_API_KEY=sk-...your_key_here
```

### 4. Run the Assistant
```bash
python run_assistant.py
```

## First Commands to Try

Once the assistant starts, try these commands:

### Schedule a Meeting
```
Schedule a meeting with team@company.com tomorrow at 2pm about project review
```

### Create a Task
```
Create a high priority task to finish the Q1 report by Friday
```

### Draft an Email
```
Draft an email to sarah@company.com about the upcoming presentation
```

### Send a Slack Message
```
Send a message to #general saying "Deployment complete!"
```

### Check Your Schedule
```
What do I have scheduled this week?
```

## Need Help?

- Type `help` in the assistant for a full command list
- See `USAGE_GUIDE.md` for detailed examples
- Check `README.md` for architecture details

## Running Tests

```bash
pytest tests/test_assistant.py -v
```

## Customization

Edit `config/config.yaml` to customize:
- Working hours
- Default meeting duration
- Email signature
- Tool preferences

## Mock Mode

By default, the assistant runs in mock mode (no real API connections).
This is perfect for testing without connecting to real services.

To connect real services:
1. Set up Google Calendar/Gmail APIs
2. Set up Slack Bot tokens
3. Update `.env` with credentials
4. Set `USE_MOCK_DATA=false` in `.env`

## What's Next?

- Explore the memory features - the assistant learns your preferences!
- Try multi-step workflows
- Check out the tool registry to see all available actions
- Read the full documentation in `USAGE_GUIDE.md`

Happy organizing! 🚀
