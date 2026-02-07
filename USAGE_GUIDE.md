# Usage Guide - AI Personal Assistant

## Getting Started

### First Time Setup

1. **Install dependencies:**
```bash
pip install -r requirements.txt
```

2. **Configure your environment:**
```bash
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY
```

3. **Run the assistant:**
```bash
python run_assistant.py
```

## Example Conversations

### Calendar Management

**Schedule a meeting:**
```
You: Schedule a meeting with john@company.com tomorrow at 2pm about Q1 planning
Assistant: I've scheduled the meeting "Q1 Planning" with john@company.com for tomorrow at 2:00 PM
```

**Check your schedule:**
```
You: What do I have scheduled this week?
Assistant: Here are your meetings this week:
- Q1 Planning with John - Tomorrow, 2:00 PM
- Team Standup - Thursday, 10:00 AM
```

**Find free time:**
```
You: When am I free tomorrow afternoon?
Assistant: You have these free slots tomorrow afternoon:
- 3:00 PM - 5:00 PM (120 minutes)
```

### Email Management

**Draft an email:**
```
You: Draft an email to sarah@company.com about the project update
Assistant: I've created a draft email:
To: sarah@company.com
Subject: Project Update
Body: [Generated content]

Would you like me to send it?
```

**Search emails:**
```
You: Find emails from last week about budget
Assistant: Found 3 emails about budget from last week:
1. Budget Review - From: finance@company.com
2. Q2 Budget Planning - From: manager@company.com
...
```

### Task Management

**Create tasks:**
```
You: Add a task to finish the presentation by Friday, high priority
Assistant: Task created: "Finish presentation"
Priority: High
Due: Friday, Feb 9, 2026
```

**View tasks:**
```
You: Show me my high priority tasks
Assistant: High Priority Tasks:
1. Finish presentation - Due Friday
2. Review code changes - Due Tomorrow
```

### Slack Integration

**Send messages:**
```
You: Send a message to #engineering about the deployment
Assistant: Message sent to #engineering:
"Deployment scheduled for tonight at 8 PM EST"
```

**Search conversations:**
```
You: What was discussed in #product yesterday?
Assistant: Yesterday in #product:
- New feature proposals for Q2
- User feedback discussion
- Sprint planning for next week
```

## Advanced Features

### Memory and Context

The assistant remembers:
- Your communication style
- Frequently contacted people
- Ongoing projects
- Work patterns and preferences

**Example:**
```
You: Schedule my usual meeting with the team
Assistant: I've scheduled your weekly team standup for Thursday at 10 AM, as usual.
```

### Natural Language Understanding

You can use natural language:
- "tomorrow" instead of "2026-02-07"
- "next week" instead of specific dates
- "my usual time" for recurring patterns
- "the presentation I mentioned earlier"

### Multi-Step Workflows

**Example workflow:**
```
You: I need to organize the Q1 review
Assistant: I can help with that. Let me:
1. Schedule a meeting
2. Send invites to stakeholders
3. Create a task for presentation prep
4. Draft an agenda email

Should I proceed with all of these?
```

## Tips for Best Results

1. **Be specific about dates and times**
   - Good: "tomorrow at 2pm"
   - Better: "tomorrow (Feb 7) at 2:00 PM EST"

2. **Mention context for better memory**
   - "This is for the Q1 review project"
   - "Add this to the engineering sprint"

3. **Use natural follow-ups**
   - "Yes, send it"
   - "Also add John to that meeting"
   - "Make it high priority"

4. **Review before executing**
   - The assistant will show you drafts
   - Confirm before sending emails
   - Review scheduled meetings

## Troubleshooting

### Assistant not responding
- Check your internet connection
- Verify ANTHROPIC_API_KEY is set correctly
- Check API rate limits

### Tools not working
- Ensure all data directories exist
- Check file permissions
- Review logs in `logs/assistant.log`

### Memory not persisting
- Verify `data/memory.json` exists
- Check file write permissions
- Clear and restart if corrupted

## Command Reference

| Command | Description |
|---------|-------------|
| `help` | Show help information |
| `history` | View conversation history |
| `clear` | Clear current conversation |
| `memory` | Show memory summary |
| `quit` / `exit` | Exit the assistant |

## Configuration

Edit `config/config.yaml` to customize:
- Working hours
- Default meeting duration
- Email signature
- Communication tone
- Tool preferences
