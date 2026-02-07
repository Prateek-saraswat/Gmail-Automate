#!/usr/bin/env python3
"""
AI Personal Assistant - Main entry point
"""
import sys
import os
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from rich.console import Console
from rich.panel import Panel
from rich.markdown import Markdown
from rich.prompt import Prompt
from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from datetime import datetime

from assistant import AIPersonalAssistant


console = Console()


def print_banner():
    """Print welcome banner"""
    banner = """
╔═══════════════════════════════════════════════════════════╗
║                                                           ║
║        🤖 AI Personal Assistant with Context              ║
║              Powered by OpenAI GPT-4                      ║
║                                                           ║
║  Your intelligent assistant for calendar, email,         ║
║  Slack, and task management                              ║
║                                                           ║
╚═══════════════════════════════════════════════════════════╝
"""
    console.print(banner, style="bold cyan")


def print_help():
    """Print help information"""
    help_text = """
## Available Commands

**Calendar:**
- Schedule a meeting with [person] on [date] at [time]
- What meetings do I have this week?
- Cancel my meeting with [person]
- Find free time tomorrow

**Email:**
- Draft an email to [person] about [topic]
- Search emails from [person] about [topic]
- Send the draft email
- Show my recent emails

**Slack:**
- Send a message to #[channel] about [topic]
- What was discussed in #[channel] yesterday?
- Search Slack for [query]
- Show me active channels

**Tasks:**
- Create a task to [description]
- Show my high priority tasks
- What tasks are due this week?
- Mark task [id] as complete

**General:**
- help - Show this help
- history - Show conversation history
- clear - Clear conversation
- memory - Show memory summary
- quit/exit - Exit the assistant

Just talk naturally! The assistant understands context.
"""
    console.print(Markdown(help_text))


def display_response(response: str):
    """Display assistant response in a nice format"""
    console.print(Panel(
        Markdown(response),
        title="🤖 Assistant",
        border_style="cyan"
    ))


def main():
    """Main entry point"""
    print_banner()
    
    # Check for .env file
    if not Path(".env").exists():
        console.print("[yellow]⚠️  No .env file found. Creating from .env.example...[/yellow]")
        if Path(".env.example").exists():
            import shutil
            shutil.copy(".env.example", ".env")
            console.print("[green]✓ Created .env file. Please edit it with your API key.[/green]")
            console.print("[yellow]Set your ANTHROPIC_API_KEY in .env and run again.[/yellow]")
            return
        else:
            console.print("[red]✗ No .env.example found. Please create .env manually.[/red]")
            return
    
    # Check for API key
    from dotenv import load_dotenv
    load_dotenv()
    
    if not os.getenv("OPENAI_API_KEY"):
        console.print("[red]✗ OPENAI_API_KEY not set in .env file[/red]")
        console.print("[yellow]Please add your OpenAI API key to the .env file[/yellow]")
        return
    
    # Initialize assistant
    console.print("[cyan]Initializing assistant...[/cyan]")
    
    try:
        assistant = AIPersonalAssistant()
        console.print("[green]✓ Assistant ready![/green]\n")
    except Exception as e:
        console.print(f"[red]✗ Error initializing assistant: {e}[/red]")
        return
    
    # Show quick start
    console.print("[dim]Type 'help' for commands, or just start chatting![/dim]\n")
    
    # Setup prompt session with history
    history_file = Path("data/prompt_history.txt")
    history_file.parent.mkdir(parents=True, exist_ok=True)
    session = PromptSession(history=FileHistory(str(history_file)))
    
    # Main loop
    while True:
        try:
            # Get user input
            user_input = session.prompt("\n💬 You: ").strip()
            
            if not user_input:
                continue
            
            # Handle commands
            if user_input.lower() in ['quit', 'exit', 'q']:
                console.print("[cyan]👋 Goodbye![/cyan]")
                break
            
            elif user_input.lower() == 'help':
                print_help()
                continue
            
            elif user_input.lower() == 'clear':
                assistant.clear_conversation()
                console.print("[green]✓ Conversation cleared[/green]")
                continue
            
            elif user_input.lower() == 'history':
                history = assistant.get_conversation_history()
                console.print(Panel(
                    str(history),
                    title="Conversation History",
                    border_style="blue"
                ))
                continue
            
            elif user_input.lower() == 'memory':
                memory_summary = assistant.memory.summarize_memory()
                console.print(Panel(
                    memory_summary,
                    title="Memory Summary",
                    border_style="magenta"
                ))
                continue
            
            # Process with assistant
            console.print("[dim]Thinking...[/dim]")
            response = assistant.chat(user_input)
            
            # Display response
            display_response(response)
            
        except KeyboardInterrupt:
            console.print("\n[yellow]Use 'quit' or 'exit' to leave[/yellow]")
            continue
        
        except Exception as e:
            console.print(f"[red]✗ Error: {e}[/red]")
            continue


if __name__ == "__main__":
    main()
