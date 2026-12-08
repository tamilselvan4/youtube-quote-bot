#!/usr/bin/env python3
"""
Mac Fallback Guard for YouTube Quote Bot.

Checks the Oracle Cloud VM first:
  1. If the VM already uploaded today's slot (morning/evening), exit cleanly.
  2. If not, try to fix the VM (sync valid token.json, retry existing rendered video,
     or trigger run_daily_bot.sh on the VM) and re-check.
  3. Only if the VM is unreachable or still fails to upload, generate & upload from Mac.
"""

import argparse
import datetime
import fcntl
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
OUTPUT_DIR = SCRIPT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

ENV_FILE = SCRIPT_DIR / ".env"
if ENV_FILE.exists():
    for _line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        _line = _line.strip()
        if _line and not _line.startswith("#") and "=" in _line:
            _k, _v = _line.split("=", 1)
            os.environ.setdefault(_k.strip(), _v.strip())

PYTHON_BIN = sys.executable
GENERATE_SCRIPT = SCRIPT_DIR / "generate_video.py"
TOKEN_FILE = SCRIPT_DIR / "token.json"

VM_HOST = os.environ.get("VM_HOST", "").strip()
SSH_KEY = os.environ.get("VM_SSH_KEY", "").strip()
VM_BOT_DIR = os.environ.get("VM_BOT_DIR", "/home/ubuntu/youtube-quote-bot").strip()
VM_RUNNER = os.environ.get("VM_RUNNER", "/home/ubuntu/run_daily_bot.sh").strip()
VM_PYTHON = os.environ.get("VM_PYTHON", "/home/ubuntu/quote-env/bin/python3").strip()

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def _has_internet(timeout: int = 5) -> bool:
    for host in ("generativelanguage.googleapis.com", "www.googleapis.com"):
        try:
            with socket.create_connection((host, 443), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def _ssh_base() -> list[str]:
    return [
        "ssh",
        "-i", SSH_KEY,
        "-o", "ConnectTimeout=15",
        "-o", "BatchMode=yes",
        "-o", "StrictHostKeyChecking=accept-new",
        VM_HOST,
    ]


def _local_today_published(mode: str) -> str | None:
    """Return local YouTube URL if Mac already published today's slot."""
    today_prefix = datetime.datetime.now(IST).strftime("%Y%m%d")
    for f in sorted(OUTPUT_DIR.glob(f"log_{today_prefix}_*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if data.get("mode") == mode and data.get("youtube_url"):
                return data["youtube_url"]
        except Exception:
            continue
    return None


def _query_vm_status(mode: str) -> dict:
    """Inspect Oracle VM output logs for today's IST date + mode."""
    today_ist = datetime.datetime.now(IST).strftime("%Y%m%d")
    remote_py = f"""
import datetime, json
from pathlib import Path

IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
UTC = datetime.timezone.utc
target_date = {today_ist!r}
target_mode = {mode!r}
out = Path({VM_BOT_DIR!r}) / "output"

uploaded_url = None
pending_log = None
errors = []

if out.exists():
    for f in sorted(out.glob("log_*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            ts = data.get("timestamp", "")
            dt_utc = datetime.datetime.strptime(ts, "%Y%m%d_%H%M%S").replace(tzinfo=UTC)
            dt_ist = dt_utc.astimezone(IST)
            if dt_ist.strftime("%Y%m%d") != target_date or data.get("mode") != target_mode:
                continue
            if data.get("youtube_url"):
                uploaded_url = data["youtube_url"]
                break
            video = data.get("video", "")
            if pending_log is None and video and Path(video).exists():
                pending_log = str(f)
            if data.get("youtube_error"):
                errors.append(data["youtube_error"])
        except Exception:
            continue

print(json.dumps({{
    "uploaded_url": uploaded_url,
    "pending_log": pending_log,
    "errors": errors,
}}))
"""
    last_err = None
    for attempt in range(1, 4):
        try:
            res = subprocess.run(
                [*_ssh_base(), f"{VM_PYTHON} -"],
                input=remote_py,
                capture_output=True,
                text=True,
                timeout=45,
            )
            if res.returncode == 0:
                lines = [l.strip() for l in res.stdout.splitlines() if l.strip()]
                if not lines:
                    raise RuntimeError("Empty status response from Oracle VM")
                return json.loads(lines[-1])
            last_err = res.stderr.strip() or res.stdout.strip() or f"SSH exited with {res.returncode}"
        except Exception as e:
            last_err = str(e)
        if attempt < 3:
            time.sleep(5)

    raise RuntimeError(last_err)


def _sync_token_to_vm():
    """Copy Mac's token.json to Oracle VM so expired/revoked OAuth tokens auto-heal."""
    if not TOKEN_FILE.exists():
        print("[mac-check] ⚠️ Local token.json missing; cannot sync to VM.")
        return
    res = subprocess.run(
        [
            "scp",
            "-i", SSH_KEY,
            "-o", "ConnectTimeout=10",
            "-o", "BatchMode=yes",
            str(TOKEN_FILE),
            f"{VM_HOST}:{VM_BOT_DIR}/token.json",
        ],
        capture_output=True,
        text=True,
        timeout=30,
    )
    if res.returncode == 0:
        print("[mac-check] 🔑 Synced valid token.json to Oracle VM.")
    else:
        print(f"[mac-check] ⚠️ Could not sync token.json to VM: {res.stderr.strip()}")


def _attempt_vm_fix_and_upload(mode: str, status: dict):
    """Try to recover the Oracle VM run by syncing token.json and retrying/running on VM."""
    _sync_token_to_vm()
    pending_log = status.get("pending_log")

    if pending_log:
        print(f"[mac-check] 🔧 Retrying upload of existing VM video ({Path(pending_log).name})...")
        cmd = (
            f"cd {VM_BOT_DIR} && set -a && [ -f .env ] && . ./.env && set +a && "
            f"{VM_PYTHON} -u {VM_BOT_DIR}/generate_video.py --retry-log {json.dumps(pending_log)}"
        )
    else:
        print(f"[mac-check] 🔧 Triggering Oracle VM pipeline for [{mode}]...")
        cmd = f"{VM_RUNNER} {mode}"

    res = subprocess.run(
        [*_ssh_base(), cmd],
        capture_output=True,
        text=True,
        timeout=420,
    )
    if res.stdout:
        print(res.stdout.rstrip())
    if res.stderr:
        print(res.stderr.rstrip(), file=sys.stderr)


def _run_mac_fallback(mode: str) -> int:
    print(f"[mac-check] 💻 Running Mac fallback pipeline for [{mode}]...")
    res = subprocess.run([PYTHON_BIN, "-u", str(GENERATE_SCRIPT), "--mode", mode])
    return res.returncode


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Oracle VM upload and fall back to Mac only if needed.")
    parser.add_argument("--mode", choices=["morning", "evening", "auto"], default="auto")
    args = parser.parse_args()

    if args.mode == "auto":
        hour = datetime.datetime.now(IST).hour
        mode = "morning" if 4 <= hour < 14 else "evening"
    else:
        mode = args.mode

    lock_path = OUTPUT_DIR / ".mac_check.lock"
    with open(lock_path, "w") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("[mac-check] Another check/fallback run is in progress; waiting...")
            fcntl.flock(lock_file, fcntl.LOCK_EX)

        local_url = _local_today_published(mode)
        if local_url:
            print(f"[mac-check] ✅ {mode.upper()} already published from Mac today → {local_url}")
            return 0

        if not _has_internet():
            print("[mac-check] ℹ️ Mac is offline; skipping VM check/fallback (Oracle VM handles scheduled uploads).")
            return 0

        if not VM_HOST or not SSH_KEY:
            print("[mac-check] ⚠️ VM_HOST or VM_SSH_KEY not configured in .env; running Mac pipeline.")
            return _run_mac_fallback(mode)

        try:
            status = _query_vm_status(mode)
        except Exception as e:
            print(f"[mac-check] ⚠️ Oracle VM unreachable ({e}); running Mac fallback.")
            return _run_mac_fallback(mode)

        if status.get("uploaded_url"):
            print(f"[mac-check] ✅ Oracle VM already uploaded {mode.upper()} today → {status['uploaded_url']}")
            return 0

        print(f"[mac-check] ⚠️ Oracle VM has not uploaded {mode.upper()} yet (errors: {status.get('errors')}). Attempting VM fix...")
        try:
            _attempt_vm_fix_and_upload(mode, status)
            status_after = _query_vm_status(mode)
            if status_after.get("uploaded_url"):
                print(f"[mac-check] ✅ Oracle VM recovered & uploaded {mode.upper()} → {status_after['uploaded_url']}")
                return 0
        except Exception as e:
            print(f"[mac-check] ⚠️ Error while fixing Oracle VM: {e}")

        print("[mac-check] ⚠️ Oracle VM still failed to upload; falling back to Mac...")
        return _run_mac_fallback(mode)


if __name__ == "__main__":
    sys.exit(main())
