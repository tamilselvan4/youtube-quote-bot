#!/usr/bin/env python3
"""
YouTube Quote Bot - Dashboard & Control Center
A Flask web application to monitor, manage and trigger the daily Tamil quote automation.
"""

import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import Flask, jsonify, render_template, request, send_file

# ── Paths ──────────────────────────────────────────────────────────────────────
_DEFAULT_BOT_DIR = Path(__file__).resolve().parent.parent / "bot"
BOT_DIR    = Path(os.environ.get("BOT_DIR", _DEFAULT_BOT_DIR))
OUTPUT_DIR = BOT_DIR / "output"
EVENTS_DIR = Path(os.environ.get("EVENTS_DIR", BOT_DIR / "events"))
SCRIPT     = BOT_DIR / "generate_video.py"
TOKEN_FILE = BOT_DIR / "token.json"
INSTA_CREDS = BOT_DIR / "instagram_credentials.json"
ENV_FILE   = BOT_DIR / ".env"


def is_instagram_enabled() -> bool:
    """Return True if Instagram credentials exist and ENABLE_INSTAGRAM is not disabled in .env."""
    if not INSTA_CREDS.exists():
        return False
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                if k.strip() == "ENABLE_INSTAGRAM":
                    return v.strip().lower() not in ("0", "false", "no", "off")
    return os.environ.get("ENABLE_INSTAGRAM", "true").strip().lower() not in ("0", "false", "no", "off")

# In-memory run log for live-console
run_log: list[str] = []
run_status: dict = {"running": False, "pid": None, "started": None, "last_result": None}

# ── Failure detection helpers ──────────────────────────────────────────────────

def detect_failure(log: dict) -> dict:
    """
    Inspect a log entry and determine what failed and what can be retried.
    Returns a dict with keys: failed (bool), stage, retryable, description
    """
    ts        = log.get("timestamp", "")
    video     = log.get("video", "")
    audio     = log.get("audio", "")
    image     = log.get("image") or log.get("quote_image") or log.get("hook_image", "")
    yt_url    = log.get("youtube_url")
    ig_url    = log.get("instagram_url")
    quote     = log.get("quote", "")
    author    = log.get("author", "")

    has_video  = video and Path(video).exists()
    has_audio  = audio and (Path(audio).exists() or Path(audio).with_suffix(".wav").exists() or Path(audio).with_suffix(".mp3").exists())
    has_image  = image and Path(image).exists()
    has_quote  = bool(quote and author)
    ig_enabled = is_instagram_enabled()

    if yt_url and (ig_url or not ig_enabled):
        return {"failed": False, "stage": "complete", "retryable": [], "description": "Fully completed"}

    retryable = []

    if not has_quote:
        retryable.append({"id": "full",     "label": "▶ Restart Full Pipeline",   "desc": "Quote generation failed — restart from scratch", "icon": "🔄"})
        return {"failed": True, "stage": "quote_gen", "retryable": retryable,
                "description": "Failed at quote generation (no quote in log)"}

    if not has_image:
        retryable.append({"id": "full",     "label": "▶ Restart Full Pipeline",   "desc": "Image render failed — restart from scratch", "icon": "🔄"})
        return {"failed": True, "stage": "image_render", "retryable": retryable,
                "description": "Failed at image rendering (no image file)"}

    if not has_audio:
        retryable.append({"id": "full",     "label": "▶ Restart Full Pipeline",   "desc": "Voice synthesis failed — restart from scratch", "icon": "🔄"})
        return {"failed": True, "stage": "voice_gen", "retryable": retryable,
                "description": "Failed at voice synthesis (no audio file)"}

    if not has_video:
        retryable.append({"id": "full",     "label": "▶ Restart Full Pipeline",   "desc": "Video assembly failed — restart from scratch", "icon": "🔄"})
        return {"failed": True, "stage": "video_assembly", "retryable": retryable,
                "description": "Failed at FFmpeg video assembly (no video file)"}

    # Video exists but upload(s) failed
    if has_video and not yt_url:
        retryable.append({"id": f"upload_yt:{ts}", "label": "⬆️ Retry YouTube Upload",
                           "desc": f"Upload existing video: {Path(video).name}", "icon": "▶️"})
    if has_video and ig_enabled and not ig_url:
        retryable.append({"id": f"upload_ig:{ts}", "label": "⬆️ Retry Instagram Upload",
                           "desc": f"Upload existing reel: {Path(video).name}", "icon": "📱"})
    if has_video and not yt_url and ig_enabled and not ig_url:
        retryable.append({"id": f"upload_both:{ts}", "label": "⬆️ Retry Both Uploads",
                           "desc": "Upload to YouTube + Instagram", "icon": "🚀"})

    stage = "upload_yt" if not yt_url else "upload_ig"
    return {
        "failed": True,
        "stage": stage,
        "retryable": retryable,
        "description": f"Video ready but upload failed — {Path(video).name}",
    }

app = Flask(__name__)


# ── Retry upload helper (runs in background thread) ───────────────────────────

def _run_upload_retry(log_data: dict, targets: list[str]):
    """Retry uploading an already-generated video to YouTube and/or Instagram."""
    global run_log, run_status
    run_log.clear()
    run_status.update({"running": True, "pid": None, "started": datetime.now().isoformat(), "last_result": None})

    video_path = Path(log_data.get("video", ""))
    image_path = Path(log_data.get("image") or log_data.get("quote_image") or log_data.get("hook_image") or "")
    hook       = log_data.get("hook", "")
    quote      = log_data.get("quote", "")
    author     = log_data.get("author", "")
    badge      = log_data.get("badge", "")
    mode       = log_data.get("mode", "morning")
    ts         = log_data.get("timestamp", "")
    log_path   = OUTPUT_DIR / f"log_{ts}.json"

    # Inject BOT_DIR into sys.path so we can import the bot modules
    sys.path.insert(0, str(BOT_DIR))

    def emit(msg):
        run_log.append(msg)
        print(msg)

    try:
        emit(f"[retry] Video file: {video_path.name}")
        emit(f"[retry] Quote: {quote[:60]}…")
        emit(f"[retry] Author: {author}")

        # ── Build metadata ───────────────────────────────────────────────────
        emit("[retry] Generating YouTube metadata via Gemini…")
        try:
            import importlib.util, types
            spec = importlib.util.spec_from_file_location("generate_video", str(SCRIPT))
            mod  = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            meta = mod.generate_youtube_metadata(hook, quote, author, badge, mode)
            emit(f"[retry] Title: {meta['title']}")
        except Exception as e:
            emit(f"[retry] Metadata generation failed ({e}), using stored title…")
            meta = {
                "title":       log_data.get("title", f"{quote.split(chr(10))[0]} #Shorts"),
                "description": f"{quote}\n— {author}\n\n#Shorts #தமிழ் #TamilQuotes",
                "tags":        ["shorts", "tamil quotes", "தமிழ்", "motivation"],
            }

        updates = {}

        # ── YouTube ──────────────────────────────────────────────────────────
        if "yt" in targets:
            emit("\n[retry] ⬆️  Uploading to YouTube…")
            try:
                from generate_video import upload_to_youtube  # noqa
                yt_url = mod.upload_to_youtube(video_path, meta)
                emit(f"[retry] ✅ YouTube live → {yt_url}")
                updates["youtube_url"] = yt_url
            except Exception as e:
                emit(f"[retry] ❌ YouTube upload failed: {e}")

        # ── Instagram ────────────────────────────────────────────────────────
        if "ig" in targets and is_instagram_enabled():
            emit("\n[retry] ⬆️  Uploading to Instagram…")
            try:
                caption = (f"{quote}\n— {author}\n\n"
                           "#tamilquotes #tamil #motivation #quotes #reels #wisdom #shorts")
                ig_url, ig_err = mod._upload_instagram_bounded(
                    video_path, caption, image_path if image_path.exists() else Path(""), timeout_secs=180
                )
                if ig_url:
                    emit(f"[retry] ✅ Instagram live → {ig_url}")
                    updates["instagram_url"] = ig_url
                else:
                    emit(f"[retry] ❌ Instagram upload failed: {ig_err}")
            except Exception as e:
                emit(f"[retry] ❌ Instagram upload failed: {e}")

        # ── Patch log file ───────────────────────────────────────────────────
        if updates and log_path.exists():
            existing = json.loads(log_path.read_text(encoding="utf-8"))
            existing.update(updates)
            log_path.write_text(json.dumps(existing, indent=2, ensure_ascii=False), encoding="utf-8")
            emit(f"[retry] Log updated → {log_path.name}")

        run_status["last_result"] = "retry success" if updates else "retry completed (check errors above)"

    except Exception as e:
        emit(f"[retry] FATAL: {e}")
        run_status["last_result"] = f"retry error: {e}"
    finally:
        run_status["running"] = False
        run_status["pid"] = None

# ── Helpers ────────────────────────────────────────────────────────────────────

def parse_ts(ts: str) -> datetime | None:
    try:
        return datetime.strptime(ts, "%Y%m%d_%H%M%S")
    except Exception:
        return None


def load_all_logs() -> list[dict]:
    logs = []
    if not OUTPUT_DIR.exists():
        return logs
    for f in sorted(OUTPUT_DIR.glob("log_*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            dt = parse_ts(data.get("timestamp", ""))
            data["_dt"] = dt.isoformat() if dt else ""
            data["_date_human"] = dt.strftime("%d %b %Y, %I:%M %p") if dt else ""
            # Attach failure analysis
            data["_failure"] = detect_failure(data)
            logs.append(data)
        except Exception:
            pass
    return logs


def load_sidecar_events() -> list[dict]:
    events = []
    if not EVENTS_DIR.exists():
        return events
    for f in sorted(EVENTS_DIR.glob("*.json"), reverse=True):
        try:
            raw = json.loads(f.read_text())
            ts_ms = int(raw.get("timestampMs", 0))
            invoke_ms = int(raw.get("commandInvocationTimestampMs", 0))
            dt = datetime.fromtimestamp(ts_ms / 1000, tz=timezone.utc).astimezone()
            invoke_dt = datetime.fromtimestamp(invoke_ms / 1000, tz=timezone.utc).astimezone()
            events.append({
                "file": f.name,
                "timestamp": dt.strftime("%d %b %Y, %I:%M %p %Z"),
                "invoked_at": invoke_dt.strftime("%d %b %Y, %I:%M %p %Z"),
                "conversation_id": raw.get("payload", {}).get("newConversation", {}).get("conversationId", ""),
                "error": raw.get("error", ""),
                "ts_ms": ts_ms,
            })
        except Exception:
            pass
    events.sort(key=lambda x: x["ts_ms"], reverse=True)
    return events


def compute_stats(logs: list[dict]) -> dict:
    total = len(logs)
    yt_success = sum(1 for l in logs if l.get("youtube_url"))
    ig_success = sum(1 for l in logs if l.get("instagram_url"))
    themes = {}
    authors = {}
    for l in logs:
        t = l.get("theme", "unknown")
        themes[t] = themes.get(t, 0) + 1
        a = l.get("author", "unknown")
        authors[a] = authors.get(a, 0) + 1

    # Upload streak (consecutive days with youtube_url from most recent)
    streak = 0
    for l in logs:
        if l.get("youtube_url"):
            streak += 1
        else:
            break

    return {
        "total": total,
        "yt_success": yt_success,
        "ig_success": ig_success,
        "yt_fail": total - yt_success,
        "ig_fail": total - ig_success,
        "streak": streak,
        "top_theme": max(themes, key=themes.get) if themes else "—",
        "top_author": max(authors, key=authors.get) if authors else "—",
        "themes": themes,
        "authors": authors,
    }


# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/")
def index():
    logs  = load_all_logs()
    stats = compute_stats(logs)
    latest = logs[0] if logs else {}
    events = load_sidecar_events()
    youtube_connected = TOKEN_FILE.exists()
    instagram_connected = is_instagram_enabled()
    # Find most recent failed run that is retryable
    failed_run = next((l for l in logs if l.get("_failure", {}).get("failed")), None)
    return render_template(
        "index.html",
        stats=stats,
        latest=latest,
        logs=logs[:5],
        events=events[:5],
        youtube_connected=youtube_connected,
        instagram_connected=instagram_connected,
        failed_run=failed_run,
        now=datetime.now().strftime("%d %b %Y, %I:%M %p"),
    )


@app.route("/history")
def history():
    logs = load_all_logs()
    return render_template("history.html", logs=logs, ig_enabled=is_instagram_enabled())

@app.route("/schedule")
def schedule():
    events = load_sidecar_events()
    return render_template("schedule.html", events=events)


@app.route("/files")
def files():
    items = []
    if OUTPUT_DIR.exists():
        for f in sorted(OUTPUT_DIR.iterdir(), key=lambda x: x.stat().st_mtime, reverse=True):
            size_kb = f.stat().st_size / 1024
            items.append({
                "name": f.name,
                "size": f"{size_kb:.1f} KB",
                "mtime": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d %b %Y, %I:%M %p"),
                "ext": f.suffix.lower(),
                "path": str(f),
            })
    return render_template("files.html", items=items)


@app.route("/settings")
def settings():
    youtube_connected = TOKEN_FILE.exists()
    instagram_connected = is_instagram_enabled()
    return render_template("settings.html",
        youtube_connected=youtube_connected,
        instagram_connected=instagram_connected,
        bot_dir=str(BOT_DIR),
        script=str(SCRIPT),
    )


# ── API endpoints ──────────────────────────────────────────────────────────────

@app.route("/api/stats")
def api_stats():
    logs  = load_all_logs()
    stats = compute_stats(logs)
    return jsonify(stats)


@app.route("/api/logs")
def api_logs():
    return jsonify(load_all_logs())


@app.route("/api/events")
def api_events():
    return jsonify(load_sidecar_events())


@app.route("/api/status")
def api_status():
    return jsonify(run_status)


@app.route("/api/console")
def api_console():
    return jsonify({"lines": run_log[-200:]})


def _start_pipeline_thread(force: bool = True):
    gemini_key = os.environ.get("GEMINI_API_KEY", "")

    def _run():
        global run_log, run_status
        run_log.clear()
        run_status.update({"running": True, "pid": None, "started": datetime.now().isoformat(), "last_result": None})
        env = os.environ.copy()
        if gemini_key:
            env["GEMINI_API_KEY"] = gemini_key

        cmd = [sys.executable, "-u", str(SCRIPT)]
        if force:
            cmd.append("--force")

        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                env=env,
                cwd=str(BOT_DIR),
            )
            run_status["pid"] = proc.pid
            for line in proc.stdout:
                run_log.append(line.rstrip())
            proc.wait()
            run_status["last_result"] = "success" if proc.returncode == 0 else f"failed (exit {proc.returncode})"
        except Exception as e:
            run_log.append(f"[dashboard] ERROR: {e}")
            run_status["last_result"] = f"error: {e}"
        finally:
            run_status["running"] = False
            run_status["pid"] = None

    threading.Thread(target=_run, daemon=True).start()


@app.route("/api/run", methods=["POST"])
def api_run():
    if run_status["running"]:
        return jsonify({"ok": False, "error": "Bot is already running"}), 409

    _start_pipeline_thread(force=True)
    return jsonify({"ok": True, "message": "Bot started"})


@app.route("/api/stop", methods=["POST"])
def api_stop():
    pid = run_status.get("pid")
    if not pid:
        return jsonify({"ok": False, "error": "No running process"})
    try:
        import signal
        os.kill(pid, signal.SIGTERM)
        run_status["running"] = False
        run_status["last_result"] = "stopped by user"
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)})


@app.route("/api/file/<path:filename>")
def serve_file(filename):
    target = OUTPUT_DIR / filename
    if target.exists() and target.is_file():
        return send_file(target)
    return "Not found", 404


@app.route("/api/retry", methods=["POST"])
def api_retry():
    """
    Retry a failed or partial run.
    Body: { "action": "upload_yt:<ts>" | "upload_ig:<ts>" | "upload_both:<ts>" | "full" }
    """
    if run_status["running"]:
        return jsonify({"ok": False, "error": "Bot is already running. Wait for it to finish."}), 409

    data   = request.get_json(force=True)
    action = data.get("action", "")

    # ── Full restart ─────────────────────────────────────────────────────────
    if action == "full":
        _start_pipeline_thread(force=True)
        return jsonify({"ok": True, "message": "Full pipeline restarted"})

    # ── Upload retry ─────────────────────────────────────────────────────────
    # action format: "upload_yt:<timestamp>" | "upload_ig:<timestamp>" | "upload_both:<timestamp>"
    parts = action.split(":", 1)
    if len(parts) != 2 or parts[0] not in ("upload_yt", "upload_ig", "upload_both"):
        return jsonify({"ok": False, "error": f"Unknown action: {action}"}), 400

    kind, ts = parts
    log_path = OUTPUT_DIR / f"log_{ts}.json"
    if not log_path.exists():
        return jsonify({"ok": False, "error": f"Log file not found for timestamp {ts}"}), 404

    log_data = json.loads(log_path.read_text(encoding="utf-8"))
    targets  = []
    if kind in ("upload_yt",   "upload_both"): targets.append("yt")
    if kind in ("upload_ig",   "upload_both"): targets.append("ig")

    threading.Thread(target=_run_upload_retry, args=(log_data, targets), daemon=True).start()
    return jsonify({"ok": True, "message": f"Retry started: {kind} for {ts}"})


@app.route("/api/failure_summary")
def api_failure_summary():
    """Return failure analysis for all runs."""
    logs = load_all_logs()
    return jsonify([
        {
            "timestamp": l.get("timestamp"),
            "date_human": l.get("_date_human"),
            "failure": l.get("_failure", {}),
        }
        for l in logs
    ])


if __name__ == "__main__":
    print("🚀 Dashboard running at http://localhost:5050")
    app.run(host="0.0.0.0", port=5050, debug=False)
