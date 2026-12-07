# YouTube Tamil Quote Shorts Bot & Scheduler

Automated Tamil quote YouTube Shorts generator and dual-node scheduler:
- **Primary runner (Oracle Cloud Free VM / Linux `cron`)**: generates and uploads Morning (6:00 AM IST) and Evening (5:00 PM IST) YouTube Shorts 24/7, cleans up rendered media after successful upload, and sends failure alerts via Gmail SMTP.
- **Secondary verifier & fallback (macOS `launchd`)**: checks the Oracle VM over SSH after each scheduled slot; if the VM missed or failed an upload, it syncs OAuth tokens / retries on the VM first and falls back to generating from the Mac only if needed.
- **Control Dashboard (`dashboard/`)**: Flask web UI to inspect logs, retry failed uploads, and trigger manual runs.

## Architecture

```mermaid
flowchart TD
    VM["Oracle VM Cron (6 AM / 5 PM IST)"] --> GEN["generate_video.py"]
    GEN --> Q["Gemini API: Tamil Quote & Hook"]
    Q --> IMG["Playwright + Chromium: 1080x1920 PNG Cards"]
    IMG --> TTS["Gemini TTS: Tamil Voiceover (.wav)"]
    TTS --> VID["FFmpeg: Zoom + Crossfade + BGM + Chime -> .mp4"]
    VID --> YT["YouTube Data API: Upload Short"]
    YT --> FB["Meta Graph API: Upload Facebook Page Reel"]
    FB -->|"Success"| CLEAN["Delete .mp4 / .wav / .png, keep log_*.json"]
    FB -->|"Failure"| MAIL["notify_email.py (SMTP / pending_alerts)"]

    MAC["macOS launchd (6:15 AM / 6:00 PM IST)"] --> CHK["check_vm_and_fallback.py"]
    CHK -->|"VM already uploaded"| DONE["Exit cleanly"]
    CHK -->|"VM failed or missed"| FIX["Sync token.json & retry on VM"]
    FIX -->|"VM still fails / unreachable"| GEN
```

## Project Structure

- `bot/generate_video.py` — End-to-end quote, poster, voice, FFmpeg video, YouTube upload, and post-upload cleanup pipeline (`--mode`, `--dry-run`, `--force`, `--keep-media`, `--retry-log`).
- `bot/check_vm_and_fallback.py` — Mac verifier that checks Oracle VM logs over SSH, attempts automated recovery, and falls back locally only if necessary.
- `bot/notify_email.py` — Failure emailer supporting Gmail SMTP (Linux/macOS) and Apple Mail fallback (macOS), with offline queuing (`--flush`).
- `bot/auth_youtube.py` — Interactive YouTube OAuth 2.0 helper to generate `token.json`.
- `bot/facebook_uploader.py` — Official Meta Graph API uploader for Facebook Page Reels (`ENABLE_FACEBOOK=true`).
- `bot/instagram_uploader.py` — Optional Instagram Reels uploader (`ENABLE_INSTAGRAM=true`).
- `bot/run_quote_bot.sh` — macOS wrapper that waits for Wi-Fi after wake and uses `caffeinate -i`.
- `dashboard/` — Flask dashboard (`app.py`, `templates/`, `start.sh`).
- `deploy/` — Example `cron`, `systemd`, and `launchd` templates.

## Setup

1. Install Python dependencies and system tools (`ffmpeg`, Chromium for Playwright):
   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   playwright install chromium
   ```
2. Copy `.env.example` to `bot/.env` and fill in `GEMINI_API_KEY`, `ALERT_EMAIL_TO`, `SMTP_USER`, and `SMTP_PASS` (Gmail App Password).
3. Place your Google OAuth credentials at `bot/client_secrets.json` and run `python3 bot/auth_youtube.py` once on a machine with a browser to generate `bot/token.json`.
4. Copy `bot/token.json` and `bot/.env` to your Oracle VM, then configure `deploy/run_daily_bot.sh` and `deploy/crontab.example`.
5. Optionally install `deploy/launchd/*.plist.example` on macOS as a backup verifier.
