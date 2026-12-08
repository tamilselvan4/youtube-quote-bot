#!/usr/bin/env python3
"""
Facebook Page Reels Uploader via Meta Graph API.
Uploads vertical MP4 videos to a Facebook Page using the 3-phase video_reels flow.
"""

import os
import sys
import time
from pathlib import Path

import requests

SCRIPT_DIR = Path(__file__).parent
ENV_FILE = SCRIPT_DIR / ".env"


def _load_env():
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def is_facebook_configured() -> bool:
    _load_env()
    enabled = os.environ.get("ENABLE_FACEBOOK", "false").strip().lower() not in ("0", "false", "no", "off")
    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    return enabled and bool(page_id and token)


def _redact(text: str, token: str) -> str:
    return text.replace(token, "***") if token else text


def _post_with_retry(url: str, *, data=None, headers=None, open_file_path: Path = None, timeout: int = 60, max_attempts: int = 3):
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            if open_file_path is not None:
                with open_file_path.open("rb") as fh:
                    resp = requests.post(url, headers=headers, data=fh, timeout=timeout)
            else:
                resp = requests.post(url, headers=headers, data=data, timeout=timeout)
            if resp.status_code < 500:
                return resp
            last_err = RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
        except requests.RequestException as e:
            last_err = e
        if attempt < max_attempts:
            time.sleep(3 * attempt)
    raise RuntimeError(f"Facebook HTTP request failed after {max_attempts} attempts: {last_err}")


def upload_to_facebook_reel(
    video_path: Path,
    description: str,
    title: str = "",
    timeout: int = 120,
) -> str:
    """Upload an MP4 as a published Facebook Page Reel and return its URL."""
    _load_env()
    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    version = os.environ.get("FB_GRAPH_VERSION", "v21.0").strip() or "v21.0"

    if not page_id or not token:
        raise RuntimeError("FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN must be configured in .env")
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    reels_endpoint = f"https://graph.facebook.com/{version}/{page_id}/video_reels"

    # 1. Start upload session
    start_resp = _post_with_retry(
        reels_endpoint,
        data={"upload_phase": "start", "access_token": token},
        timeout=30,
    )
    try:
        start_data = start_resp.json()
    except Exception:
        start_data = {"raw": start_resp.text}
    if not start_resp.ok or "video_id" not in start_data:
        raise RuntimeError(_redact(f"Facebook reel start failed ({start_resp.status_code}): {start_data}", token))

    video_id = start_data["video_id"]
    upload_url = start_data.get("upload_url") or f"https://rupload.facebook.com/video-upload/{version}/{video_id}"

    # 2. Upload binary video file
    file_size = video_path.stat().st_size
    up_resp = _post_with_retry(
        upload_url,
        headers={
            "Authorization": f"OAuth {token}",
            "offset": "0",
            "file_size": str(file_size),
            "Content-Type": "application/octet-stream",
        },
        open_file_path=video_path,
        timeout=timeout,
    )
    try:
        up_data = up_resp.json()
    except Exception:
        up_data = {"raw": up_resp.text}
    if not up_resp.ok or not up_data.get("success"):
        raise RuntimeError(_redact(f"Facebook reel binary upload failed ({up_resp.status_code}): {up_data}", token))

    # 3. Finish & publish
    finish_payload = {
        "access_token": token,
        "video_id": video_id,
        "upload_phase": "finish",
        "video_state": "PUBLISHED",
        "description": description,
    }
    if title:
        finish_payload["title"] = title[:255]

    fin_resp = _post_with_retry(reels_endpoint, data=finish_payload, timeout=45)
    try:
        fin_data = fin_resp.json()
    except Exception:
        fin_data = {"raw": fin_resp.text}
    if not fin_resp.ok or not fin_data.get("success"):
        raise RuntimeError(_redact(f"Facebook reel finish failed ({fin_resp.status_code}): {fin_data}", token))

    # 4. Brief poll for permalink_url / processing status
    permalink = None
    info_url = f"https://graph.facebook.com/{version}/{video_id}"
    for _ in range(4):
        try:
            r = requests.get(
                info_url,
                params={"fields": "permalink_url,status", "access_token": token},
                timeout=15,
            )
            if r.ok:
                info = r.json()
                if info.get("permalink_url"):
                    p = info["permalink_url"]
                    permalink = p if p.startswith("http") else f"https://www.facebook.com{p}"
                    break
        except Exception:
            pass
        time.sleep(3)

    return permalink or f"https://www.facebook.com/reel/{video_id}"


def verify_page_access() -> dict:
    """Verify the configured Page ID and token without uploading anything."""
    _load_env()
    page_id = os.environ.get("FB_PAGE_ID", "").strip()
    token = os.environ.get("FB_PAGE_ACCESS_TOKEN", "").strip()
    version = os.environ.get("FB_GRAPH_VERSION", "v21.0").strip() or "v21.0"
    if not page_id or not token:
        raise RuntimeError("FB_PAGE_ID and FB_PAGE_ACCESS_TOKEN must be configured in .env")
    r = requests.get(
        f"https://graph.facebook.com/{version}/{page_id}",
        params={"fields": "id,name,link", "access_token": token},
        timeout=15,
    )
    data = r.json()
    if not r.ok:
        raise RuntimeError(_redact(f"Facebook page verification failed ({r.status_code}): {data}", token))
    return data


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--verify":
        print(verify_page_access())
    elif len(sys.argv) >= 3:
        vid = Path(sys.argv[1])
        desc = sys.argv[2]
        ttl = sys.argv[3] if len(sys.argv) > 3 else ""
        print("Done:", upload_to_facebook_reel(vid, desc, ttl))
    else:
        print("Usage: facebook_uploader.py --verify | <video.mp4> <description> [title]")
        sys.exit(1)
