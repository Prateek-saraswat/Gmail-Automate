"""
FastAPI web app with Google OAuth and Gmail tools.
"""
import json
import os
import warnings
from datetime import datetime
from typing import Dict, Any

from fastapi import FastAPI, Request, HTTPException, UploadFile, File, Form
import base64
from fastapi.responses import HTMLResponse, RedirectResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from fastapi.middleware.cors import CORSMiddleware
from google_auth_oauthlib.flow import Flow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request as GoogleRequest
from dotenv import load_dotenv
import yaml
import re
from openai import OpenAI

from src.assistant import AIPersonalAssistant
from src.mcp_client import MCPClientManager
from src.db import users_collection, tokens_collection


load_dotenv()
app = FastAPI()
frontend_url = os.getenv("FRONTEND_URL", "http://localhost:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[frontend_url],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
secret_key = os.getenv("SESSION_SECRET_KEY", "change_me")
app.add_middleware(SessionMiddleware, secret_key=secret_key)


GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/gmail.modify",
    "https://www.googleapis.com/auth/gmail.send",
    "https://www.googleapis.com/auth/gmail.compose",
    "https://www.googleapis.com/auth/calendar",
    "openid",
    "email",
    "profile"
]


def _get_flow(state: str = None) -> Flow:
    client_secrets = os.getenv("GOOGLE_OAUTH_CLIENT_SECRETS", "./credential.json")
    redirect_uri = os.getenv("GOOGLE_OAUTH_REDIRECT_URI", "http://localhost:8000/auth/google/callback")
    flow = Flow.from_client_secrets_file(
        client_secrets,
        scopes=GOOGLE_SCOPES,
        state=state,
        redirect_uri=redirect_uri
    )
    return flow


def _get_user_info(credentials) -> Dict[str, Any]:
    oauth2 = build("oauth2", "v2", credentials=credentials)
    info = oauth2.userinfo().get().execute()
    return info


def _load_model_config() -> Dict[str, Any]:
    with open("config/config.yaml", "r") as f:
        cfg = yaml.safe_load(f)
    return {
        "model": cfg["assistant"]["model"],
        "max_tokens": cfg["assistant"]["max_tokens"]
    }


def _extract_email_intent(message: str) -> Dict[str, Any]:
    email_matches = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", message)
    if not email_matches:
        return {}

    topic = ""
    lowered = message.lower()
    if "about" in lowered:
        topic = message.lower().split("about", 1)[1].strip()
    elif "regarding" in lowered:
        topic = message.lower().split("regarding", 1)[1].strip()

    subject = ""
    body = ""
    if "subject:" in lowered:
        subject = message.split("subject:", 1)[1].strip()
        if "body:" in subject:
            subject, body = subject.split("body:", 1)
            subject = subject.strip()
            body = body.strip()
    elif "body:" in lowered:
        body = message.split("body:", 1)[1].strip()

    return {"to": email_matches, "topic": topic, "subject": subject, "body": body}


def _generate_email_draft(to: list, topic: str, user_name: str) -> Dict[str, str]:
    cfg = _load_model_config()
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = (
        "You are an assistant drafting a professional email.\n"
        f"Recipient(s): {', '.join(to)}\n"
        f"Topic: {topic or 'No topic provided'}\n"
        f"Sender name: {user_name}\n\n"
        "Return ONLY valid JSON with keys: subject, body. No markdown, no code fences."
    )
    resp = client.chat.completions.create(
        model=cfg["model"],
        messages=[{"role": "user", "content": prompt}],
        max_tokens=cfg["max_tokens"]
    )
    content = resp.choices[0].message.content or "{}"
    try:
        data = json.loads(content)
    except Exception:
        # Try to salvage JSON substring
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end != -1 and end > start:
            try:
                data = json.loads(content[start:end + 1])
            except Exception:
                data = {"subject": "Draft", "body": content}
        else:
            data = {"subject": "Draft", "body": content}
    return {"subject": data.get("subject", "Draft"), "body": data.get("body", "")}


def _parse_gmail_query_nl(user_text: str) -> Dict[str, Any]:
    lowered = user_text.lower()
    email_match = re.findall(r"[\w\.-]+@[\w\.-]+\.\w+", user_text)
    # Simple deterministic fallbacks
    if "sent" in lowered and "to" in lowered and email_match:
        return {"gmail_query": f"in:sent to:{email_match[0]}", "limit": 1}
    if "from" in lowered and email_match:
        return {"gmail_query": f"from:{email_match[0]}", "limit": 1 if "last" in lowered or "recent" in lowered or "latest" in lowered else 20}

    cfg = _load_model_config()
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    prompt = (
        "You convert natural language into a Gmail search query.\n"
        "Return ONLY valid JSON with keys:\n"
        "gmail_query (string), limit (integer).\n"
        "Use Gmail operators like from:, to:, subject:, in:sent, after:, before:.\n"
        "If user asks for last/recent/latest, set limit=1.\n\n"
        f"User query: {user_text}"
    )
    resp = client.chat.completions.create(
        model=cfg["model"],
        messages=[{"role": "user", "content": prompt}],
        max_tokens=cfg["max_tokens"]
    )
    content = resp.choices[0].message.content or "{}"
    try:
        return json.loads(content)
    except Exception:
        return {"gmail_query": user_text, "limit": 20}


def _is_send_confirmation(message: str) -> bool:
    lowered = message.strip().lower()
    return lowered in {"yes", "yes send", "send", "send it", "ok send", "ok"}


def _looks_like_inbox_request(message: str) -> bool:
    lowered = message.strip().lower()
    return any(k in lowered for k in ["show inbox", "get inbox", "recent emails", "latest emails"])


def _extract_email_id(message: str) -> str:
    match = re.search(r"email id[:\s]+([A-Za-z0-9_\-]+)", message, re.IGNORECASE)
    return match.group(1) if match else ""


def _format_inbox(items: list) -> str:
    if isinstance(items, dict) and "result" in items:
        items = items["result"]
    if isinstance(items, str):
        return items
    lines = []
    for i, item in enumerate(items, 1):
        if not isinstance(item, dict):
            lines.append(f"{i}. {str(item)}")
            continue
        lines.append(f"{i}. {item.get('subject', '(no subject)')}")
        lines.append(f"   From: {item.get('from', '')}")
        lines.append(f"   Snippet: {item.get('snippet', '')}")
        lines.append(f"   Email ID: {item.get('id', '')}")
    return "\n".join(lines) if lines else "Inbox is empty."


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    user = request.session.get("user")
    if not user:
        html = """
        <html>
        <head><title>AI Assistant</title></head>
        <body>
            <h2>Login</h2>
            <a href="/auth/google/login">Login with Google</a>
        </body>
        </html>
        """
        return HTMLResponse(html)

    html = f"""
    <html>
    <head>
        <title>AI Assistant</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 24px; }}
            #chat {{ border: 1px solid #ddd; padding: 12px; height: 300px; overflow: auto; }}
            #input {{ width: 100%; height: 80px; }}
        </style>
    </head>
    <body>
        <h2>Logged in as: {user.get("email")}</h2>
        <div id="chat"></div>
        <textarea id="input" placeholder="Type your request..."></textarea><br/>
        <button onclick="sendMessage()">Send</button>
        <script>
            async function sendMessage() {{
                const text = document.getElementById('input').value;
                if (!text) return;
                const res = await fetch('/api/chat', {{
                    method: 'POST',
                    headers: {{ 'Content-Type': 'application/json' }},
                    body: JSON.stringify({{ message: text }})
                }});
                const data = await res.json();
                const chat = document.getElementById('chat');
                chat.innerHTML += '<div><b>You:</b> ' + text + '</div>';
                chat.innerHTML += '<div><b>Assistant:</b> ' + (data.response || data.error) + '</div>';
                document.getElementById('input').value = '';
            }}
        </script>
    </body>
    </html>
    """
    return HTMLResponse(html)


@app.get("/auth/google/login")
def google_login(request: Request):
    flow = _get_flow()
    auth_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent"
    )
    request.session["state"] = state
    return RedirectResponse(auth_url)


@app.get("/auth/google/callback")
def google_callback(request: Request, code: str = None, state: str = None):
    if not code:
        raise HTTPException(status_code=400, detail="Missing code")

    saved_state = request.session.get("state")
    flow = _get_flow(state=saved_state)
    os.environ.setdefault("OAUTHLIB_RELAX_TOKEN_SCOPE", "1")
    warnings.filterwarnings("ignore", category=Warning, message="Scope has changed*")
    flow.fetch_token(code=code)
    credentials = flow.credentials

    user_info = _get_user_info(credentials)
    email = user_info.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Unable to fetch user email")

    users_collection().update_one(
        {"_id": email},
        {"$set": {
            "email": email,
            "name": user_info.get("name"),
            "picture": user_info.get("picture"),
            "updated_at": datetime.now().isoformat()
        }},
        upsert=True
    )

    tokens_collection().update_one(
        {"_id": email, "provider": "google"},
        {"$set": {
            "provider": "google",
            "credentials": {
                "token": credentials.token,
                "refresh_token": credentials.refresh_token,
                "token_uri": credentials.token_uri,
                "client_id": credentials.client_id,
                "client_secret": credentials.client_secret,
                "scopes": credentials.scopes,
                "expiry": credentials.expiry.isoformat() if credentials.expiry else None
            },
            "updated_at": datetime.now().isoformat()
        }},
        upsert=True
    )

    request.session["user"] = {"email": email, "name": user_info.get("name")}
    return RedirectResponse(frontend_url)


@app.post("/api/chat")
async def chat(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    payload = await request.json()
    message = payload.get("message", "")
    if not message:
        raise HTTPException(status_code=400, detail="message required")

    mcp_manager = getattr(app.state, "mcp_manager", None)

    # Confirmation flow: send last drafted email
    if _is_send_confirmation(message) and (request.session.get("last_draft_id") or request.session.get("pending_email")):
        draft_id = request.session.get("last_draft_id")
        try:
            # If we don't have a draft_id, create draft from pending payload
            if not draft_id and request.session.get("pending_email"):
                pending = request.session.get("pending_email")
                if mcp_manager:
                    send_result = mcp_manager.call_tool("send_email_direct", {
                        "user_id": user.get("email"),
                        "to": pending["to"],
                        "subject": pending["subject"],
                        "body": pending["body"]
                    })
                    if (send_result or {}).get("success") is False:
                        return JSONResponse({"error": (send_result or {}).get("message", "Send failed")}, status_code=500)
                    request.session.pop("pending_email", None)
                    return JSONResponse({"response": "Email sent."})
                else:
                    assistant = AIPersonalAssistant(user_id=user.get("email"), user_profile=user)
                    tool_call = type("TC", (), {
                        "function": type("F", (), {"name": "draft_email", "arguments": json.dumps({
                            "to": pending["to"],
                            "subject": pending["subject"],
                            "body": pending["body"]
                        })}),
                        "id": "local"
                    })
                    assistant._execute_tool_calls([tool_call])

            if mcp_manager and draft_id:
                send_result = mcp_manager.call_tool("send_email", {
                    "user_id": user.get("email"),
                    "email_id": draft_id
                })
                if (send_result or {}).get("success") is False:
                    return JSONResponse({"error": (send_result or {}).get("message", "Send failed")}, status_code=500)
            elif not mcp_manager:
                return JSONResponse({"error": "MCP disabled; cannot send email."}, status_code=500)

            request.session.pop("last_draft_id", None)
            request.session.pop("pending_email", None)
            return JSONResponse({"response": "Email sent."})
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

    # Draft generation flow
    intent = _extract_email_intent(message)
    if intent.get("to"):
        topic = intent.get("topic", "")
        subject = intent.get("subject", "")
        body = intent.get("body", "")
        if subject and body:
            draft = {"subject": subject, "body": body}
        else:
            draft = _generate_email_draft(intent["to"], topic, user.get("name") or "User")
        try:
            if mcp_manager:
                result = mcp_manager.call_tool("draft_email", {
                    "user_id": user.get("email"),
                    "to": intent["to"],
                    "subject": draft["subject"],
                    "body": draft["body"]
                })
                draft_id = (result or {}).get("email", {}).get("id")
            else:
                assistant = AIPersonalAssistant(user_id=user.get("email"), user_profile=user)
                tool_call = type("TC", (), {
                    "function": type("F", (), {"name": "draft_email", "arguments": json.dumps({
                        "to": intent["to"],
                        "subject": draft["subject"],
                        "body": draft["body"]
                    })}),
                    "id": "local"
                })
                local_result = assistant._execute_tool_calls([tool_call])
                draft_id = None
            if draft_id:
                request.session["last_draft_id"] = draft_id
            request.session["pending_email"] = {
                "to": intent["to"],
                "subject": draft["subject"],
                "body": draft["body"]
            }
            preview = f"Subject: {draft['subject']}\n\n{draft['body']}\n\nSend this email?"
            return JSONResponse({"response": preview})
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

    # Inbox / fetch / delete intents
    if _looks_like_inbox_request(message):
        try:
            if mcp_manager:
                inbox = mcp_manager.call_tool("get_inbox", {
                    "user_id": user.get("email"),
                    "limit": 10
                })
                return JSONResponse({"response": _format_inbox(inbox or [])})
        except Exception as e:
            return JSONResponse({"error": str(e)}, status_code=500)

    if "delete email" in message.lower():
        email_id = _extract_email_id(message)
        if email_id and mcp_manager:
            try:
                result = mcp_manager.call_tool("delete_email", {
                    "user_id": user.get("email"),
                    "email_id": email_id
                })
                return JSONResponse({"response": (result or {}).get("message", "Deleted.")})
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)

    if "get email" in message.lower() or "fetch email" in message.lower():
        email_id = _extract_email_id(message)
        if email_id and mcp_manager:
            try:
                result = mcp_manager.call_tool("get_email", {
                    "user_id": user.get("email"),
                    "email_id": email_id
                })
                return JSONResponse({"response": json.dumps(result, indent=2)[:4000]})
            except Exception as e:
                return JSONResponse({"error": str(e)}, status_code=500)

    assistant = AIPersonalAssistant(
        user_id=user.get("email"),
        user_profile=user,
        mcp_manager=mcp_manager
    )
    try:
        response = assistant.chat(message)
        return JSONResponse({"response": response})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/inbox")
def inbox(request: Request, page_token: str = None, limit: int = 10):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    result = mcp_manager.call_tool("get_inbox", {
        "user_id": user.get("email"),
        "limit": limit,
        "page_token": page_token
    })
    return JSONResponse(result or {})


@app.get("/api/email/{email_id}")
def email_detail(request: Request, email_id: str):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    result = mcp_manager.call_tool("get_email", {
        "user_id": user.get("email"),
        "email_id": email_id
    })
    return JSONResponse(result or {})


@app.post("/api/draft")
async def draft_with_attachments(
    request: Request,
    to: str = Form(...),
    subject: str = Form(""),
    body: str = Form(""),
    files: list[UploadFile] = File(default_factory=list)
):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    attachments = []
    for f in files or []:
        content = await f.read()
        attachments.append({
            "filename": f.filename,
            "mime_type": f.content_type,
            "content_base64": base64.b64encode(content).decode("utf-8")
        })

    result = mcp_manager.call_tool("draft_email_with_attachments", {
        "user_id": user.get("email"),
        "to": [t.strip() for t in to.split(",") if t.strip()],
        "subject": subject,
        "body": body,
        "attachments": attachments
    })
    payload = (result or {}).get("result", result or {})
    draft_id = (payload or {}).get("email", {}).get("id")
    if not draft_id:
        raise HTTPException(status_code=500, detail="Draft creation failed (no draft_id)")
    if draft_id:
        request.session["last_draft_id"] = draft_id
        request.session["pending_email"] = {"to": to, "subject": subject, "body": body}
    return JSONResponse({"draft_id": draft_id, "preview": {"subject": subject, "body": body}})


@app.post("/api/quick_draft")
async def quick_draft(
    request: Request,
    to: str = Form(...),
    topic: str = Form(""),
    subject: str = Form(""),
    body: str = Form(""),
    files: list[UploadFile] = File(default_factory=list)
):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    if subject and body:
        draft = {"subject": subject, "body": body}
    else:
        draft = _generate_email_draft([to], topic, user.get("name") or "User")

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    attachments = []
    for f in files or []:
        content = await f.read()
        attachments.append({
            "filename": f.filename,
            "mime_type": f.content_type,
            "content_base64": base64.b64encode(content).decode("utf-8")
        })

    if attachments:
        result = mcp_manager.call_tool("draft_email_with_attachments", {
            "user_id": user.get("email"),
            "to": [to],
            "subject": draft["subject"],
            "body": draft["body"],
            "attachments": attachments
        })
    else:
        result = mcp_manager.call_tool("draft_email", {
            "user_id": user.get("email"),
            "to": [to],
            "subject": draft["subject"],
            "body": draft["body"]
        })
    payload = (result or {}).get("result", result or {})
    draft_id = (payload or {}).get("email", {}).get("id")
    if not draft_id:
        raise HTTPException(status_code=500, detail="Draft creation failed (no draft_id)")
    if draft_id:
        request.session["last_draft_id"] = draft_id
        request.session["pending_email"] = {"to": to, "subject": draft["subject"], "body": draft["body"]}
    return JSONResponse({"draft_id": draft_id, "preview": draft})


@app.post("/api/send_draft")
async def send_draft(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    payload = await request.json()
    draft_id = payload.get("draft_id") or request.session.get("last_draft_id")
    if not draft_id:
        raise HTTPException(status_code=400, detail="draft_id required")

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    result = mcp_manager.call_tool("send_email", {
        "user_id": user.get("email"),
        "email_id": draft_id
    })
    request.session.pop("last_draft_id", None)
    request.session.pop("pending_email", None)
    return JSONResponse(result or {"success": True, "message": "Email sent"})


@app.post("/api/gmail_query")
async def gmail_query(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    payload = await request.json()
    raw_query = payload.get("query", "")
    if not raw_query:
        raise HTTPException(status_code=400, detail="Provide a query.")

    parsed = _parse_gmail_query_nl(raw_query)
    gmail_query = parsed.get("gmail_query", raw_query)
    limit = parsed.get("limit", 20)

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    result = mcp_manager.call_tool("search_emails", {
        "user_id": user.get("email"),
        "query": gmail_query
    })
    payload = (result or {}).get("result", result or [])
    if isinstance(payload, list):
        payload = payload[:limit]
    return JSONResponse(payload)


@app.post("/api/discard_draft")
async def discard_draft(request: Request):
    user = request.session.get("user")
    if not user:
        raise HTTPException(status_code=401, detail="Not logged in")

    payload = await request.json()
    draft_id = payload.get("draft_id") or request.session.get("last_draft_id")
    if not draft_id:
        raise HTTPException(status_code=400, detail="draft_id required")

    mcp_manager = getattr(app.state, "mcp_manager", None)
    if not mcp_manager:
        raise HTTPException(status_code=500, detail="MCP disabled")

    result = mcp_manager.call_tool("delete_email", {
        "user_id": user.get("email"),
        "email_id": draft_id
    })
    request.session.pop("last_draft_id", None)
    request.session.pop("pending_email", None)
    return JSONResponse(result or {"success": True, "message": "Draft discarded"})


@app.get("/api/me")
def me(request: Request):
    user = request.session.get("user")
    return JSONResponse({"user": user})


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/")
@app.on_event("startup")
def _startup():
    if os.getenv("USE_MCP", "false").lower() == "true":
        app.state.mcp_manager = MCPClientManager("config/mcp_config.json")
    else:
        app.state.mcp_manager = None


@app.on_event("shutdown")
def _shutdown():
    manager = getattr(app.state, "mcp_manager", None)
    if manager:
        manager.close()
