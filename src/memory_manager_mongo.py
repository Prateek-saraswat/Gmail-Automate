"""
Mongo-backed memory manager for multi-user sessions.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional

from src.db import memory_collection


class MongoMemoryManager:
    def __init__(self, user_id: str):
        self.user_id = user_id
        self.collection = memory_collection()
        self.memory = self._load_memory()

    def _create_default_memory(self) -> Dict[str, Any]:
        return {
            "user_profile": {
                "name": "User",
                "email": self.user_id,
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

    def _load_memory(self) -> Dict[str, Any]:
        doc = self.collection.find_one({"_id": self.user_id})
        if doc and "memory" in doc:
            return doc["memory"]
        memory = self._create_default_memory()
        self.collection.update_one(
            {"_id": self.user_id},
            {"$set": {"memory": memory, "updated_at": datetime.now().isoformat()}},
            upsert=True
        )
        return memory

    def save_memory(self):
        self.memory["last_updated"] = datetime.now().isoformat()
        self.collection.update_one(
            {"_id": self.user_id},
            {"$set": {"memory": self.memory, "updated_at": datetime.now().isoformat()}},
            upsert=True
        )

    def add_context(self, context_type: str, data: Dict[str, Any]):
        context_item = {
            "type": context_type,
            "data": data,
            "timestamp": datetime.now().isoformat()
        }
        self.memory["context_history"].append(context_item)

        if len(self.memory["context_history"]) > 50:
            self.memory["context_history"] = self.memory["context_history"][-50:]

        self.save_memory()

    def update_user_profile(self, key: str, value: Any):
        self.memory["user_profile"][key] = value
        self.save_memory()

    def add_frequent_contact(self, email: str, name: str, context: str = ""):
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

    def get_active_projects(self) -> List[Dict[str, Any]]:
        return [p for p in self.memory["ongoing_projects"] if p["status"] == "active"]

    def get_goals(self, status: str = "active") -> List[Dict[str, Any]]:
        return [g for g in self.memory["goals"] if g["status"] == status]

    def get_frequent_contacts(self, limit: int = 10) -> List[Dict[str, Any]]:
        contacts = list(self.memory["frequent_contacts"].items())
        contacts.sort(key=lambda x: x[1]["contact_count"], reverse=True)
        return [{"email": email, **data} for email, data in contacts[:limit]]

    def summarize_memory(self) -> str:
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
        cutoff_date = datetime.now() - timedelta(days=days)
        self.memory["context_history"] = [
            item for item in self.memory["context_history"]
            if datetime.fromisoformat(item["timestamp"]) > cutoff_date
        ]
        self.save_memory()
