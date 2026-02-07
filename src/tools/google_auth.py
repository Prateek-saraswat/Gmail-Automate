"""
Google OAuth helper for Calendar/Gmail integrations.
"""
from pathlib import Path
from typing import List

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow


def get_google_credentials(credentials_path: str, token_path: str, scopes: List[str]) -> Credentials:
    """Load or create OAuth credentials for Google APIs."""
    creds = None
    token_file = Path(token_path)
    token_file.parent.mkdir(parents=True, exist_ok=True)

    if token_file.exists():
        creds = Credentials.from_authorized_user_file(str(token_file), scopes)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(credentials_path, scopes)
            creds = flow.run_local_server(port=0)

        with open(token_file, "w") as f:
            f.write(creds.to_json())

    return creds
