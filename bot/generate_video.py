#!/usr/bin/env python3
"""
YouTube Tamil Quote Shorts Generator  v6.0 (Viral Diversity & Anti-Repetition Engine)
-------------------------------------------------------------------------------------
Upgrades to Break Past the 1.5K Ceiling:
  1. Anti-Repetition Memory (history.json):
     - Tracks past 20 titles, hooks, and authors.
     - Strictly prevents reusing recent authors, hooks, or phrases.
  2. Diverse Viral Topics & Rotating Thinkers:
     - Morning: கிருஷ்ணர் (பகவத் கீதை), அப்துல் கலாம், சாணக்யர், பாரதியார், விவேகானந்தர், திருவள்ளுவர்.
     - Evening: கண்ணதாசன், பகவான் கிருஷ்ணர், புத்தர், ரமணர், சித்தர் தத்துவம்.
  3. Neuroscience Hook & Pattern Interrupt (2-Phase Architecture):
     - Phase 1 (0.0s – 2.2s): Bold, curiosity-driven Center Hook with high-contrast badge.
     - Instant Auditory Chime at t=0.0s (Singing Bowl / Temple Bell).
     - Phase 2 (2.2s+): Smooth crossfade (xfade) to the full Quote Card.
  4. Algorithm-Optimized Engagement Call-to-Action (CTA):
     - End of narration prompts viewers for Comments & WhatsApp Shares.
     - Sleek engagement footer on card.
  5. 6 Cinematic Themes (Rotated based on Slot and Tone).
"""

import os
import re
import ssl
import sys
import fcntl
import json
import time
import socket
import base64
import random
import argparse
import subprocess
import asyncio
import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(line_buffering=True)

# ── Auto-install third-party dependencies ────────────────────────────────────
def _pip_install(*packages):
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", *packages], check=True)

try:
    import requests
except ImportError:
    _pip_install("requests"); import requests

try:
    import edge_tts
except ImportError:
    _pip_install("edge-tts"); import edge_tts

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    _pip_install("playwright")
    subprocess.run([sys.executable, "-m", "playwright", "install", "chromium"], check=True)
    from playwright.sync_api import sync_playwright

try:
    import httplib2
    import google_auth_httplib2
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    from google_auth_oauthlib.flow import InstalledAppFlow
except ImportError:
    _pip_install("google-api-python-client", "google-auth-oauthlib", "google-auth-httplib2", "httplib2")
    import httplib2
    import google_auth_httplib2
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
    from google_auth_oauthlib.flow import InstalledAppFlow


# ── Configuration ─────────────────────────────────────────────────────────────
SCRIPT_DIR = Path(__file__).parent
OUTPUT_DIR = SCRIPT_DIR / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

ASSETS_DIR = SCRIPT_DIR / "assets"
BGM_DIR = ASSETS_DIR / "bgm"
BGM_DIR.mkdir(parents=True, exist_ok=True)
CHIME_FILE = ASSETS_DIR / "chime.wav"

HISTORY_FILE = OUTPUT_DIR / "history.json"

# Load .env if present
ENV_FILE = SCRIPT_DIR / ".env"
if ENV_FILE.exists():
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")

# YouTube OAuth2
SCOPES              = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_SECRETS_FILE = SCRIPT_DIR / "client_secrets.json"
TOKEN_FILE          = SCRIPT_DIR / "token.json"

VIDEO_WIDTH  = 1080
VIDEO_HEIGHT = 1920

# 6 Premium Cinematic Themes
MORNING_THEMES = [
    {
        "name": "golden_amber",
        "bg": "linear-gradient(155deg, #140800 0%, #2e1402 45%, #592803 100%)",
        "accent": "#ffbe3b",
        "card_bg": "rgba(28, 12, 2, 0.65)",
        "border": "rgba(255, 190, 59, 0.35)",
        "glow": "rgba(255, 190, 59, 0.45)",
        "text": "#fffcf0",
    },
    {
        "name": "emerald_sanctuary",
        "bg": "linear-gradient(160deg, #021207 0%, #0b2b14 45%, #144d25 100%)",
        "accent": "#6ee7b7",
        "card_bg": "rgba(4, 25, 12, 0.65)",
        "border": "rgba(110, 231, 183, 0.35)",
        "glow": "rgba(110, 231, 183, 0.45)",
        "text": "#f0fdf4",
    },
    {
        "name": "royal_crimson",
        "bg": "linear-gradient(160deg, #1f0505 0%, #3d0a0a 45%, #661414 100%)",
        "accent": "#ff8585",
        "card_bg": "rgba(35, 8, 8, 0.65)",
        "border": "rgba(255, 133, 133, 0.35)",
        "glow": "rgba(255, 133, 133, 0.45)",
        "text": "#fff5f5",
    },
]

EVENING_THEMES = [
    {
        "name": "cosmic_violet",
        "bg": "linear-gradient(150deg, #090014 0%, #1f0338 45%, #3d0a66 100%)",
        "accent": "#d494ff",
        "card_bg": "rgba(16, 3, 30, 0.65)",
        "border": "rgba(212, 148, 255, 0.35)",
        "glow": "rgba(212, 148, 255, 0.45)",
        "text": "#ffffff",
    },
    {
        "name": "deep_sapphire",
        "bg": "linear-gradient(160deg, #000c1a 0%, #002244 45%, #003e6b 100%)",
        "accent": "#38bdf8",
        "card_bg": "rgba(0, 18, 38, 0.65)",
        "border": "rgba(56, 189, 248, 0.35)",
        "glow": "rgba(56, 189, 248, 0.45)",
        "text": "#f0f9ff",
    },
    {
        "name": "mystic_obsidian",
        "bg": "linear-gradient(160deg, #0d0d0d 0%, #1a1a1a 45%, #2d261e 100%)",
        "accent": "#e2c08d",
        "card_bg": "rgba(20, 20, 20, 0.70)",
        "border": "rgba(226, 192, 141, 0.35)",
        "glow": "rgba(226, 192, 141, 0.45)",
        "text": "#faf6f0",
    },
]

# ─────────────────────────────────────────────────────────────────────────────
# ANTI-REPETITION HISTORY MANAGER
# ─────────────────────────────────────────────────────────────────────────────
def get_history() -> dict:
    if HISTORY_FILE.exists():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"authors": [], "hooks": [], "titles": []}

def record_history(author: str, hook: str, title: str):
    hist = get_history()
    hist.setdefault("authors", []).append(author)
    hist.setdefault("hooks", []).append(hook)
    hist.setdefault("titles", []).append(title)
    # keep last 20 entries
    hist["authors"] = hist["authors"][-20:]
    hist["hooks"] = hist["hooks"][-20:]
    hist["titles"] = hist["titles"][-20:]
    HISTORY_FILE.write_text(json.dumps(hist, ensure_ascii=False, indent=2), encoding="utf-8")


# ─────────────────────────────────────────────────────────────────────────────
# VIRAL TOPICS & THINKERS MATRIX
# ─────────────────────────────────────────────────────────────────────────────
MORNING_ROSTER = [
    {
        "author": "பகவான் கிருஷ்ணர்",
        "topic": "பகவத் கீதை செயல் உத்வேகம் & தன்னம்பிக்கை (கர்ம யோகம், பயத்தை வெல்வது)",
        "badge": "🪶 பகவத் கீதை",
    },
    {
        "author": "அப்துல் கலாம்",
        "topic": "கனவு, உழைப்பு, இளைஞர் எழுச்சி & தோல்வியை வெல்லும் தைரியம்",
        "badge": "🚀 அப்துல் கலாம்",
    },
    {
        "author": "சாணக்யர்",
        "topic": "சாணக்ய நீதி: வெற்றி தந்திரம், மனிதர்களை அறிவது, வாழ்க்கை முன்னேற்றம்",
        "badge": "⚔️ சாணக்ய நீதி",
    },
    {
        "author": "பாரதியார்",
        "topic": "அச்சமின்மை, புதுமை, எழுச்சி, வீர நடை",
        "badge": "🔥 பாரதியார் வரிகள்",
    },
    {
        "author": "சுவாமி விவேகானந்தர்",
        "topic": "இரும்பை போன்ற மன உறுதி, இலக்கு நோக்கி ஓடுதல், தன்னம்பிக்கை",
        "badge": "⚡ விவேகானந்தர் வாக்கு",
    },
    {
        "author": "திருவள்ளுவர்",
        "topic": "திருக்குறள் வாழ்வியல்: விடாமுயற்சி, செய்நன்றி, காலமறிதல்",
        "badge": "📖 திருக்குறள் நெறி",
    },
]

EVENING_ROSTER = [
    {
        "author": "கண்ணதாசன்",
        "topic": "வாழ்க்கை நிதர்சனம், மனிதர்களின் போலி முகம், அமைதியான வாழ்க்கை, கவலைகளை கடப்பது",
        "badge": "📜 கண்ணதாசன் தத்துவம்",
    },
    {
        "author": "பகவான் கிருஷ்ணர்",
        "topic": "கீதை உபதேசம்: எது நடந்ததோ நன்றாகவே நடந்தது, மன பாரம் இறக்குதல், அமைதி",
        "badge": "🪶 கீதை உபதேசம்",
    },
    {
        "author": "புத்தர்",
        "topic": "கோபத்தை அடக்குதல், மன்னித்தல், ஆசைகளை கடந்து நிகழ்கணத்தில் அமைதி பெறுதல்",
        "badge": "🪷 புத்தர் போதனை",
    },
    {
        "author": "பகவான் ரமணர்",
        "topic": "மௌனத்தின் வலிமை, வீண் எண்ணங்களை அழிப்பது, உள் அமைதி தியானம்",
        "badge": "🕊️ ரமணர் அருள்வாக்கு",
    },
    {
        "author": "சித்தர் தத்துவம்",
        "topic": "பற்றற்ற நிம்மதி, ஆரோக்கியமான மனநிலை, உடலையும் மனதையும் அமைதிப்படுத்துதல்",
        "badge": "🌿 சித்தர் ஞானம்",
    },
]

CURATED_FALLBACKS = {
    "பகவான் கிருஷ்ணர்_morning": {
        "hook": "எதற்கும் அஞ்சாமல் முன்னேறுங்கள்!",
        "quote": "உன் கடமையை மட்டும் செய்\nபலனைப் பற்றி கவலைப்படாதே\nவெற்றி தானாய் உன்னை அடையும்",
        "author": "பகவான் கிருஷ்ணர்",
        "badge": "🪶 பகவத் கீதை",
        "takeaway": "உங்கள் கடமையே உங்கள் ஆயுதம்.",
        "cta": "இதை மறக்காமல் உங்கள் நண்பருடன் பகிருங்கள்!",
    },
    "அப்துல் கலாம்_morning": {
        "hook": "உங்கள் கனவை நனவாக்க ஒரு வழி!",
        "quote": "கனவு என்பது தூக்கத்தில் வருவதல்ல\nஉன்னைத் தூங்கவிடாமல் செய்வதே\nஉண்மையான லட்சியக் கனவு",
        "author": "அப்துல் கலாம்",
        "badge": "🚀 அப்துல் கலாம்",
        "takeaway": "உங்கள் எண்ணமே உங்கள் எதிர்காலம்.",
        "cta": "உங்கள் லட்சியத்தை கமெண்டில் பதிவிடுங்கள்!",
    },
    "சாணக்யர்_morning": {
        "hook": "சாதிக்க நினைப்பவன் இதை அறிய வேண்டும்!",
        "quote": "சிங்கத்தைப் போல அமைதியாய் இரு\nவாய்ப்பு வரும்போது முழு வேகத்தில் பாய்\nவெற்றி உன் வசமாகும்",
        "author": "சாணக்யர்",
        "badge": "⚔️ சாணக்ய நீதி",
        "takeaway": "திட்டமிட்ட உழைப்பே வெற்றி தரும்.",
        "cta": "இது உண்மை என்றால் ஒரு லைக் செய்யுங்கள்!",
    },
    "பாரதியார்_morning": {
        "hook": "பயத்தை விரட்டி எழுந்து நில்லுங்கள்!",
        "quote": "அச்சமில்லை அச்சமில்லை அச்சமென்பதில்லையே\nஇச்சகத்து ளோரெலாம் எதிர்த்து நின்ற போதினும்\nஅச்சமில்லை அச்சமில்லை அச்சமென்பதில்லையே",
        "author": "பாரதியார்",
        "badge": "🔥 பாரதியார் வரிகள்",
        "takeaway": "தன்னம்பிக்கையே உங்கள் உண்மையான பலம்.",
        "cta": "நண்பர்களுக்கும் இந்த தைரியத்தை பகிருங்கள்!",
    },
    "சுவாமி விவேகானந்தர்_morning": {
        "hook": "இலக்கை அடையும் வரை நில்லாதே!",
        "quote": "உன்னால் முடியாதது எதுவும் இல்லை\nநீ நினைத்தால் எதையும் சாதிக்கலாம்\nஉன் பலத்தை முழுதாய் நம்பு",
        "author": "சுவாமி விவேகானந்தர்",
        "badge": "⚡ விவேகானந்தர் வாக்கு",
        "takeaway": "தன்னம்பிக்கையோடு நடைபோடுங்கள்.",
        "cta": "இதை எப்போதும் நினைவில் கொள்ளுங்கள்!",
    },
    "திருவள்ளுவர்_morning": {
        "hook": "உழைப்பவனுக்கு உலகம் அடிபணியும்!",
        "quote": "தெய்வத்தான் ஆகா தெனினும் முயற்சிதன்\nமெய்வருத்தக் கூலி தரும்\nஉன் உழைப்பே உன் அடையாளம்",
        "author": "திருவள்ளுவர்",
        "badge": "📖 திருக்குறள் நெறி",
        "takeaway": "விடாமுயற்சியே பெரும் வெற்றி தரும்.",
        "cta": "உங்கள் கருத்தை கமெண்டில் சொல்லுங்கள்!",
    },
    "கண்ணதாசன்_evening": {
        "hook": "மனிதர்களின் சுயரூபம் புரியவில்லையா?",
        "quote": "பணம் இருந்தால் உலகம் வணங்கும்\nபணம் இல்லையென்றால் நிழலும் விலகும்\nஎதையும் எதிர்பாராமல் நிம்மதியாய் வாழ்",
        "author": "கண்ணதாசன்",
        "badge": "📜 கண்ணதாசன் தத்துவம்",
        "takeaway": "மன அமைதியே உண்மையான செல்வம்.",
        "cta": "இது உங்கள் வாழ்க்கையில் நடந்திருக்கிறதா? கமெண்ட் செய்யுங்கள்!",
    },
    "பகவான் கிருஷ்ணர்_evening": {
        "hook": "மனதில் உள்ள பாரம் குறைய வேண்டுமா?",
        "quote": "எது நடந்ததோ, அது நன்றாகவே நடந்தது\nஎது நடக்கிறதோ, அது நன்றாகவே நடக்கிறது\nஎது நடக்கவிருக்கிறதோ, அதுவும் நன்றாகவே நடக்கும்",
        "author": "பகவான் கிருஷ்ணர்",
        "badge": "🪶 கீதை உபதேசம்",
        "takeaway": "கவலைகளை விட்டுவிட்டு அமைதி பெறுங்கள்.",
        "cta": "இதை மனதில் ஆழமாய் பதிய வையுங்கள்!",
    },
    "புத்தர்_evening": {
        "hook": "கோபத்தால் உங்கள் நிம்மதி போகிறதா?",
        "quote": "கோபத்தை பிடித்து வைத்திருப்பது\nநெருப்புக் கங்கையை கையில் ஏந்துவது போன்றது\nமன்னிக்கப் பழகுங்கள், அமைதி மலரும்",
        "author": "புத்தர்",
        "badge": "🪷 புத்தர் போதனை",
        "takeaway": "மன்னிப்பே மிகப்பெரிய விடுதலை.",
        "cta": "உங்கள் மனதை அமைதியாய் வைத்துக் கொள்ளுங்கள்!",
    },
    "பகவான் ரமணர்_evening": {
        "hook": "வீண் எண்ணங்கள் மனதை வாட்டுகிறதா?",
        "quote": "எண்ணங்களை அடக்க முயலாதே\nமௌனமாய் அதை கவனித்து பார்\nஅமைதி உன்னுள் தானாய் ஊற்றெடுக்கும்",
        "author": "பகவான் ரமணர்",
        "badge": "🕊️ ரமணர் அருள்வாக்கு",
        "takeaway": "அமைதி உனக்கு வெளியே இல்லை, உள்ளே இருக்கிறது.",
        "cta": "இந்த அமைதியை இன்றிரவு அனுபவியுங்கள்!",
    },
    "சித்தர் தத்துவம்_evening": {
        "hook": "நிம்மதியான தூக்கத்திற்கு இந்த ஒரு வழி!",
        "quote": "ஆசை அறுமின் ஆசை அறுமின்\nஈசனோடு ஆயினும் ஆசை அறுமின்\nபற்றற்ற மனமே பேரானந்தம்",
        "author": "சித்தர் தத்துவம்",
        "badge": "🌿 சித்தர் ஞானம்",
        "takeaway": "அமைதியான தூக்கமே சிறந்த பரிசு.",
        "cta": "இதை உங்கள் அன்பானவர்களுடன் பகிருங்கள்!",
    },
}


# ─────────────────────────────────────────────────────────────────────────────
# Network readiness & Robust Gemini API helper
# ─────────────────────────────────────────────────────────────────────────────
def wait_for_network(hosts=("generativelanguage.googleapis.com", "www.googleapis.com", "oauth2.googleapis.com"), max_wait: int = 180, interval: int = 5) -> bool:
    """Wait for DNS & TCP connectivity (e.g., right after macOS wakes from sleep)."""
    start = time.monotonic()
    logged_wait = False
    while True:
        for host in hosts:
            try:
                with socket.create_connection((host, 443), timeout=4):
                    if logged_wait:
                        elapsed = int(time.monotonic() - start)
                        print(f"[network] Connectivity restored after {elapsed}s.")
                    return True
            except OSError:
                continue

        elapsed = time.monotonic() - start
        if elapsed >= max_wait:
            print(f"[network] ⚠️ Timed out after {max_wait}s waiting for DNS/connectivity.")
            return False
        if not logged_wait:
            print("[network] Waiting for Wi-Fi / DNS connectivity...")
            logged_wait = True
        time.sleep(interval)


def _redact_key(text: str, key: str) -> str:
    return text.replace(key, "***") if key else text


def call_gemini_api(endpoint: str, body: dict, key: str = None, timeout: int = 35, max_attempts: int = 3) -> dict:
    apiKey = key or GEMINI_API_KEY
    if not apiKey:
        raise RuntimeError("GEMINI_API_KEY is not set.")
    url = f"{endpoint}?key={apiKey}"
    headers = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko)",
    }
    last_err = None

    for attempt in range(1, max_attempts + 1):
        # 1. Try requests
        try:
            resp = requests.post(url, headers=headers, json=body, timeout=timeout)
            if resp.status_code == 200:
                data = resp.json()
                if "error" not in data:
                    return data
                last_err = RuntimeError(f"Gemini API error: {data['error']}")
            else:
                last_err = RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
                print(f"[api] requests HTTP {resp.status_code} (attempt {attempt}/{max_attempts}), trying curl fallback...")
        except Exception as e:
            last_err = RuntimeError(_redact_key(str(e), apiKey))
            print(f"[api] requests error ({last_err}) (attempt {attempt}/{max_attempts}), trying curl fallback...")

        # 2. Robust curl fallback using HTTP/1.1
        cmd = [
            "curl", "--http1.1", "-s", "--max-time", str(timeout),
            "-X", "POST", url,
            "-H", "Content-Type: application/json",
            "-H", "User-Agent: Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko)",
            "-d", json.dumps(body)
        ]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 10)
            if res.returncode != 0:
                last_err = RuntimeError(f"curl exited with {res.returncode}: {_redact_key(res.stderr.strip(), apiKey)}")
            else:
                data = json.loads(res.stdout)
                if "error" not in data:
                    return data
                last_err = RuntimeError(f"Gemini API error: {data['error']}")
        except Exception as e:
            last_err = RuntimeError(_redact_key(str(e), apiKey))

        if attempt < max_attempts:
            wait = 2 * (2 ** (attempt - 1))
            print(f"[api] Attempt {attempt}/{max_attempts} failed ({last_err}); retrying in {wait}s...")
            time.sleep(wait)

    raise RuntimeError(f"Gemini API failed after {max_attempts} attempts: {last_err}")


# ─────────────────────────────────────────────────────────────────────────────
# 1. GENERATE DIVERSE QUOTE & HOOK (Anti-Repetition Enforced)
# ─────────────────────────────────────────────────────────────────────────────
def generate_quote(mode: str) -> dict:
    """Produce non-repetitive, high-converting Tamil wisdom with rotating thinkers."""
    hist = get_history()
    recent_authors = hist.get("authors", [])[-5:]
    recent_hooks   = hist.get("hooks", [])[-10:]

    roster = MORNING_ROSTER if mode == "morning" else EVENING_ROSTER

    # Filter out recent authors to guarantee variety
    candidates = [r for r in roster if r["author"] not in recent_authors[-2:]]
    if not candidates:
        candidates = roster
    target = random.choice(candidates)

    endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"

    blacklist_str = ", ".join(f'"{h}"' for h in recent_hooks if h)

    prompt = (
        f"You are a master Tamil YouTube Shorts scriptwriter.\n"
        f"Slot: {mode.upper()} SLOT\n"
        f"Target Thinker: {target['author']}\n"
        f"Topic Focus: {target['topic']}\n\n"
        f"CRITICAL ANTI-REPETITION RULE:\n"
        f"DO NOT use any of these recent hooks: [{blacklist_str}]\n"
        f"DO NOT repeat words like 'கவலைகளை இங்கேயே விட்டுவிடுங்கள்' or 'வெற்றி பெற காலையில் இதை நினையுங்கள்'.\n\n"
        "Requirements:\n"
        "1. hook: A fresh, punchy, high-CTR curiosity or emotional question in Tamil (4 to 7 words). Must make viewers pause scrolling.\n"
        "2. quote: Exactly 2 to 3 poetic, rhythmically phrased lines of genuine wisdom separated by | character.\n"
        "3. takeaway: A brief 3 to 5 word grounding thought.\n"
        "4. cta: A short spoken engagement call to action (e.g. 'இதை உங்கள் நண்பருடன் பகிர்ந்து கொள்ளுங்கள்', 'இது உங்கள் வாழ்வில் நடந்திருக்கிறதா? கமெண்ட் செய்யுங்கள்').\n\n"
        "Return ONLY valid JSON in this exact format:\n"
        '{"hook": "ஈர்க்கும் புதிய முதல் வரி", "quote": "வரி 1|வரி 2|வரி 3", "takeaway": "நிறைவு சிந்தனை", "cta": "கமெண்ட்/ஷேர் அழைப்பு"}'
    )

    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.95,
            "maxOutputTokens": 512,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    try:
        data_json = call_gemini_api(endpoint, body)
        raw = data_json["candidates"][0]["content"]["parts"][0]["text"].strip()
        data = json.loads(raw)
        data["author"] = target["author"]
        data["badge"] = target["badge"]
        data["quote"] = data["quote"].replace("|", "\n").strip()
        data["hook"] = data.get("hook", "").strip()
        data["takeaway"] = data.get("takeaway", "மனதில் ஆழமாய் பதிய வையுங்கள்.").strip()
        data["cta"] = data.get("cta", "உங்கள் கருத்தை கமெண்டில் சொல்லுங்கள்!").strip()

        # Check if hook accidentally repeated
        if not data["hook"] or data["hook"] in recent_hooks:
            raise ValueError("Hook repeated from recent history")

        print(f"[{mode}] Selected: {target['author']} ({target['badge']})")
        print(f"       Hook: {data['hook']}")
        print(f"       {data['quote']}")
        print(f"       Takeaway: {data['takeaway']}")
        print(f"       CTA: {data['cta']}")
        return data

    except Exception as e:
        print(f"[{mode}] Gemini generation note ({e}), picking fresh curated fallback...")
        fb_key = f"{target['author']}_{mode}"
        if fb_key in CURATED_FALLBACKS:
            chosen = CURATED_FALLBACKS[fb_key].copy()
        else:
            chosen = list(CURATED_FALLBACKS.values())[0].copy()
        print(f"[{mode}] Fallback: {chosen['author']} | Hook: {chosen['hook']}")
        return chosen


# ─────────────────────────────────────────────────────────────────────────────
# 2. GENERATE VOICE (Gemini 3.8 Flash TTS with Edge-TTS Fallback)
# ─────────────────────────────────────────────────────────────────────────────
def generate_voice(hook: str, quote: str, author: str, takeaway: str, cta: str, out_path: Path) -> Path:
    """Generate human-like Tamil speech with natural hook & engagement cadence."""
    clean_quote = quote.replace("\n", ", ")
    spoken_text = f"{hook}... {clean_quote}. — {author}. {takeaway} {cta}"

    # Try Google Gemini 3.8 Flash TTS first
    try:
        print("[voice] Generating audio with Gemini 3.8 Flash TTS (Charon voice)...")
        endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-tts:generateContent"
        body = {
            "contents": [{"parts": [{"text": spoken_text}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {
                            "voiceName": "Charon"
                        }
                    }
                }
            }
        }
        res_json = call_gemini_api(endpoint, body, timeout=45)
        audio_base64 = res_json["candidates"][0]["content"]["parts"][0]["inlineData"]["data"]
        audio_bytes = base64.b64decode(audio_base64)
        if len(audio_bytes) < 1024:
            raise RuntimeError(f"Gemini TTS returned unexpectedly small audio ({len(audio_bytes)} bytes)")
        wav_path = out_path.with_suffix(".wav")
        wav_path.write_bytes(audio_bytes)
        print(f"[voice] ✅ Gemini TTS generated → {wav_path}")
        return wav_path
    except Exception as e:
        print(f"[voice] Gemini TTS error: {e}. Falling back to Edge-TTS...")

    # Fallback to Edge-TTS (ta-IN-ValluvarNeural) with retries & atomic write
    print("[voice] Falling back to Microsoft Neural TTS (Valluvar)...")
    clean_spoken = spoken_text.replace("—", "").replace("...", ", ")
    mp3_path = out_path.with_suffix(".mp3")
    tmp_path = out_path.with_suffix(".mp3.part")

    async def _edge_synthesise():
        comm = edge_tts.Communicate(clean_spoken, voice="ta-IN-ValluvarNeural", rate="-2%")
        await comm.save(str(tmp_path))

    last_err = None
    for attempt in range(1, 4):
        try:
            tmp_path.unlink(missing_ok=True)
            asyncio.run(_edge_synthesise())
            if not tmp_path.exists() or tmp_path.stat().st_size < 1024:
                raise RuntimeError("Edge-TTS produced empty or truncated audio")
            tmp_path.replace(mp3_path)
            print(f"[voice] ✅ Edge-TTS generated → {mp3_path}")
            return mp3_path
        except Exception as e:
            last_err = e
            tmp_path.unlink(missing_ok=True)
            if attempt < 3:
                wait = 2 * (2 ** (attempt - 1))
                print(f"[voice] Edge-TTS attempt {attempt}/3 failed ({e}); retrying in {wait}s...")
                time.sleep(wait)

    raise RuntimeError(f"Both Gemini TTS and Edge-TTS failed: {last_err}")


# ─────────────────────────────────────────────────────────────────────────────
# 3. 2-PHASE HTML POSTERS (Pattern Interrupt + Engagement Footer)
# ─────────────────────────────────────────────────────────────────────────────
def _build_hook_html(hook: str, badge: str, theme: dict, mode: str) -> str:
    """Phase 1: Massive high-contrast Center Hook that stops the thumb scroll."""
    sub_text = "10 வினாடி அமைதியாய் கேளுங்கள் 🎧" if mode == "morning" else "மனதில் பாரமா? 10 வினாடி கேளுங்கள் 🌙"

    return f"""<!DOCTYPE html>
<html lang="ta">
<head>
<meta charset="UTF-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+Tamil:wght@700;800;900&family=Noto+Sans+Tamil:wght@600;700;800&display=swap" rel="stylesheet">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  body {{
    width: 1080px;
    height: 1920px;
    overflow: hidden;
    background: {theme['bg']};
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-family: 'Noto Serif Tamil', 'Tamil MN', 'Tamil Sangam MN', serif;
    position: relative;
  }}

  body::before {{
    content: '';
    position: absolute;
    inset: 0;
    background: radial-gradient(circle 600px at 50% 50%, {theme['glow']} 0%, transparent 75%);
    pointer-events: none;
  }}

  /* Center Attention Box */
  .hook-box {{
    width: 940px;
    padding: 85px 65px;
    background: {theme['card_bg']};
    border: 2.5px solid {theme['accent']};
    border-radius: 48px;
    backdrop-filter: blur(30px);
    -webkit-backdrop-filter: blur(30px);
    text-align: center;
    box-shadow: 0 40px 100px rgba(0, 0, 0, 0.75), 0 0 50px {theme['glow']};
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 32px;
  }}

  .badge {{
    padding: 14px 42px;
    background: rgba(255, 255, 255, 0.15);
    border: 1.5px solid {theme['accent']};
    border-radius: 50px;
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
    font-size: 32px;
    font-weight: 700;
    color: {theme['accent']};
    letter-spacing: 1.5px;
    box-shadow: 0 0 25px {theme['glow']};
  }}

  .hook-text {{
    font-size: 78px;
    font-weight: 900;
    color: #ffffff;
    line-height: 1.45;
    text-shadow: 0 4px 28px rgba(0, 0, 0, 0.9), 0 0 35px {theme['glow']};
    word-break: keep-all;
  }}

  .divider {{
    width: 120px;
    height: 4px;
    background: {theme['accent']};
    border-radius: 4px;
    box-shadow: 0 0 20px {theme['glow']};
  }}

  .sub {{
    font-size: 34px;
    color: {theme['accent']};
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
    font-weight: 700;
    letter-spacing: 1px;
  }}

  .brand {{
    position: absolute;
    bottom: 130px;
    font-size: 28px;
    color: rgba(255, 255, 255, 0.6);
    letter-spacing: 3px;
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
  }}
</style>
</head>
<body>
  <div class="hook-box">
    <div class="badge">{badge}</div>
    <div class="hook-text">&ldquo;{hook}&rdquo;</div>
    <div class="divider"></div>
    <div class="sub">{sub_text}</div>
  </div>

  <div class="brand">மெய்ப்பொருள் இசை | Meypporul Isai</div>
</body>
</html>"""


def _build_quote_html(quote: str, author: str, badge: str, theme: dict) -> str:
    """Phase 2: Elegant Quote Card with engagement footer."""
    lines = [l.strip() for l in quote.split("\n") if l.strip()]
    lines_html = "".join(f'<div class="quote-line">{line}</div>' for line in lines)

    return f"""<!DOCTYPE html>
<html lang="ta">
<head>
<meta charset="UTF-8">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Noto+Serif+Tamil:wght@600;700;800&family=Noto+Sans+Tamil:wght@500;700&display=swap" rel="stylesheet">
<style>
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}

  body {{
    width: 1080px;
    height: 1920px;
    overflow: hidden;
    background: {theme['bg']};
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    font-family: 'Noto Serif Tamil', 'Tamil MN', 'Tamil Sangam MN', serif;
    position: relative;
  }}

  body::before {{
    content: '';
    position: absolute;
    inset: 0;
    background: radial-gradient(circle 540px at 50% 50%, {theme['glow']} 0%, transparent 75%);
    pointer-events: none;
  }}

  /* Top Topic Badge */
  .top-pill {{
    position: absolute;
    top: 130px;
    padding: 14px 42px;
    background: rgba(255, 255, 255, 0.12);
    border: 1.5px solid {theme['accent']};
    border-radius: 50px;
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
    font-size: 28px;
    font-weight: 700;
    color: {theme['accent']};
    letter-spacing: 1.5px;
    box-shadow: 0 0 20px {theme['glow']};
  }}

  /* Central Quote Card */
  .card {{
    width: 920px;
    padding: 85px 65px 75px;
    background: {theme['card_bg']};
    border: 1.8px solid {theme['border']};
    border-radius: 46px;
    backdrop-filter: blur(28px);
    -webkit-backdrop-filter: blur(28px);
    text-align: center;
    box-shadow: 0 35px 90px rgba(0, 0, 0, 0.65);
    position: relative;
  }}

  .quote-mark {{
    font-size: 135px;
    color: {theme['accent']};
    line-height: 0.5;
    margin-bottom: 35px;
    display: block;
    font-family: Georgia, serif;
    opacity: 0.95;
    text-shadow: 0 0 35px {theme['glow']};
  }}

  .quote-line {{
    font-size: 64px;
    font-weight: 700;
    color: {theme['text']};
    line-height: 1.7;
    text-shadow: 0 3px 22px rgba(0, 0, 0, 0.75);
    margin: 10px 0;
    word-break: keep-all;
  }}

  .divider {{
    width: 96px;
    height: 3.5px;
    background: {theme['accent']};
    margin: 45px auto 35px;
    border-radius: 4px;
    opacity: 0.85;
    box-shadow: 0 0 16px {theme['glow']};
  }}

  .author {{
    font-size: 48px;
    font-weight: 800;
    color: {theme['accent']};
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
    letter-spacing: 1px;
    text-shadow: 0 0 25px {theme['glow']};
  }}

  /* Engagement Footer */
  .engagement-footer {{
    margin-top: 35px;
    padding-top: 25px;
    border-top: 1px solid rgba(255, 255, 255, 0.12);
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
    font-size: 26px;
    color: rgba(255, 255, 255, 0.65);
    display: flex;
    justify-content: center;
    gap: 25px;
  }}

  .brand {{
    position: absolute;
    bottom: 120px;
    font-size: 26px;
    color: rgba(255, 255, 255, 0.55);
    letter-spacing: 3px;
    font-family: 'Noto Sans Tamil', 'Tamil Sangam MN', 'Tamil MN', sans-serif;
    font-weight: 500;
  }}
</style>
</head>
<body>
  <div class="top-pill">{badge}</div>

  <div class="card">
    <span class="quote-mark">&ldquo;</span>
    {lines_html}
    <div class="divider"></div>
    <div class="author">— {author}</div>
    <div class="engagement-footer">
      <span>💬 கமெண்ட் செய்யுங்கள்</span>
      <span>•</span>
      <span>📲 ஷேர் செய்யுங்கள்</span>
    </div>
  </div>

  <div class="brand">மெய்ப்பொருள் இசை | Meypporul Isai</div>
</body>
</html>"""


def _render_poster_html(page, html: str, out_path: Path):
    """Render HTML to PNG, falling back gracefully if Google Fonts CDN is slow."""
    try:
        page.set_content(html, wait_until="networkidle", timeout=15000)
    except Exception:
        page.set_content(html, wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(400)
    page.screenshot(path=str(out_path))


def create_posters(hook: str, quote: str, author: str, badge: str, theme: dict, mode: str, hook_path: Path, quote_path: Path):
    """Render both Phase 1 and Phase 2 posters in one Chromium session."""
    hook_html = _build_hook_html(hook, badge, theme, mode)
    quote_html = _build_quote_html(quote, author, badge, theme)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        try:
            page = browser.new_page(viewport={"width": VIDEO_WIDTH, "height": VIDEO_HEIGHT})
            _render_poster_html(page, hook_html, hook_path)
            _render_poster_html(page, quote_html, quote_path)
        finally:
            browser.close()

    print(f"[posters] ✅ Saved Hook ({hook_path.name}) & Quote ({quote_path.name})")


# ─────────────────────────────────────────────────────────────────────────────
# 4. ASSEMBLE 2-PHASE CINEMATIC VIDEO (Dual-Zoom Motion + Bell + BGM)
# ─────────────────────────────────────────────────────────────────────────────
def _get_bgm_track() -> Path:
    """Select a meditation ambient audio track for the BGM layer."""
    tracks = list(BGM_DIR.glob("*.wav")) + list(BGM_DIR.glob("*.mp3"))
    if tracks:
        return random.choice(tracks)
    return None


def create_video(hook_img: Path, quote_img: Path, audio_path: Path, out_path: Path) -> Path:
    """
    Renders 2-phase high-retention video:
      - Phase 1 (0.0s – 2.2s): Dramatic Ken Burns slow-zoom on bold Center Hook
      - Audio Chime at t=0.0s to physically halt thumb scroll
      - Crossfade transition (xfade) to Phase 2 (Quote Card) at t=2.0s
      - Ambient meditation background music layer (-22dB)
      - Tight loop ending (zero dead air silence)
    """
    probe_cmd = [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(audio_path)
    ]
    probe_res = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
    voice_dur = float(probe_res.stdout.strip())

    total_dur = voice_dur + 0.3
    fps = 30

    hook_dur = 2.4
    quote_dur = total_dur - (hook_dur - 0.5)

    hook_frames = int(hook_dur * fps)
    quote_frames = int(quote_dur * fps)

    bgm_path = _get_bgm_track()
    has_chime = CHIME_FILE.exists()

    video_filter = (
        f"[0:v]scale=1080*2:-1,zoompan=z='min(zoom+0.0011,1.08)':d={hook_frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps}[hv];"
        f"[1:v]scale=1080*2:-1,zoompan=z='min(zoom+0.0004,1.06)':d={quote_frames}:"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps={fps}[qv];"
        f"[hv][qv]xfade=transition=fade:duration=0.5:offset=1.9,trim=duration={total_dur}[v]"
    )

    inputs = [
        "-loop", "1", "-i", str(hook_img),
        "-loop", "1", "-i", str(quote_img),
        "-i", str(audio_path),
    ]

    audio_inputs = ["[2:a]volume=1.0[voice]"]
    mix_sources = ["[voice]"]
    input_idx = 3

    if bgm_path:
        print(f"[video] Layering ambient BGM: {bgm_path.name}")
        inputs.extend(["-stream_loop", "-1", "-i", str(bgm_path)])
        audio_inputs.append(f"[{input_idx}:a]volume=0.18,afade=t=out:st={total_dur - 0.8:.2f}:d=0.8[bgm]")
        mix_sources.append("[bgm]")
        input_idx += 1

    if has_chime:
        print("[video] Layering instant scroll-stopper chime at 0.0s")
        inputs.extend(["-i", str(CHIME_FILE)])
        audio_inputs.append(f"[{input_idx}:a]volume=0.75[bell]")
        mix_sources.append("[bell]")
        input_idx += 1

    audio_filter = "; ".join(audio_inputs) + f"; {''.join(mix_sources)}amix=inputs={len(mix_sources)}:duration=first:dropout_transition=2[a]"
    filter_complex = f"{video_filter}; {audio_filter}"

    cmd = [
        "ffmpeg", "-y",
        *inputs,
        "-filter_complex", filter_complex,
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264",
        "-preset", "fast",
        "-crf", "19",
        "-c:a", "aac",
        "-b:a", "192k",
        "-pix_fmt", "yuv420p",
        "-t", str(total_dur),
        "-movflags", "+faststart",
        str(out_path),
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print("ffmpeg error:", result.stderr[-1000:])
        raise RuntimeError("ffmpeg failed to render 2-phase video")

    print(f"[video] ✅ Rendered 2-phase video with Hook Pattern Interrupt & Chime ({total_dur:.1f}s) → {out_path}")
    return out_path


# ─────────────────────────────────────────────────────────────────────────────
# 5. GENERATE YOUTUBE METADATA (High-CTR, Never Duplicate)
# ─────────────────────────────────────────────────────────────────────────────
def generate_youtube_metadata(hook: str, quote: str, author: str, badge: str, mode: str) -> dict:
    endpoint = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    slot_desc = "Daily Morning Wisdom & Motivation" if mode == "morning" else "Stress Relief & Evening Wisdom"
    author_tag = author.replace(" ", "")

    prompt = (
        f'YouTube Shorts Tamil channel.\nThinker: {author}\nBadge: {badge}\nHook: "{hook}"\nQuote: "{quote}"\nSlot: {slot_desc}\n\n'
        "Generate high-CTR, algorithm-friendly, engaging metadata for YouTube Shorts.\n"
        "Title requirements:\n"
        "- Must combine the Hook or strong emotion + Author + #Shorts.\n"
        "- Under 60 characters for mobile display.\n"
        "- Clean Tamil phrasing that makes people want to click.\n"
        "Return ONLY valid JSON:\n"
        '{"title": "<High CTR Tamil title with #Shorts>", '
        f'"description": "<2 concise Tamil paragraphs explaining the life wisdom, quote text, author, hashtags #Shorts #தமிழ் #TamilQuotes #MeypporulIsai #{author_tag}>", '
        f'"tags": ["shorts", "tamil quotes", "தமிழ்", "motivation", "meypporul isai", "{author.lower()}"]}}'
    )

    body = {
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.8,
            "maxOutputTokens": 1024,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    import re
    try:
        data_json = call_gemini_api(endpoint, body, timeout=30)
        raw = data_json["candidates"][0]["content"]["parts"][0]["text"].strip()
        raw = re.sub(r"^```[a-z]*\n?", "", raw)
        raw = re.sub(r"\n?```$", "", raw)
        m = re.search(r"\{.*\}", raw, re.DOTALL)
        if m:
            raw = m.group(0)
        meta = json.loads(raw)
        print(f"[meta] title: {meta['title']}")
        return meta
    except Exception as e:
        print(f"[meta] Gemini metadata note ({e}), using dynamic fallback template...")
        meta = {
            "title": f"{hook} — {author} #Shorts",
            "description": f"{hook}\n\n{quote}\n— {author}\n\n#Shorts #தமிழ் #TamilQuotes #MeypporulIsai #{author_tag} #wisdom",
            "tags": ["shorts", "tamil quotes", "தமிழ்", "mindfulness", "motivation", "meypporul isai", author.lower()],
        }
        print(f"[meta] title (fallback): {meta['title']}")
        return meta


# ─────────────────────────────────────────────────────────────────────────────
# 6. UPLOAD TO YOUTUBE
# ─────────────────────────────────────────────────────────────────────────────
def _get_youtube_service():
    creds = None
    if TOKEN_FILE.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            last_refresh_err = None
            for attempt in range(1, 4):
                try:
                    creds.refresh(Request())
                    last_refresh_err = None
                    break
                except Exception as e:
                    last_refresh_err = e
                    # Don't retry permanent OAuth invalid_grant errors
                    if "invalid_grant" in str(e).lower():
                        break
                    if attempt < 3:
                        time.sleep(2 * attempt)
            if last_refresh_err is not None:
                print(f"[oauth] Token refresh failed ({last_refresh_err})")
                creds = None

        if not creds or not creds.valid:
            if not CLIENT_SECRETS_FILE.exists():
                raise FileNotFoundError(f"client_secrets.json not found at {CLIENT_SECRETS_FILE}")
            if not sys.stdin.isatty():
                raise RuntimeError(
                    "YouTube OAuth token is missing or expired and cannot run interactive browser auth in background. "
                    "Run auth_youtube.py manually to refresh token.json."
                )
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRETS_FILE), SCOPES)
            creds = flow.run_local_server(port=0)

        TOKEN_FILE.write_text(creds.to_json())

    # googleapiclient.http.build_http() removes 308 from redirect_codes because
    # YouTube resumable uploads use HTTP 308 (without a Location header) for chunks.
    http_client = httplib2.Http(timeout=120)
    http_client.redirect_codes = http_client.redirect_codes - {308}
    authed_http = google_auth_httplib2.AuthorizedHttp(creds, http=http_client)
    return build("youtube", "v3", http=authed_http)


def upload_to_youtube(video_path: Path, meta: dict, max_attempts: int = 3) -> str:
    body = {
        "snippet": {
            "title":       meta["title"],
            "description": meta["description"],
            "tags":        meta.get("tags", []),
            "categoryId":  "26",
        },
        "status": {
            "privacyStatus":           "public",
            "selfDeclaredMadeForKids": False,
        },
    }

    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            youtube = _get_youtube_service()
            media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=4 * 1024 * 1024)
            request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
            response = None

            print(f"[upload] uploading to YouTube (attempt {attempt}/{max_attempts})...")
            while response is None:
                status, response = request.next_chunk(num_retries=5)
                if status:
                    pct = int(status.progress() * 100)
                    print(f"[upload] {pct}% uploaded...")

            video_url = f"https://youtu.be/{response['id']}"
            print(f"[upload] ✅ Live at → {video_url}")
            return video_url
        except HttpError as e:
            last_err = e
            if e.resp.status not in (429, 500, 502, 503, 504):
                raise
        except (TimeoutError, BrokenPipeError, ConnectionResetError, OSError, ssl.SSLError, httplib2.HttpLib2Error) as e:
            last_err = e

        if attempt < max_attempts:
            wait = 5 * attempt
            print(f"[upload] Transient upload error ({last_err}); retrying in {wait}s...")
            time.sleep(wait)

    raise RuntimeError(f"YouTube upload failed after {max_attempts} attempts: {last_err}")


try:
    from notify_email import send_failure_email, flush_pending_alerts
except ImportError:
    def send_failure_email(subject: str, body: str, recipient: str = None, queue_if_offline: bool = True) -> bool:
        return False
    def flush_pending_alerts() -> int:
        return 0

try:
    from facebook_uploader import is_facebook_configured, upload_to_facebook_reel
except ImportError:
    def is_facebook_configured() -> bool:
        return False
    def upload_to_facebook_reel(video_path: Path, description: str, title: str = "", timeout: int = 120) -> str:
        raise RuntimeError("facebook_uploader module not available")


# ─────────────────────────────────────────────────────────────────────────────
# MAIN PIPELINE
# ─────────────────────────────────────────────────────────────────────────────
def _find_today_published(mode: str) -> str | None:
    """Return an existing YouTube URL if this slot (today + mode) was already published."""
    today_prefix = datetime.datetime.now().strftime("%Y%m%d")
    for f in sorted(OUTPUT_DIR.glob(f"log_{today_prefix}_*.json"), reverse=True):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            if data.get("mode") == mode and data.get("youtube_url"):
                return data["youtube_url"]
        except Exception:
            continue
    return None


def _save_log(log_path: Path, log_data: dict):
    log_path.write_text(json.dumps(log_data, indent=2, ensure_ascii=False), encoding="utf-8")


def _cleanup_run_media(log_data: dict, log_path: Path, media_paths: list[Path], keep_media: bool = False):
    """Delete rendered video/audio/poster files once all enabled uploads succeed."""
    if keep_media:
        return
    if os.environ.get("CLEANUP_AFTER_UPLOAD", "true").strip().lower() in ("0", "false", "no", "off"):
        return

    insta_creds = SCRIPT_DIR / "instagram_credentials.json"
    insta_enabled = os.environ.get("ENABLE_INSTAGRAM", "true").strip().lower() not in ("0", "false", "no", "off")
    insta_pending = insta_enabled and insta_creds.exists() and not log_data.get("instagram_url")
    fb_pending = is_facebook_configured() and not log_data.get("facebook_url")
    if not log_data.get("youtube_url") or insta_pending or fb_pending:
        return

    freed_bytes = 0
    removed = []
    for p in media_paths:
        if p and p.exists():
            try:
                freed_bytes += p.stat().st_size
                p.unlink()
                removed.append(p.name)
            except Exception as e:
                print(f"[cleanup] ⚠️ Could not remove {p.name}: {e}")

    if removed:
        log_data["media_cleaned"] = True
        _save_log(log_path, log_data)
        print(f"[cleanup] 🧹 Removed {len(removed)} media file(s) ({freed_bytes / (1024 * 1024):.2f} MB freed): {', '.join(removed)}")


def _build_social_caption(hook: str, quote: str, author: str, mode: str) -> str:
    tag = "#காலைசிந்தனை #morningmotivation" if mode == "morning" else "#மனஅமைதி #stressrelief"
    author_tag = author.replace(" ", "")
    return f"{hook}\n\n{quote}\n— {author}\n\n#tamilquotes #tamil #motivation #quotes #reels #tamilsongs #tamilstatus #wisdom #shorts #meypporulisai #{author_tag} {tag}"


def _upload_facebook_step(mp4_path: Path, hook: str, quote: str, author: str, mode: str, title: str, log_data: dict, log_path: Path, ts: str):
    """Upload the video to Facebook Page Reels when configured and enabled."""
    if not is_facebook_configured():
        print("[facebook] ℹ️ Disabled or not configured; skipping upload.")
        return

    caption = _build_social_caption(hook, quote, author, mode)
    try:
        print("[facebook] uploading Reel to Facebook Page...")
        fb_url = upload_to_facebook_reel(mp4_path, description=caption, title=title)
        log_data["facebook_url"] = fb_url
        log_data.pop("facebook_error", None)
        _save_log(log_path, log_data)
        print(f"\n🎉 Facebook Reel live: {fb_url}\n")
    except Exception as e:
        log_data["facebook_error"] = str(e)
        _save_log(log_path, log_data)
        print(f"\n⚠️ Facebook upload failed: {e}\n")
        send_failure_email(
            subject=f"⚠️ Facebook Reel Upload Failed ({mode.upper()}) | {ts}",
            body=(
                f"Uploading to Facebook Page Reels failed.\n\n"
                f"Timestamp: {ts}\n"
                f"Mode: {mode}\n"
                f"Title: {title}\n"
                f"Error: {e}\n\n"
                f"Video File: {mp4_path}\n"
                f"Log File: {log_path}\n"
            ),
        )


def _upload_instagram_bounded(mp4_path: Path, caption: str, quote_img: Path, timeout_secs: int = 180) -> tuple[str | None, str | None]:
    """Run Instagram upload in a bounded subprocess so network/libcurl stalls never hang the pipeline."""
    uploader = SCRIPT_DIR / "instagram_uploader.py"
    cmd = [sys.executable, "-u", str(uploader), str(mp4_path), str(quote_img), caption]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_secs)
    except subprocess.TimeoutExpired:
        return None, f"Instagram upload timed out after {timeout_secs}s"

    combined = "\n".join(part for part in (res.stdout.strip(), res.stderr.strip()) if part)
    if combined:
        print(combined)

    if res.returncode == 0:
        for line in reversed(res.stdout.splitlines()):
            if line.startswith("Done:"):
                url = line.split("Done:", 1)[1].strip()
                if url:
                    return url, None
        m = re.search(r"https://www\.instagram\.com/reel/[^\s]+", combined)
        if m:
            return m.group(0), None
        return None, "Instagram uploader exited 0 without returning a Reel URL"

    err_lines = [l.strip() for l in combined.splitlines() if l.strip()]
    return None, (err_lines[-1] if err_lines else f"instagram_uploader exited with code {res.returncode}")


def _run_pipeline(args, mode: str):
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    theme_pool = MORNING_THEMES if mode == "morning" else EVENING_THEMES
    theme = random.choice(theme_pool)

    print(f"\n{'='*66}")
    print(f"  YouTube Quote Bot v6.0 [Diversity Engine: {mode.upper()}] | {ts}")
    print(f"  Theme: {theme['name']}")
    print(f"{'='*66}\n")

    # Wait for Wi-Fi / DNS if launched immediately after Mac wake from sleep
    if not wait_for_network():
        err = RuntimeError("No internet / DNS connectivity after waiting 180s")
        if not args.dry_run:
            send_failure_email(
                subject=f"⚠️ YouTube Quote Bot Offline ({mode.upper()}) | {ts}",
                body=(
                    f"The YouTube Quote Bot could not reach the internet after 180s.\n\n"
                    f"Timestamp: {ts}\n"
                    f"Mode: {mode}\n"
                    f"Error: {err}\n"
                    f"Logs: {OUTPUT_DIR / f'cron_{mode}.log'}\n"
                ),
            )
        raise err

    try:
        # 1. Non-repetitive Quote & Hook
        quote_data = generate_quote(mode)
        hook     = quote_data["hook"]
        quote    = quote_data["quote"]
        author   = quote_data["author"]
        badge    = quote_data.get("badge", "✨ தத்துவ முத்துக்கள்")
        takeaway = quote_data.get("takeaway", "இதை மனதில் எப்போதும் நிலைநிறுத்துங்கள்.")
        cta      = quote_data.get("cta", "உங்கள் கருத்தை கமெண்டில் சொல்லுங்கள்!")

        # 2. Posters: Phase 1 (Center Hook) and Phase 2 (Quote Card)
        hook_img = OUTPUT_DIR / f"hook_{ts}.png"
        quote_img = OUTPUT_DIR / f"quote_{ts}.png"
        create_posters(hook, quote, author, badge, theme, mode, hook_img, quote_img)

        # 3. Voice (Hook + Quote + Author + Takeaway + CTA)
        voice_path = OUTPUT_DIR / f"voice_{ts}.wav"
        actual_voice_path = generate_voice(hook, quote, author, takeaway, cta, voice_path)

        # 4. Cinematic 2-Phase Video (Center Hook -> Quote Card + Bell + BGM)
        mp4_path = OUTPUT_DIR / f"video_{ts}.mp4"
        create_video(hook_img, quote_img, actual_voice_path, mp4_path)

        # 5. Metadata
        meta = generate_youtube_metadata(hook, quote, author, badge, mode)
    except Exception as e:
        if not args.dry_run:
            send_failure_email(
                subject=f"⚠️ YouTube Quote Bot Failed ({mode.upper()}) | {ts}",
                body=(
                    f"The YouTube Quote Bot pipeline failed before reaching YouTube upload.\n\n"
                    f"Timestamp: {ts}\n"
                    f"Mode: {mode}\n"
                    f"Error: {e}\n\n"
                    f"Logs: {OUTPUT_DIR / f'cron_{mode}.log'}\n"
                ),
            )
        raise

    if args.dry_run:
        print("\n[dry-run] ✅ Skipping history update, YouTube upload, and Instagram upload.")
        return

    # Record history to permanently eliminate duplicates
    record_history(author, hook, meta.get("title", ""))

    # Save log immediately once video & metadata are ready so dashboard/retries never lose a run
    log_path = OUTPUT_DIR / f"log_{ts}.json"
    log_data = {
        "timestamp": ts,
        "mode": mode,
        "theme": theme["name"],
        "badge": badge,
        "hook": hook,
        "quote": quote,
        "author": author,
        "takeaway": takeaway,
        "cta": cta,
        "title": meta.get("title", ""),
        "hook_image": str(hook_img),
        "quote_image": str(quote_img),
        "audio": str(actual_voice_path),
        "video": str(mp4_path),
        "youtube_url": None,
        "facebook_url": None,
        "instagram_url": None,
    }
    _save_log(log_path, log_data)

    # 6. Upload to YouTube
    try:
        url = upload_to_youtube(mp4_path, meta)
        log_data["youtube_url"] = url
        _save_log(log_path, log_data)
        print(f"\n🎉 YouTube Shorts live: {url}\n")
    except Exception as e:
        print(f"\n⚠️ YouTube upload skipped: {e}\n")
        url = None
        log_data["youtube_error"] = str(e)
        _save_log(log_path, log_data)
        send_failure_email(
            subject=f"⚠️ YouTube Video Upload Failed ({mode.upper()}) | {ts}",
            body=(
                f"Video was generated, but uploading to YouTube failed.\n\n"
                f"Timestamp: {ts}\n"
                f"Mode: {mode}\n"
                f"Title: {meta.get('title', '')}\n"
                f"Author: {author}\n"
                f"Error: {e}\n\n"
                f"Video File: {mp4_path}\n"
                f"Log File: {log_path}\n"
                f"You can retry the upload from the Bot Dashboard (http://localhost:5050).\n"
            ),
        )

    # 7. Upload to Facebook Page Reels (if enabled)
    if not log_data.get("facebook_url"):
        _upload_facebook_step(mp4_path, hook, quote, author, mode, meta.get("title", ""), log_data, log_path, ts)

    # 8. Upload to Instagram Reels (bounded subprocess so libcurl never hangs)
    insta_url = None
    insta_creds = SCRIPT_DIR / "instagram_credentials.json"
    insta_enabled = os.environ.get("ENABLE_INSTAGRAM", "true").strip().lower() not in ("0", "false", "no", "off")
    if not insta_enabled:
        print("[instagram] ℹ️ Disabled (ENABLE_INSTAGRAM=false); skipping upload.")
    elif insta_creds.exists():
        caption = _build_social_caption(hook, quote, author, mode)
        insta_url, insta_err = _upload_instagram_bounded(mp4_path, caption, quote_img, timeout_secs=180)
        if insta_url:
            log_data["instagram_url"] = insta_url
            log_data.pop("instagram_error", None)
            print(f"\n🎉 Instagram Reel live: {insta_url}\n")
        else:
            log_data["instagram_error"] = insta_err
            print(f"\n⚠️ Instagram upload failed: {insta_err}\n")
        _save_log(log_path, log_data)
    else:
        print(f"[instagram] ℹ️ Skipped: create {insta_creds.name} to auto-publish to Instagram.")

    _cleanup_run_media(
        log_data,
        log_path,
        [mp4_path, actual_voice_path, hook_img, quote_img],
        keep_media=getattr(args, "keep_media", False),
    )

    print(f"[log] saved → {log_path}")


def _retry_from_log(log_path: Path, keep_media: bool = False):
    """Retry uploading an existing rendered video described by log_path."""
    if not log_path.exists():
        raise FileNotFoundError(f"Log file not found: {log_path}")

    log_data = json.loads(log_path.read_text(encoding="utf-8"))
    mode = log_data.get("mode", "auto")
    ts = log_data.get("timestamp", log_path.stem.replace("log_", ""))
    mp4_path = Path(log_data.get("video", ""))
    if not mp4_path.exists():
        raise FileNotFoundError(f"Rendered video missing for retry: {mp4_path}")

    hook = log_data.get("hook", "")
    quote = log_data.get("quote", "")
    author = log_data.get("author", "")
    badge = log_data.get("badge", "✨ தத்துவ முத்துக்கள்")

    if not log_data.get("youtube_url"):
        meta = generate_youtube_metadata(hook, quote, author, badge, mode)
        url = upload_to_youtube(mp4_path, meta)
        log_data["youtube_url"] = url
        log_data.pop("youtube_error", None)
        _save_log(log_path, log_data)
        print(f"\n🎉 YouTube Shorts live (retry): {url}\n")

    if not log_data.get("facebook_url"):
        _upload_facebook_step(mp4_path, hook, quote, author, mode, log_data.get("title", ""), log_data, log_path, ts)

    insta_creds = SCRIPT_DIR / "instagram_credentials.json"
    insta_enabled = os.environ.get("ENABLE_INSTAGRAM", "true").strip().lower() not in ("0", "false", "no", "off")
    if insta_enabled and insta_creds.exists() and not log_data.get("instagram_url"):
        quote_img = Path(log_data.get("quote_image") or log_data.get("image") or "")
        caption = _build_social_caption(hook, quote, author, mode)
        insta_url, insta_err = _upload_instagram_bounded(mp4_path, caption, quote_img, timeout_secs=180)
        if insta_url:
            log_data["instagram_url"] = insta_url
            log_data.pop("instagram_error", None)
        else:
            log_data["instagram_error"] = insta_err
        _save_log(log_path, log_data)

    media_paths = [
        mp4_path,
        Path(log_data.get("audio", "")) if log_data.get("audio") else None,
        Path(log_data.get("hook_image", "")) if log_data.get("hook_image") else None,
        Path(log_data.get("quote_image") or log_data.get("image") or "") if (log_data.get("quote_image") or log_data.get("image")) else None,
    ]
    _cleanup_run_media(log_data, log_path, [p for p in media_paths if p], keep_media=keep_media)
    print(f"[retry] done for {log_path.name} (ts={ts})")


def main():
    parser = argparse.ArgumentParser(description="YouTube Tamil Quote Shorts Generator")
    parser.add_argument("--mode", choices=["morning", "evening", "auto"], default="auto",
                        help="Content theme: 'morning' (6am wisdom) or 'evening' (5pm stress relief)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Generate posters, audio, video, and metadata without uploading or updating history")
    parser.add_argument("--force", action="store_true",
                        help="Run even if today's slot already published to YouTube")
    parser.add_argument("--keep-media", action="store_true",
                        help="Keep generated video/audio/poster files after successful upload")
    parser.add_argument("--retry-log", default=None,
                        help="Retry uploading an already-rendered video from a log_*.json file")
    args = parser.parse_args()

    if args.retry_log:
        _retry_from_log(Path(args.retry_log), keep_media=args.keep_media)
        return

    # Determine mode if auto
    if args.mode == "auto":
        IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
        hour = datetime.datetime.now(IST).hour
        mode = "morning" if 4 <= hour < 14 else "evening"
    else:
        mode = args.mode

    if args.dry_run:
        _run_pipeline(args, mode)
        return

    lock_path = OUTPUT_DIR / ".pipeline.lock"
    with open(lock_path, "w") as lock_file:
        try:
            fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            print("[lock] Another pipeline instance is currently running; waiting for it to finish...")
            fcntl.flock(lock_file, fcntl.LOCK_EX)

        if not args.force:
            existing_url = _find_today_published(mode)
            if existing_url:
                print(f"[skip] {mode.upper()} video already published today → {existing_url} (use --force to override)")
                return

        _run_pipeline(args, mode)


if __name__ == "__main__":
    main()
