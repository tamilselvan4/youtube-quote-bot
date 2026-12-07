#!/usr/bin/env python3
"""
Instagram Reel Uploader for YouTube Quote Bot
Uploads vertical 9:16 MP4 videos directly as Instagram Reels with session caching.
"""

import json
import os
import sys
from pathlib import Path
from instagrapi import Client
from instagrapi.exceptions import ChallengeRequired, LoginRequired, TwoFactorRequired

SCRIPT_DIR = Path(__file__).parent
CREDS_FILE = SCRIPT_DIR / "instagram_credentials.json"
SESSION_FILE = SCRIPT_DIR / "instagram_session.json"


def _attach_session_timeout(session, timeout=(15, 60)):
    """Ensure instagrapi/curl_cffi requests never block indefinitely without a timeout."""
    orig_request = session.request

    def _wrapped_request(*args, **kwargs):
        if kwargs.get("timeout") is None:
            kwargs["timeout"] = timeout
        return orig_request(*args, **kwargs)

    session.request = _wrapped_request


def get_instagram_client() -> Client:
    cl = Client()
    cl.delay_range = [2, 5]
    _attach_session_timeout(cl.private, timeout=(15, 60))
    _attach_session_timeout(cl.public, timeout=(15, 30))

    if not CREDS_FILE.exists():
        raise FileNotFoundError(
            f"Instagram credentials not found at {CREDS_FILE}.\n"
            f"Create {CREDS_FILE} using the format in {SCRIPT_DIR / 'instagram_credentials.json.example'}."
        )

    with open(CREDS_FILE, "r", encoding="utf-8") as f:
        creds = json.load(f)

    username = creds.get("username", "").strip()
    password = creds.get("password", "").strip()

    if not username or not password or username == "your_instagram_username":
        raise ValueError(f"Please configure your real username and password in {CREDS_FILE}")

    session_valid = False
    if SESSION_FILE.exists():
        try:
            print("[instagram] Loading saved session...")
            cl.load_settings(SESSION_FILE)
            cl.get_timeline_feed()
            session_valid = True
            print(f"[instagram] Logged in as @{username} (via session)")
        except ChallengeRequired as e:
            raise RuntimeError(
                f"Instagram checkpoint required — complete verification in Instagram app/web: {e}"
            ) from e
        except Exception as e:
            print(f"[instagram] Saved session invalid ({e}), logging in once...")
            session_valid = False

    if not session_valid:
        print(f"[instagram] Logging in as @{username}...")
        try:
            cl.login(username, password)
        except TwoFactorRequired as e:
            if not sys.stdin.isatty():
                raise RuntimeError(
                    "Instagram 2FA required; run instagram_uploader.py interactively to authenticate."
                ) from e
            code = input("[instagram] Enter 2FA code sent to your phone/authenticator: ").strip()
            cl.login(username, password, verification_code=code)

        cl.dump_settings(SESSION_FILE)
        print(f"[instagram] Logged in as @{username} & session cached.")

    return cl


def upload_to_instagram(video_path: Path, caption: str, thumbnail_path: Path = None) -> str:
    """Uploads an MP4 video as an Instagram Reel."""
    cl = get_instagram_client()
    print(f"[instagram] Uploading Reel: {video_path.name}...")
    
    thumb = Path(thumbnail_path) if thumbnail_path and Path(thumbnail_path).exists() else None

    media = cl.clip_upload(
        path=Path(video_path),
        caption=caption,
        thumbnail=thumb
    )

    reel_url = f"https://www.instagram.com/reel/{media.code}/"
    print(f"[instagram] ✅ Live on Instagram → {reel_url}")
    return reel_url


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python3 instagram_uploader.py <video.mp4> [thumbnail.png] [caption]")
        sys.exit(1)

    video = Path(sys.argv[1])
    thumb = Path(sys.argv[2]) if len(sys.argv) > 2 and Path(sys.argv[2]).exists() else None
    cap = sys.argv[3] if len(sys.argv) > 3 else "Tamil Quote #reels #tamil #tamilquotes #shorts"

    url = upload_to_instagram(video, cap, thumb)
    print("Done:", url)
