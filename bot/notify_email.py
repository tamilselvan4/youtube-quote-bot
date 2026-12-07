#!/usr/bin/env python3
"""
Email Alert Trigger for YouTube Quote Bot
Sends failure notifications to ALERT_EMAIL_TO (configured in .env) via:
  1. Gmail SMTP (if SMTP_USER & SMTP_PASS are set in .env)
  2. Apple Mail.app via osascript (macOS fallback using the signed-in Mail account)

If the laptop is currently offline, alerts are persisted in
output/pending_alerts/ and flushed automatically once connectivity returns.
"""

import argparse
import datetime
import json
import os
import smtplib
import socket
import subprocess
import sys
from email.message import EmailMessage
from pathlib import Path

SCRIPT_DIR = Path(__file__).parent
ENV_FILE = SCRIPT_DIR / ".env"
PENDING_DIR = SCRIPT_DIR / "output" / "pending_alerts"
DEFAULT_RECIPIENT = ""


def _load_env():
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def has_network(timeout: int = 3) -> bool:
    for host in ("smtp.gmail.com", "www.googleapis.com"):
        try:
            with socket.create_connection((host, 443), timeout=timeout):
                return True
        except OSError:
            continue
    return False


def _send_via_smtp(recipient: str, subject: str, body: str) -> bool:
    user = os.environ.get("SMTP_USER", "").strip()
    password = os.environ.get("SMTP_PASS", "").strip()
    if not user or not password:
        return False

    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = recipient
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=20) as smtp:
        smtp.login(user, password)
        smtp.send_message(msg)
    return True


def _send_via_apple_mail(recipient: str, subject: str, body: str) -> None:
    applescript = """
on run argv
    set toAddr to item 1 of argv
    set mailSubject to item 2 of argv
    set mailBody to item 3 of argv
    tell application "Mail"
        set newMsg to make new outgoing message with properties {subject:mailSubject, content:mailBody & return & return, visible:false}
        tell newMsg
            make new to recipient at end of to recipients with properties {address:toAddr}
            send
        end tell
    end tell
end run
"""
    try:
        res = subprocess.run(
            ["osascript", "-", recipient, subject, body],
            input=applescript,
            capture_output=True,
            text=True,
            timeout=20,
        )
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"Apple Mail osascript timed out after {e.timeout}s") from e
    if res.returncode != 0:
        raise RuntimeError(res.stderr.strip() or f"osascript exited with {res.returncode}")


def _queue_alert(recipient: str, subject: str, body: str) -> Path:
    PENDING_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    alert_file = PENDING_DIR / f"alert_{ts}.json"
    payload = {
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "queued_at": datetime.datetime.now().isoformat(),
    }
    alert_file.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return alert_file


def _deliver_now(recipient: str, subject: str, body: str) -> bool:
    if not has_network():
        return False

    try:
        if _send_via_smtp(recipient, subject, body):
            print(f"[alert] ✅ Failure notification sent via SMTP → {recipient}")
            return True
    except Exception as e:
        print(f"[alert] SMTP send failed ({e})")

    if sys.platform != "darwin":
        print("[alert] ⚠️ SMTP_USER/SMTP_PASS not configured (or failed) on Linux; cannot send via Apple Mail.")
        return False

    try:
        _send_via_apple_mail(recipient, subject, body)
        print(f"[alert] ✅ Failure notification sent via Apple Mail → {recipient}")
        return True
    except Exception as e:
        print(f"[alert] ⚠️ Apple Mail send failed: {e}")
        return False


def send_failure_email(subject: str, body: str, recipient: str = None, queue_if_offline: bool = True) -> bool:
    """Send an alert email now, or queue it locally if offline/unreachable."""
    _load_env()
    target = (recipient or os.environ.get("ALERT_EMAIL_TO", DEFAULT_RECIPIENT)).strip()
    if not target:
        print("[alert] ⚠️ ALERT_EMAIL_TO not set in .env; skipping email alert.")
        return False

    if _deliver_now(target, subject, body):
        return True

    if queue_if_offline:
        queued = _queue_alert(target, subject, body)
        print(f"[alert] 📥 Offline/unreachable — queued alert at {queued.name}; will send automatically when online.")
    return False


def flush_pending_alerts() -> int:
    """Attempt to deliver all queued offline alerts. Returns count sent."""
    if not PENDING_DIR.exists():
        return 0
    files = sorted(PENDING_DIR.glob("alert_*.json"))
    if not files:
        return 0

    _load_env()
    if not has_network():
        return 0

    sent = 0
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            recipient = data.get("recipient", DEFAULT_RECIPIENT)
            subject = data.get("subject", "⚠️ YouTube Quote Bot Alert")
            body = data.get("body", "")
            queued_at = data.get("queued_at", "")
            if queued_at and "Queued at:" not in body:
                body = f"{body}\n\n(Queued while offline at: {queued_at})".strip()
            if _deliver_now(recipient, subject, body):
                f.unlink(missing_ok=True)
                sent += 1
            else:
                # Stop remaining alerts in this cycle if Mail/network couldn't deliver
                break
        except Exception as e:
            print(f"[alert] Error flushing {f.name}: {e}")
    return sent


def main():
    parser = argparse.ArgumentParser(description="Send or flush YouTube Quote Bot failure alert emails")
    parser.add_argument("--to", default=None, help=f"Recipient email (default: {DEFAULT_RECIPIENT})")
    parser.add_argument("--subject", default="⚠️ YouTube Quote Bot Alert", help="Email subject")
    parser.add_argument("--body", default="", help="Email body text")
    parser.add_argument("--log-tail", default=None, help="Optional log file path to append last 40 lines")
    parser.add_argument("--flush", action="store_true", help="Flush queued offline alerts if network is available")
    parser.add_argument("--test", action="store_true", help="Send a test alert email")
    args = parser.parse_args()

    if args.flush:
        sent = flush_pending_alerts()
        if sent:
            print(f"[alert] Flushed {sent} pending alert(s).")
        sys.exit(0)

    subject = args.subject
    body = args.body
    if args.test:
        subject = "[Test] YouTube Quote Bot Failure Alert Trigger"
        body = (
            "This is a test notification from YouTube Quote Bot.\n\n"
            "If a scheduled YouTube upload or pipeline run fails, an email alert "
            "will be sent automatically to the configured ALERT_EMAIL_TO address (or queued "
            "and delivered automatically once connectivity is available)."
        )

    if args.log_tail:
        log_path = Path(args.log_tail)
        if log_path.exists():
            tail = "\n".join(log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-40:])
            body = f"{body}\n\n--- Recent Log ({log_path.name}) ---\n{tail}".strip()

    ok = send_failure_email(subject, body, recipient=args.to, queue_if_offline=not args.test)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
