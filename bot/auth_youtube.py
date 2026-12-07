#!/usr/bin/env python3
"""
YouTube OAuth Authentication Helper
Generates / renews token.json for YouTube uploads.
"""
from pathlib import Path
from google_auth_oauthlib.flow import InstalledAppFlow

SCRIPT_DIR = Path(__file__).parent
CLIENT_SECRETS_FILE = SCRIPT_DIR / "client_secrets.json"
TOKEN_FILE = SCRIPT_DIR / "token.json"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def authenticate():
    if not CLIENT_SECRETS_FILE.exists():
        print(f"Error: {CLIENT_SECRETS_FILE} not found!")
        return

    print("\nOpening your default browser for YouTube OAuth authorization...")
    print("Please select your Google account and grant YouTube upload permissions.\n")
    
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_FILE), SCOPES)
    creds = flow.run_local_server(port=0)

    TOKEN_FILE.write_text(creds.to_json())
    print(f"\n Authentication successful! Token saved to:\n  {TOKEN_FILE}\n")

if __name__ == "__main__":
    authenticate()
