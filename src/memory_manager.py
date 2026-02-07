"""
Memory Manager - Handles persistent memory and context for the AI assistant
"""
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from pathlib import Path


class MemoryManager:
    """Manages long-term memory and context for the assistant"""
    
    def __init__(self, memory_file: str = "data/memory.json"):
        self.memory_file = Path(memory_file)
        self.memory_file.parent.mkdir(parents=True, exist_ok=True)
        self.memory = self._load_memory()
        
    def _load_memory(self) -> Dict[str, Any]:
        """Load memory from disk"""
        if self.memory_file.exists():
            with open(self.memory_file, 'r') as f:
                return json.load(f)
        return self._create_default_memory()
    
    def _create_default_memory(self) -> Dict[str, Any]:
        """Create default memory structure"""
        return {
            "user_profile": {
                "name": "User",
                "email": "user@example.com",
                "preferences": {},
                "work_style": {}
            },
            "frequent_contacts": {},
            "ongoing_projects": [],
            "goals": [],
            "preferences": {
                "communication_style": "professional",
                "meeting_preferences": {},
                "task_preferences": {}
            },
            "learned_patterns": {
                "scheduling": [],
                "email_patterns": [],
                "common_phrases": []
            },
            "context_history": [],
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat()
        }
    
    def save_memory(self):
        """Persist memory to disk"""
        self.memory["last_updated"] = datetime.now().isoformat()
        with open(self.memory_file, 'w') as f:
            json.dump(self.memory, f, indent=2)
    
    def add_context(self, context_type: str, data: Dict[str, Any]):
        """Add a new context item to memory"""
        context_item = {
            "type": context_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        self.memory["context_history"].append(context_item)
        
        # Keep only recent context (last 50 items)
        if len(self.memory["context_history"]) > 50:
            self.memory["context_history"] = self.memory["context_history"][-50:]
        
        self.save_memory()
    
    def update_user_profile(self, key: str, value: Any):
        """Update user profile information"""
        self.memory["user_profile"][key] = value
        self.save_memory()
    
    def add_frequent_contact(self, email: str, name: str, context: str = ""):
        """Track frequently contacted people"""
        if email not in self.memory["frequent_contacts"]:
            self.memory["frequent_contacts"][email] = {
                "name": name,
                "contact_count": 0,
                "last_contacted": None,
                "context": context
            }
        
        self.memory["frequent_contacts"][email]["contact_count"] += 1
        self.memory["frequent_contacts"][email]["last_contacted"] = datetime.now().isoformat()
        self.save_memory()
    
    def add_project(self, project_name: str, description: str, status: str = "active"):
        """Track ongoing projects"""
        project = {
            "name": project_name,
            "description": description,
            "status": status,
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "tasks": [],
            "meetings": []
        }
        self.memory["ongoing_projects"].append(project)
        self.save_memory()
    
    def update_project(self, project_name: str, updates: Dict[str, Any]):
        """Update project information"""
        for project in self.memory["ongoing_projects"]:
            if project["name"] == project_name:
                project.update(updates)
                project["last_updated"] = datetime.now().isoformat()
                break
        self.save_memory()
    
    def add_goal(self, goal: str, deadline: Optional[str] = None, priority: str = "medium"):
        """Add a personal or professional goal"""
        goal_item = {
            "goal": goal,
            "deadline": deadline,
            "priority": priority,
            "created_at": datetime.now().isoformat(),
            "status": "active"
        }
        self.memory["goals"].append(goal_item)
        self.save_memory()
    
    def learn_pattern(self, pattern_type: str, pattern_data: Dict[str, Any]):
        """Learn and store behavioral patterns"""
        if pattern_type not in self.memory["learned_patterns"]:
            self.memory["learned_patterns"][pattern_type] = []
        
        self.memory["learned_patterns"][pattern_type].append({
            "data": pattern_data,
            "timestamp": datetime.now().isoformat()
        })
        self.save_memory()
    
    def get_relevant_context(self, query: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Retrieve relevant context based on query"""
        # Simple relevance: return recent context
        # In production, use embeddings for semantic search
        return self.memory["context_history"][-limit:]
    
    def get_frequent_contacts(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Get most frequently contacted people"""
        contacts = list(self.memory["frequent_contacts"].items())
        contacts.sort(key=lambda x: x[1]["contact_count"], reverse=True)
        return [{"email": email, **data} for email, data in contacts[:limit]]
    
    def get_active_projects(self) -> List[Dict[str, Any]]:
        """Get all active projects"""
        return [p for p in self.memory["ongoing_projects"] if p["status"] == "active"]
    
    def get_goals(self, status: str = "active") -> List[Dict[str, Any]]:
        """Get goals by status"""
        return [g for g in self.memory["goals"] if g["status"] == status]
    
    def get_user_preferences(self) -> Dict[str, Any]:
        """Get user preferences"""
        return self.memory["preferences"]
    
    def summarize_memory(self) -> str:
        """Generate a summary of current memory state"""
        active_projects = len(self.get_active_projects())
        active_goals = len(self.get_goals("active"))
        frequent_contacts = len(self.get_frequent_contacts(5))
        
        summary = f"""
Memory Summary:
- Active Projects: {active_projects}
- Active Goals: {active_goals}
- Frequent Contacts: {frequent_contacts}
- Communication Style: {self.memory['preferences'].get('communication_style', 'Not set')}
- Total Context Items: {len(self.memory['context_history'])}
"""
        return summary.strip()
    
    def cleanup_old_context(self, days: int = 90):
        """Remove context older than specified days"""
        cutoff_date = datetime.now() - timedelta(days=days)
        self.memory["context_history"] = [
            item for item in self.memory["context_history"]
            if datetime.fromisoformat(item["timestamp"]) > cutoff_date
        ]
        self.save_memory()
