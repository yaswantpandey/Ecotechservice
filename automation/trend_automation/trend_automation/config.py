import os
import re
from pathlib import Path

from dotenv import dotenv_values, load_dotenv

_BASE_DIR = Path(__file__).resolve().parent
load_dotenv(_BASE_DIR / ".env")


def env(name, default=""):
    return os.getenv(name, default).strip()


def _workspace_eleven_key():
    key = env("ELEVENLABS_API_KEY")
    if key:
        return key
    # Fallback to sibling cybersecurityAivideo/.env if present in the same workspace
    sibling_env = _BASE_DIR.parents[2] / "cybersecurityAivideo" / ".env"
    if sibling_env.exists():
        return (dotenv_values(sibling_env).get("ELEVENLABS_API_KEY") or "").strip()
    return ""


GEMINI_API_KEY = env("GEMINI_API_KEY")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-2.5-flash")
GEMINI_IMAGE_MODEL = env("GEMINI_IMAGE_MODEL", "gemini-2.5-flash-image")
ELEVENLABS_API_KEY = _workspace_eleven_key()
ELEVENLABS_VOICE_ID = env("ELEVENLABS_VOICE_ID", "JBFqnCBsd6RMkjVDRZzb")  # George (pre-made, works on free plan)
ELEVENLABS_MODEL_ID = env("ELEVENLABS_MODEL_ID", "eleven_flash_v2_5")
GEO = env("TRENDS_GEO", "IN").upper()
LANG_CODE = env("CONTENT_LANGUAGE", "en").lower()          # "en" or "hi"
TTS_VOICE = env("TTS_VOICE", "en-IN-NeerjaNeural")          # edge-tts fallback voice
BRAND = env("BRAND_KEYWORD", "yaswant.tech")
BRAND_TAG = "#" + re.sub(r"[^a-z0-9]", "", BRAND.lower())   # hashtags cannot contain a dot
SITE_URL = env("SITE_URL").rstrip("/")
OUTPUT_DIR = Path(env("OUTPUT_DIR", "output"))
FONT_PATH = env("FONT_PATH")
DRIVE_FOLDER_ID = env("DRIVE_FOLDER_ID")

# Optional YouTube Data API v3 upload automation
YOUTUBE_CLIENT_SECRETS = env("YOUTUBE_CLIENT_SECRETS", "client_secrets.json")
YOUTUBE_TOKEN_FILE = env("YOUTUBE_TOKEN_FILE", "youtube_token.json")
YOUTUBE_CLIENT_ID = env("YOUTUBE_CLIENT_ID")
YOUTUBE_CLIENT_SECRET = env("YOUTUBE_CLIENT_SECRET")
YOUTUBE_REFRESH_TOKEN = env("YOUTUBE_REFRESH_TOKEN")
YOUTUBE_PRIVACY_STATUS = env("YOUTUBE_PRIVACY_STATUS", "public").lower() or "public"
YOUTUBE_CATEGORY_ID = env("YOUTUBE_CATEGORY_ID", "28")
YOUTUBE_SHORTS = env("YOUTUBE_SHORTS", "true").lower() in ("1", "true", "yes", "on")
AUTO_UPLOAD_YOUTUBE = env("AUTO_UPLOAD_YOUTUBE", "false").lower() in ("1", "true", "yes", "on")

LANGUAGE_NAME = {"en": "English", "hi": "Hindi (Devanagari script)"}.get(LANG_CODE, "English")

# Palette used by the blog and the video: solid colours only, one accent.
BG = "#0F1B2D"
FG = "#EDE8DC"
MUTED = "#A8A396"
ACCENT = "#E85D04"
LINE = "#2A3B55"
