"""
Email Tools - Email management functionality
"""
import base64
import json
import os
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from email.mime.text import MIMEText
from email import message_from_bytes

from dateutil import parser as dt_parser
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from .google_auth import get_google_credentials


class EmailTools:
    """Tools for email management"""
    
    def __init__(self, data_path: str = "data/email_data.json"):
        self.use_mock = os.getenv("USE_MOCK_DATA", "true").lower() == "true"
        self.data_path = Path(data_path)
        self.data_path.parent.mkdir(parents=True, exist_ok=True)
        self.emails = []
        self.service = None

        if self.use_mock:
            self.emails = self._load_emails()
        else:
            self.service = self._init_gmail_service()

    def _init_gmail_service(self):
        credentials_path = os.getenv("GOOGLE_GMAIL_CREDENTIALS_PATH")
        if not credentials_path:
            raise ValueError("GOOGLE_GMAIL_CREDENTIALS_PATH not set in environment variables")

        token_path = os.getenv("GOOGLE_GMAIL_TOKEN_PATH") or os.getenv("GOOGLE_TOKEN_PATH", "data/gmail_token.json")
        scopes = [
            "https://www.googleapis.com/auth/gmail.modify",
            "https://www.googleapis.com/auth/gmail.send",
            "https://www.googleapis.com/auth/gmail.compose"
        ]
        creds = get_google_credentials(credentials_path, token_path, scopes)
        return build("gmail", "v1", credentials=creds)

    def _build_message(
        self,
        to: List[str],
        subject: str,
        body: str,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None
    ) -> str:
        msg = MIMEText(body)
        msg["to"] = ", ".join(to)
        msg["subject"] = subject
        if cc:
            msg["cc"] = ", ".join(cc)
        if bcc:
            msg["bcc"] = ", ".join(bcc)

        raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
        return raw

    def _headers_to_dict(self, headers: List[Dict[str, str]]) -> Dict[str, str]:
        return {h["name"].lower(): h["value"] for h in headers}

    def _message_to_email_dict(self, message: Dict[str, Any]) -> Dict[str, Any]:
        headers = self._headers_to_dict(message.get("payload", {}).get("headers", []))
        internal_date = message.get("internalDate")
        created_at = None
        if internal_date:
            created_at = datetime.fromtimestamp(int(internal_date) / 1000).isoformat()

        return {
            "id": message.get("id"),
            "thread_id": message.get("threadId"),
            "to": headers.get("to", ""),
            "from": headers.get("from", ""),
            "cc": headers.get("cc", ""),
            "bcc": headers.get("bcc", ""),
            "subject": headers.get("subject", ""),
            "snippet": message.get("snippet", ""),
            "created_at": created_at,
            "status": "sent"
        }

    def _get_draft_message(self, draft_id: str) -> Dict[str, Any]:
        draft = self.service.users().drafts().get(userId="me", id=draft_id, format="raw").execute()
        raw_data = draft["message"]["raw"]
        msg_bytes = base64.urlsafe_b64decode(raw_data.encode("utf-8"))
        email_msg = message_from_bytes(msg_bytes)

        body = ""
        if email_msg.is_multipart():
            for part in email_msg.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode(part.get_content_charset() or "utf-8", errors="ignore")
                    break
        else:
            body = email_msg.get_payload(decode=True).decode(email_msg.get_content_charset() or "utf-8", errors="ignore")

        return {
            "to": email_msg.get("to", ""),
            "cc": email_msg.get("cc", ""),
            "bcc": email_msg.get("bcc", ""),
            "subject": email_msg.get("subject", ""),
            "body": body
        }
    
    def _load_emails(self) -> List[Dict[str, Any]]:
        """Load emails from storage"""
        if self.data_path.exists():
            with open(self.data_path, 'r') as f:
                return json.load(f)
        return []
    
    def _save_emails(self):
        """Save emails to storage"""
        with open(self.data_path, 'w') as f:
            json.dump(self.emails, f, indent=2)
    
    def draft_email(
        self,
        to: List[str],
        subject: str,
        body: str,
        cc: Optional[List[str]] = None,
        bcc: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create an email draft"""
        if not self.use_mock:
            raw = self._build_message(to, subject, body, cc, bcc)
            draft = self.service.users().drafts().create(
                userId="me",
                body={"message": {"raw": raw}}
            ).execute()

            return {
                "success": True,
                "email": {
                    "id": draft.get("id"),
                    "to": to,
                    "cc": cc or [],
                    "bcc": bcc or [],
                    "subject": subject,
                    "body": body,
                    "status": "draft",
                    "created_at": datetime.now().isoformat()
                },
                "message": f"Email draft created: '{subject}'"
            }

        email = {
            "id": f"email_{len(self.emails) + 1}",
            "to": to,
            "cc": cc or [],
            "bcc": bcc or [],
            "subject": subject,
            "body": body,
            "status": "draft",
            "created_at": datetime.now().isoformat(),
            "sent_at": None
        }
        
        self.emails.append(email)
        self._save_emails()
        
        return {
            "success": True,
            "email": email,
            "message": f"Email draft created: '{subject}'"
        }
    
    def send_email(self, email_id: str) -> Dict[str, Any]:
        """Send a drafted email"""
        if not self.use_mock:
            try:
                result = self.service.users().drafts().send(
                    userId="me",
                    body={"id": email_id}
                ).execute()
                return {
                    "success": True,
                    "email": result.get("message", {}),
                    "message": "Email sent"
                }
            except HttpError as e:
                return {
                    "success": False,
                    "message": f"Failed to send email: {e}"
                }

        for email in self.emails:
            if email["id"] == email_id:
                if email["status"] == "sent":
                    return {
                        "success": False,
                        "message": "Email already sent"
                    }
                
                email["status"] = "sent"
                email["sent_at"] = datetime.now().isoformat()
                self._save_emails()
                
                return {
                    "success": True,
                    "email": email,
                    "message": f"Email sent to {', '.join(email['to'])}"
                }
        
        return {
            "success": False,
            "message": f"Email with ID '{email_id}' not found"
        }
    
    def search_emails(
        self,
        query: str = "",
        sender: Optional[str] = None,
        subject: Optional[str] = None,
        after_date: Optional[str] = None,
        before_date: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Search emails with various filters"""
        if not self.use_mock:
            q_parts = []
            if query:
                q_parts.append(query)
            if sender:
                q_parts.append(f"from:{sender}")
            if subject:
                q_parts.append(f"subject:{subject}")
            if after_date:
                after_dt = dt_parser.isoparse(after_date)
                q_parts.append(f"after:{after_dt.strftime('%Y/%m/%d')}")
            if before_date:
                before_dt = dt_parser.isoparse(before_date)
                q_parts.append(f"before:{before_dt.strftime('%Y/%m/%d')}")
            if status == "draft":
                q_parts.append("in:draft")

            q = " ".join(q_parts).strip()
            response = self.service.users().messages().list(
                userId="me",
                q=q or None,
                maxResults=20
            ).execute()

            messages = response.get("messages", [])
            results = []
            for m in messages:
                msg = self.service.users().messages().get(
                    userId="me",
                    id=m["id"],
                    format="metadata",
                    metadataHeaders=["Subject", "From", "To", "Cc", "Bcc", "Date"]
                ).execute()
                results.append(self._message_to_email_dict(msg))
            return results

        results = self.emails
        
        if query:
            query_lower = query.lower()
            results = [
                e for e in results
                if query_lower in e["subject"].lower() or query_lower in e["body"].lower()
            ]
        
        if sender:
            results = [
                e for e in results
                if sender in e.get("from", "")
            ]
        
        if subject:
            subject_lower = subject.lower()
            results = [
                e for e in results
                if subject_lower in e["subject"].lower()
            ]
        
        if after_date:
            after_dt = datetime.fromisoformat(after_date)
            results = [
                e for e in results
                if datetime.fromisoformat(e["created_at"]) >= after_dt
            ]
        
        if before_date:
            before_dt = datetime.fromisoformat(before_date)
            results = [
                e for e in results
                if datetime.fromisoformat(e["created_at"]) <= before_dt
            ]
        
        if status:
            results = [e for e in results if e["status"] == status]
        
        # Sort by date, newest first
        results.sort(key=lambda x: x["created_at"], reverse=True)
        
        return results
    
    def get_email(self, email_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific email by ID"""
        if not self.use_mock:
            try:
                msg = self.service.users().messages().get(
                    userId="me",
                    id=email_id,
                    format="metadata",
                    metadataHeaders=["Subject", "From", "To", "Cc", "Bcc", "Date"]
                ).execute()
                return self._message_to_email_dict(msg)
            except HttpError:
                return None

        for email in self.emails:
            if email["id"] == email_id:
                return email
        return None
    
    def delete_email(self, email_id: str) -> Dict[str, Any]:
        """Delete an email"""
        if not self.use_mock:
            try:
                # Try deleting as draft first
                self.service.users().drafts().delete(userId="me", id=email_id).execute()
                return {"success": True, "message": "Draft deleted"}
            except HttpError:
                try:
                    self.service.users().messages().trash(userId="me", id=email_id).execute()
                    return {"success": True, "message": "Email moved to trash"}
                except HttpError as e:
                    return {"success": False, "message": f"Delete failed: {e}"}

        for i, email in enumerate(self.emails):
            if email["id"] == email_id:
                deleted_email = self.emails.pop(i)
                self._save_emails()
                return {
                    "success": True,
                    "message": f"Email '{deleted_email['subject']}' deleted"
                }
        
        return {
            "success": False,
            "message": f"Email with ID '{email_id}' not found"
        }
    
    def update_email(self, email_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update an email draft"""
        if not self.use_mock:
            try:
                existing = self._get_draft_message(email_id)
                to = updates.get("to") or existing.get("to", "")
                cc = updates.get("cc") or existing.get("cc", "")
                bcc = updates.get("bcc") or existing.get("bcc", "")
                subject = updates.get("subject") or existing.get("subject", "")
                body = updates.get("body") or existing.get("body", "")

                if isinstance(to, str):
                    to_list = [t.strip() for t in to.split(",") if t.strip()]
                else:
                    to_list = to

                cc_list = [c.strip() for c in cc.split(",")] if isinstance(cc, str) else cc
                bcc_list = [b.strip() for b in bcc.split(",")] if isinstance(bcc, str) else bcc

                raw = self._build_message(to_list, subject, body, cc_list, bcc_list)
                updated = self.service.users().drafts().update(
                    userId="me",
                    id=email_id,
                    body={"message": {"raw": raw}}
                ).execute()

                return {
                    "success": True,
                    "email": {"id": updated.get("id"), "subject": subject},
                    "message": "Email updated successfully"
                }
            except HttpError as e:
                return {"success": False, "message": f"Update failed: {e}"}

        for email in self.emails:
            if email["id"] == email_id:
                if email["status"] == "sent":
                    return {
                        "success": False,
                        "message": "Cannot update sent email"
                    }
                
                email.update(updates)
                self._save_emails()
                
                return {
                    "success": True,
                    "email": email,
                    "message": "Email updated successfully"
                }
        
        return {
            "success": False,
            "message": f"Email with ID '{email_id}' not found"
        }
    
    def get_inbox(self, limit: int = 20) -> List[Dict[str, Any]]:
        """Get recent emails (simulated inbox)"""
        if not self.use_mock:
            response = self.service.users().messages().list(
                userId="me",
                labelIds=["INBOX"],
                maxResults=limit
            ).execute()
            messages = response.get("messages", [])
            results = []
            for m in messages:
                msg = self.service.users().messages().get(
                    userId="me",
                    id=m["id"],
                    format="metadata",
                    metadataHeaders=["Subject", "From", "To", "Cc", "Bcc", "Date"]
                ).execute()
                results.append(self._message_to_email_dict(msg))
            return results

        inbox = [e for e in self.emails if e["status"] == "sent"]
        inbox.sort(key=lambda x: x["created_at"], reverse=True)
        return inbox[:limit]
    
    def get_drafts(self) -> List[Dict[str, Any]]:
        """Get all draft emails"""
        if not self.use_mock:
            response = self.service.users().drafts().list(userId="me", maxResults=20).execute()
            drafts = response.get("drafts", [])
            results = []
            for d in drafts:
                draft = self.service.users().drafts().get(userId="me", id=d["id"], format="metadata").execute()
                message = draft.get("message", {})
                results.append({
                    "id": draft.get("id"),
                    "message_id": message.get("id"),
                    "snippet": message.get("snippet", ""),
                    "status": "draft"
                })
            return results

        drafts = [e for e in self.emails if e["status"] == "draft"]
        drafts.sort(key=lambda x: x["created_at"], reverse=True)
        return drafts


def register_email_tools(registry):
    """Register all email tools with the registry"""
    email = EmailTools()
    
    registry.register_tool(
        name="draft_email",
        func=email.draft_email,
        description="Create a new email draft",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "to": {"type": "array", "items": {"type": "string"}, "description": "Recipient email addresses"},
                "subject": {"type": "string", "description": "Email subject"},
                "body": {"type": "string", "description": "Email body"},
                "cc": {"type": "array", "items": {"type": "string"}, "description": "CC recipients"},
                "bcc": {"type": "array", "items": {"type": "string"}, "description": "BCC recipients"}
            },
            "required": ["to", "subject", "body"]
        }
    )
    
    registry.register_tool(
        name="send_email",
        func=email.send_email,
        description="Send a drafted email",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "email_id": {"type": "string", "description": "ID of the email to send"}
            },
            "required": ["email_id"]
        }
    )
    
    registry.register_tool(
        name="search_emails",
        func=email.search_emails,
        description="Search emails with various filters",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "sender": {"type": "string", "description": "Filter by sender"},
                "subject": {"type": "string", "description": "Filter by subject"},
                "after_date": {"type": "string", "description": "Filter emails after date"},
                "before_date": {"type": "string", "description": "Filter emails before date"},
                "status": {"type": "string", "description": "Filter by status (draft/sent)"}
            }
        }
    )
    
    registry.register_tool(
        name="get_email",
        func=email.get_email,
        description="Get a specific email by ID",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "email_id": {"type": "string", "description": "Email ID"}
            },
            "required": ["email_id"]
        }
    )
    
    registry.register_tool(
        name="delete_email",
        func=email.delete_email,
        description="Delete an email",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "email_id": {"type": "string", "description": "Email ID to delete"}
            },
            "required": ["email_id"]
        }
    )
    
    registry.register_tool(
        name="update_email",
        func=email.update_email,
        description="Update an email draft",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "email_id": {"type": "string", "description": "Email ID"},
                "updates": {"type": "object", "description": "Fields to update"}
            },
            "required": ["email_id", "updates"]
        }
    )
    
    registry.register_tool(
        name="get_inbox",
        func=email.get_inbox,
        description="Get recent emails from inbox",
        category="email",
        parameters={
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "description": "Number of emails to retrieve"}
            }
        }
    )
    
    registry.register_tool(
        name="get_drafts",
        func=email.get_drafts,
        description="Get all draft emails",
        category="email",
        parameters={
            "type": "object",
            "properties": {},
            "additionalProperties": False
        }
    )
