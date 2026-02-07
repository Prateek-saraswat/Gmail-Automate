"""
Email MCP Server (Gmail, multi-user)
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
import base64
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from mcp.server.fastmcp import FastMCP

from src.db import tokens_collection

mcp = FastMCP("Email", json_response=True)


def _get_credentials_for_user(user_id: str, scopes: List[str]) -> Credentials:
    doc = tokens_collection().find_one({"_id": user_id, "provider": "google"})
    if not doc:
        raise ValueError("No Google credentials found for this user. Please login.")

    data = doc.get("credentials", {})
    creds = Credentials(
        token=data.get("token"),
        refresh_token=data.get("refresh_token"),
        token_uri=data.get("token_uri"),
        client_id=data.get("client_id"),
        client_secret=data.get("client_secret"),
        scopes=data.get("scopes") or scopes
    )

    if creds.expired and creds.refresh_token:
        creds.refresh(Request())
        tokens_collection().update_one(
            {"_id": user_id, "provider": "google"},
            {"$set": {
                "credentials.token": creds.token,
                "credentials.refresh_token": creds.refresh_token,
                "credentials.expiry": creds.expiry.isoformat() if creds.expiry else None,
                "updated_at": datetime.now().isoformat()
            }}
        )

    return creds


def _gmail_service(user_id: str):
    scopes = [
        "https://www.googleapis.com/auth/gmail.modify",
        "https://www.googleapis.com/auth/gmail.send",
        "https://www.googleapis.com/auth/gmail.compose",
        "openid",
        "email",
        "profile"
    ]
    creds = _get_credentials_for_user(user_id, scopes)
    return build("gmail", "v1", credentials=creds)


def _build_message(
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


def _build_message_with_attachments(
    to: List[str],
    subject: str,
    body: str,
    attachments: List[Dict[str, str]],
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None
) -> str:
    msg = MIMEMultipart()
    msg["to"] = ", ".join(to)
    msg["subject"] = subject
    if cc:
        msg["cc"] = ", ".join(cc)
    if bcc:
        msg["bcc"] = ", ".join(bcc)

    msg.attach(MIMEText(body))

    for att in attachments:
        part = MIMEBase("application", "octet-stream")
        content = base64.b64decode(att["content_base64"])
        part.set_payload(content)
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", f'attachment; filename="{att["filename"]}"')
        if att.get("mime_type"):
            part.add_header("Content-Type", att["mime_type"])
        msg.attach(part)

    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode("utf-8")
    return raw


@mcp.tool()
def draft_email(
    user_id: str,
    to: List[str],
    subject: str,
    body: str,
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None
) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    raw = _build_message(to, subject, body, cc, bcc)
    draft = service.users().drafts().create(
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


@mcp.tool()
def draft_email_with_attachments(
    user_id: str,
    to: List[str],
    subject: str,
    body: str,
    attachments: List[Dict[str, str]],
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None
) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    raw = _build_message_with_attachments(to, subject, body, attachments, cc, bcc)
    draft = service.users().drafts().create(
        userId="me",
        body={"message": {"raw": raw}}
    ).execute()
    return {
        "success": True,
        "email": {
            "id": draft.get("id"),
            "to": to,
            "subject": subject,
            "body": body,
            "status": "draft"
        },
        "message": "Draft created with attachments"
    }


@mcp.tool()
def send_email(user_id: str, email_id: str) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    try:
        result = service.users().drafts().send(
            userId="me",
            body={"id": email_id}
        ).execute()
        return {"success": True, "email": result.get("message", {}), "message": "Email sent"}
    except HttpError as e:
        return {"success": False, "message": f"Failed to send email: {e}"}


@mcp.tool()
def send_email_direct(
    user_id: str,
    to: List[str],
    subject: str,
    body: str,
    cc: Optional[List[str]] = None,
    bcc: Optional[List[str]] = None
) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    try:
        raw = _build_message(to, subject, body, cc, bcc)
        result = service.users().messages().send(
            userId="me",
            body={"raw": raw}
        ).execute()
        return {"success": True, "email": result, "message": "Email sent"}
    except HttpError as e:
        return {"success": False, "message": f"Failed to send email: {e}"}


@mcp.tool()
def search_emails(
    user_id: str,
    query: str = "",
    sender: Optional[str] = None,
    subject: Optional[str] = None,
    after_date: Optional[str] = None,
    before_date: Optional[str] = None,
    status: Optional[str] = None
) -> List[Dict[str, Any]]:
    service = _gmail_service(user_id)
    q_parts = []
    if query:
        q_parts.append(query)
    if sender:
        q_parts.append(f"from:{sender}")
    if subject:
        q_parts.append(f"subject:{subject}")
    if after_date:
        q_parts.append(f"after:{after_date}")
    if before_date:
        q_parts.append(f"before:{before_date}")
    if status == "draft":
        q_parts.append("in:draft")

    q = " ".join(q_parts).strip()
    response = service.users().messages().list(
        userId="me",
        q=q or None,
        maxResults=20
    ).execute()

    messages = response.get("messages", [])
    results = []
    for m in messages:
        msg = service.users().messages().get(
            userId="me",
            id=m["id"],
            format="metadata",
            metadataHeaders=["Subject", "From", "To", "Cc", "Bcc", "Date"]
        ).execute()
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        results.append({
            "id": msg.get("id"),
            "thread_id": msg.get("threadId"),
            "to": headers.get("to", ""),
            "from": headers.get("from", ""),
            "cc": headers.get("cc", ""),
            "bcc": headers.get("bcc", ""),
            "subject": headers.get("subject", ""),
            "snippet": msg.get("snippet", ""),
            "status": "sent"
        })
    return results


@mcp.tool()
def get_email(user_id: str, email_id: str) -> Optional[Dict[str, Any]]:
    service = _gmail_service(user_id)
    try:
        msg = service.users().messages().get(
            userId="me",
            id=email_id,
            format="full"
        ).execute()
        return msg
    except HttpError:
        return None


@mcp.tool()
def delete_email(user_id: str, email_id: str) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    try:
        # try draft delete first
        service.users().drafts().delete(userId="me", id=email_id).execute()
        return {"success": True, "message": "Draft deleted"}
    except HttpError:
        try:
            service.users().messages().trash(userId="me", id=email_id).execute()
            return {"success": True, "message": "Email moved to trash"}
        except HttpError as e:
            return {"success": False, "message": f"Delete failed: {e}"}


@mcp.tool()
def update_email(user_id: str, email_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    try:
        to = updates.get("to") or []
        subject = updates.get("subject") or ""
        body = updates.get("body") or ""
        cc = updates.get("cc")
        bcc = updates.get("bcc")
        raw = _build_message(to, subject, body, cc, bcc)
        updated = service.users().drafts().update(
            userId="me",
            id=email_id,
            body={"message": {"raw": raw}}
        ).execute()
        return {"success": True, "email": {"id": updated.get("id")}, "message": "Email updated"}
    except HttpError as e:
        return {"success": False, "message": f"Update failed: {e}"}


@mcp.tool()
def get_inbox(user_id: str, limit: int = 20, page_token: Optional[str] = None) -> Dict[str, Any]:
    service = _gmail_service(user_id)
    response = service.users().messages().list(
        userId="me",
        labelIds=["INBOX"],
        maxResults=limit,
        pageToken=page_token
    ).execute()
    messages = response.get("messages", [])
    results = []
    for m in messages:
        msg = service.users().messages().get(
            userId="me",
            id=m["id"],
            format="metadata",
            metadataHeaders=["Subject", "From", "To", "Cc", "Bcc", "Date"]
        ).execute()
        headers = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
        results.append({
            "id": msg.get("id"),
            "thread_id": msg.get("threadId"),
            "to": headers.get("to", ""),
            "from": headers.get("from", ""),
            "subject": headers.get("subject", ""),
            "snippet": msg.get("snippet", "")
        })
    return {
        "messages": results,
        "next_page_token": response.get("nextPageToken")
    }


@mcp.tool()
def get_drafts(user_id: str) -> List[Dict[str, Any]]:
    service = _gmail_service(user_id)
    response = service.users().drafts().list(userId="me", maxResults=20).execute()
    drafts = response.get("drafts", [])
    results = []
    for d in drafts:
        draft = service.users().drafts().get(userId="me", id=d["id"], format="metadata").execute()
        message = draft.get("message", {})
        results.append({
            "id": draft.get("id"),
            "message_id": message.get("id"),
            "snippet": message.get("snippet", ""),
            "status": "draft"
        })
    return results


if __name__ == "__main__":
    mcp.run(transport="stdio")
