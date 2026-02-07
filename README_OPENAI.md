# AI Personal Assistant - OpenAI/ChatGPT Version

## 🎯 Perfect for ChatGPT API Users!

This version is specifically designed for users with **OpenAI API keys** (ChatGPT). It uses **GPT-4 Turbo** with function calling instead of Anthropic's Claude.

## ✨ Key Differences from Anthropic Version

| Feature | OpenAI Version | Anthropic Version |
|---------|---------------|-------------------|
| **AI Model** | GPT-4 Turbo | Claude Sonnet 4.5 |
| **API Key** | OPENAI_API_KEY | ANTHROPIC_API_KEY |
| **Function Calling** | OpenAI Functions | Anthropic Tools |
| **Cost** | ~$0.01-0.03 per request | ~$0.003-0.015 per request |
| **Context Window** | 128K tokens | 200K tokens |

## 🚀 Quick Start

### 1. Get Your OpenAI API Key

1. Go to [OpenAI Platform](https://platform.openai.com/)
2. Sign in or create an account
3. Navigate to [API Keys](https://platform.openai.com/api-keys)
4. Click "Create new secret key"
5. Copy your key (starts with `sk-...`)

### 2. Install and Configure

```bash
# Extract the project
unzip ai-personal-assistant-openai.zip
cd ai-personal-assistant-openai

# Install dependencies
pip install -r requirements.txt

# Setup environment
cp .env.example .env

# Edit .env and add your key:
# OPENAI_API_KEY=sk-...your_actual_key_here
nano .env  # or use any text editor
```

### 3. Run the Assistant

```bash
python run_assistant.py
```

## 💰 Cost Estimate

Using GPT-4 Turbo:
- **Input**: $0.01 per 1K tokens
- **Output**: $0.03 per 1K tokens

Typical costs per session:
- Simple tasks (schedule meeting): ~$0.01-0.02
- Complex tasks (multiple operations): ~$0.03-0.05
- Full conversation (10-15 exchanges): ~$0.10-0.20

**Tip**: Start with GPT-4 Turbo. You can switch to GPT-3.5-Turbo (cheaper) by editing `config/config.yaml`:
```yaml
assistant:
  model: "gpt-3.5-turbo"  # Much cheaper!
```

## 🔧 Available Models

Edit `config/config.yaml` to change models:

```yaml
assistant:
  model: "gpt-4-turbo-preview"  # Best quality (default)
  # model: "gpt-4"               # Older GPT-4
  # model: "gpt-3.5-turbo"       # Faster, cheaper
```

## 📝 Example Usage

```
You: Schedule a meeting with john@company.com tomorrow at 2pm about Q1 review

🤖 Assistant: I've scheduled a meeting titled "Q1 Review" with john@company.com 
for tomorrow, February 7, 2026 at 2:00 PM. The meeting is set for 60 minutes.

You: Create a high priority task to prepare the presentation

🤖 Assistant: Task created successfully! 
- Title: Prepare the presentation
- Priority: High
- Status: Todo
- Created: Feb 6, 2026
```

## 🎯 What Works

✅ All 31 tools (calendar, email, Slack, tasks)
✅ Persistent memory and learning
✅ Natural language understanding
✅ Multi-step workflows
✅ Context awareness
✅ Mock mode for testing

## 🔄 Switching Between Models

### For Better Quality (Higher Cost)
```yaml
model: "gpt-4-turbo-preview"  # Best reasoning
```

### For Speed and Lower Cost
```yaml
model: "gpt-3.5-turbo"  # 10x cheaper!
```

## ⚡ Performance Tips

1. **Use GPT-3.5-Turbo for simple tasks** - It's much faster and cheaper
2. **Use GPT-4 for complex planning** - Better at multi-step reasoning
3. **Clear conversation history** - Type `clear` to save tokens
4. **Batch similar tasks** - More efficient than multiple conversations

## 🆚 GPT-4 vs GPT-3.5 for This Assistant

| Task Type | Recommended Model |
|-----------|------------------|
| Schedule single meeting | GPT-3.5-Turbo ✅ |
| Draft simple email | GPT-3.5-Turbo ✅ |
| Complex multi-step workflow | GPT-4 Turbo ✅ |
| Understanding context/memory | GPT-4 Turbo ✅ |
| Creating tasks | GPT-3.5-Turbo ✅ |
| Natural conversation | GPT-4 Turbo ✅ |

## 🔐 API Key Security

**Important**: Never commit your `.env` file!

```bash
# .env file contains your API key
OPENAI_API_KEY=sk-...

# This file is already in .gitignore
```

Your API key:
- Starts with `sk-`
- Should never be shared
- Can be rotated if compromised
- Has usage limits you can set

## 📊 Monitor Your Usage

Track your API usage at: https://platform.openai.com/usage

Set spending limits:
1. Go to [Billing](https://platform.openai.com/account/billing)
2. Set monthly budget cap
3. Get email alerts

## 🛠️ Troubleshooting

### Error: "Incorrect API key provided"
- Check your API key in `.env`
- Make sure it starts with `sk-`
- Verify it's not expired

### Error: "Rate limit exceeded"
- You've hit your usage limit
- Wait a few minutes or upgrade your plan
- Check [usage page](https://platform.openai.com/usage)

### Error: "Model not found"
- Check model name in `config/config.yaml`
- Use: `gpt-4-turbo-preview` or `gpt-3.5-turbo`

### Assistant is slow
- Switch to `gpt-3.5-turbo` for faster responses
- Reduce `max_tokens` in config

## 📚 Documentation

All the same docs as the Anthropic version:
- `README.md` - Full documentation
- `QUICKSTART.md` - Setup guide
- `USAGE_GUIDE.md` - Examples and tips
- `PROJECT_STRUCTURE.md` - Code architecture

## 🔄 Migrating from Anthropic Version

If you have the Anthropic version and want to switch:

1. This version is a drop-in replacement
2. Just change the API key in `.env`
3. All data files are compatible
4. Memory transfers automatically

## 💡 Tips for Best Results

1. **Be specific**: "Schedule meeting tomorrow at 2pm" vs "Schedule a meeting"
2. **Use natural language**: GPT-4 understands context well
3. **Provide context**: "This is for the Q1 project"
4. **Chain commands**: "Schedule meeting AND send email to team"

## 🎁 What's Included

- ✅ Full source code (~2,000 lines)
- ✅ 31 working tools
- ✅ Memory system
- ✅ Test suite
- ✅ Complete documentation
- ✅ Mock mode (no real APIs needed)
- ✅ Configuration files
- ✅ Setup scripts

## 📈 Next Steps

1. **Try it out** - Run in mock mode first
2. **Customize** - Edit `config/config.yaml`
3. **Connect real APIs** - Link Gmail, Google Calendar, Slack
4. **Extend it** - Add your own tools
5. **Optimize costs** - Use GPT-3.5 for simple tasks

## 🤝 Support

- Check the documentation files
- Review the code examples
- Test with mock data first
- Monitor your API usage

---

**Built with ❤️ for OpenAI API users**

Model: GPT-4 Turbo
Version: 1.0.0
License: MIT
