#!/usr/bin/env python3
"""Upload generated vertical videos to YouTube (YouTube Data API v3) and attach the link to blog posts.

One-time OAuth setup (on your computer):
  1. In Google Cloud Console, enable "YouTube Data API v3".
  2. Create an OAuth client of type "Desktop app" and download it as
     `client_secrets.json` (or `credentials.json`) inside this folder.
  3. Run:  python youtube_upload.py --auth
     (Browser opens once to authorize upload permission; token is saved to youtube_token.json.)

Headless / automated option:
  Set YOUTUBE_CLIENT_ID, YOUTUBE_CLIENT_SECRET, and YOUTUBE_REFRESH_TOKEN in .env.

Upload an existing output folder:
  python youtube_upload.py output/2026-12-01-typo3-cve-2026-125160-cisa-warning
  python youtube_upload.py output/<folder> --privacy public --blog-url https://ecotechservices.tech/blog/post?slug=...
"""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import sys

import config

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]
VALID_PRIVACY = ("public", "unlisted", "private")
BASE_DIR = Path(__file__).resolve().parent


def extract_youtube_id(url):
    """Extract the 11-character YouTube video ID from standard watch, short, shorts, or embed URLs."""
    if not url:
        return None
    m = re.search(
        r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|shorts/|embed/|live/)|youtu\.be/)([A-Za-z0-9_-]{11})",
        str(url).strip(),
    )
    return m.group(1) if m else None


def normalize_youtube_url(url):
    """Return canonical https://youtu.be/<id> URL when valid, else None."""
    vid = extract_youtube_id(url)
    return f"https://youtu.be/{vid}" if vid else None


def _resolve_path(path_str):
    p = Path(path_str)
    return p if p.is_absolute() else BASE_DIR / p


def _find_client_secrets():
    candidates = [
        _resolve_path(config.YOUTUBE_CLIENT_SECRETS),
        BASE_DIR / "client_secrets.json",
        BASE_DIR / "credentials.json",
    ]
    for p in candidates:
        if p.exists():
            return p
    return None


def get_credentials(interactive=True):
    """Load, refresh, or acquire OAuth2 credentials for YouTube Data API v3."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials

    # 1. Headless env-var refresh token mode
    if config.YOUTUBE_CLIENT_ID and config.YOUTUBE_CLIENT_SECRET and config.YOUTUBE_REFRESH_TOKEN:
        creds = Credentials(
            token=None,
            refresh_token=config.YOUTUBE_REFRESH_TOKEN,
            token_uri="https://oauth2.googleapis.com/token",
            client_id=config.YOUTUBE_CLIENT_ID,
            client_secret=config.YOUTUBE_CLIENT_SECRET,
            scopes=SCOPES,
        )
        creds.refresh(Request())
        return creds

    # 2. Local OAuth token cache + Desktop secrets file
    token_path = _resolve_path(config.YOUTUBE_TOKEN_FILE)
    creds = Credentials.from_authorized_user_file(str(token_path), SCOPES) if token_path.exists() else None
    if creds and creds.valid:
        return creds

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            token_path.write_text(creds.to_json(), encoding="utf-8")
            return creds
        except Exception:
            creds = None

    if not interactive:
        raise RuntimeError(
            "YouTube OAuth token missing or expired. Run `python youtube_upload.py --auth` first."
        )

    secrets_path = _find_client_secrets()
    if not secrets_path:
        raise FileNotFoundError(
            "Missing YouTube OAuth client secrets. Download Desktop OAuth JSON from Google Cloud Console "
            "as `client_secrets.json` (or `credentials.json`) inside "
            f"{BASE_DIR}, or set YOUTUBE_CLIENT_ID / YOUTUBE_CLIENT_SECRET / YOUTUBE_REFRESH_TOKEN in .env."
        )

    from google_auth_oauthlib.flow import InstalledAppFlow

    flow = InstalledAppFlow.from_client_secrets_file(str(secrets_path), SCOPES)
    creds = flow.run_local_server(port=0, prompt="consent", access_type="offline")
    token_path.write_text(creds.to_json(), encoding="utf-8")
    return creds


def _youtube_service(interactive=True):
    from googleapiclient.discovery import build

    creds = get_credentials(interactive=interactive)
    return build("youtube", "v3", credentials=creds)


def _trim_title(title, add_shorts=True):
    """YouTube enforces a 100-char title ceiling. Append #Shorts when space permits."""
    clean = re.sub(r"\s+", " ", (title or "").strip()) or "Tech Update"
    if add_shorts and "#shorts" not in clean.lower():
        if len(clean) + len(" #Shorts") <= 100:
            return f"{clean} #Shorts"
    if len(clean) <= 100:
        return clean
    return clean[:97].rstrip() + "..."


def _build_tags(content):
    """Collect deduplicated YouTube tags within YouTube's 500-character total tag budget."""
    b = content.get("blog") or {}
    social = content.get("social") or {}
    raw = [config.BRAND, "Ecotech Service"] + list(b.get("keywords", []))
    raw += [h.lstrip("#") for h in social.get("hashtags", [])]
    if config.YOUTUBE_SHORTS:
        raw.append("Shorts")

    tags, seen, total_len = [], set(), 0
    for item in raw:
        tag = re.sub(r"[<>]", "", str(item)).strip()
        key = tag.lower()
        if not tag or key in seen or len(tag) > 80:
            continue
        added_len = len(tag) + (2 if "," in tag else 0) + (1 if tags else 0)
        if total_len + added_len > 480:
            break
        seen.add(key)
        tags.append(tag)
        total_len += added_len
    return tags


def _default_blog_url(content):
    """Compute canonical blog article URL when SITE_URL or ECOTECH_API_URL is known."""
    slug = re.sub(r"[^a-z0-9-]+", "-", (content.get("slug") or "").lower()).strip("-")
    if not slug:
        return ""
    if config.SITE_URL:
        return f"{config.SITE_URL}/{slug}.html"
    api_url = config.env("ECOTECH_API_URL")
    if api_url:
        m = re.match(r"^(https?://[^/]+)", api_url)
        if m:
            return f"{m.group(1)}/blog/post?slug={slug}"
    return f"https://ecotechservices.tech/blog/post?slug={slug}"


def build_metadata(folder, blog_post_url=None, privacy=None):
    """Build YouTube video metadata (`snippet`, `status`) from a generated output folder."""
    folder = Path(folder)
    content = json.loads((folder / "content.json").read_text(encoding="utf-8"))
    b = content.get("blog") or {}
    v = content.get("video") or {}
    social = content.get("social") or {}

    title = _trim_title(v.get("title") or b.get("title") or content.get("topic"), add_shorts=config.YOUTUBE_SHORTS)

    caption_path = folder / "caption.txt"
    base_caption = caption_path.read_text(encoding="utf-8").strip() if caption_path.exists() else (
        social.get("caption") or b.get("meta_description") or ""
    )

    article_link = (blog_post_url or _default_blog_url(content)).strip()
    desc_parts = [base_caption]
    if article_link:
        desc_parts.append(f"Full article & sources: {article_link}")
    if config.YOUTUBE_SHORTS and "#shorts" not in base_caption.lower():
        desc_parts.append("#Shorts")
    description = "\n\n".join(p for p in desc_parts if p).strip()[:4950]

    resolved_privacy = (privacy or config.YOUTUBE_PRIVACY_STATUS or "public").lower()
    if resolved_privacy not in VALID_PRIVACY:
        resolved_privacy = "public"

    lang = config.LANG_CODE if config.LANG_CODE in ("en", "hi") else "en"
    return {
        "snippet": {
            "title": title,
            "description": description,
            "tags": _build_tags(content),
            "categoryId": str(config.YOUTUBE_CATEGORY_ID or "28"),
            "defaultLanguage": lang,
            "defaultAudioLanguage": lang,
        },
        "status": {
            "privacyStatus": resolved_privacy,
            "selfDeclaredMadeForKids": False,
        },
    }


def _find_cover(folder):
    for name in ("cover.png", "cover.jpg", "cover.jpeg", "cover.webp"):
        p = folder / name
        if p.exists():
            return p
    return None


def _update_folder_artifacts(folder, yt_info):
    """Persist YouTube metadata to `youtube.json`, `content.json`, and re-render `blog.html`."""
    folder = Path(folder)
    (folder / "youtube.json").write_text(json.dumps(yt_info, ensure_ascii=False, indent=2), encoding="utf-8")

    content_path = folder / "content.json"
    if not content_path.exists():
        return
    content = json.loads(content_path.read_text(encoding="utf-8"))
    content["youtube"] = yt_info
    content_path.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")

    sources_path = folder / "sources.json"
    if sources_path.exists():
        import blog_html

        sources = json.loads(sources_path.read_text(encoding="utf-8"))
        cover = _find_cover(folder)
        rendered = blog_html.render(
            content,
            sources,
            lang=config.LANG_CODE,
            cover_filename=cover.name if cover else None,
            youtube_url=yt_info.get("url"),
        )
        (folder / "blog.html").write_text(rendered, encoding="utf-8")


def load_uploaded_info(folder):
    """Return existing YouTube upload info dict if `youtube.json` or `content.json` already has one."""
    folder = Path(folder)
    yt_file = folder / "youtube.json"
    if yt_file.exists():
        try:
            data = json.loads(yt_file.read_text(encoding="utf-8"))
            if data.get("video_id") and data.get("url"):
                return data
        except Exception:
            pass
    content_file = folder / "content.json"
    if content_file.exists():
        try:
            data = json.loads(content_file.read_text(encoding="utf-8")).get("youtube")
            if isinstance(data, dict) and data.get("video_id") and data.get("url"):
                return data
        except Exception:
            pass
    return None


def upload_output(folder, privacy=None, blog_post_url=None, force=False, interactive=True):
    """Upload `video.mp4` from `folder` to YouTube, attach link to `content.json` & `blog.html`, and return metadata."""
    folder = Path(folder)
    video_path = folder / "video.mp4"
    if not video_path.exists():
        raise FileNotFoundError(f"Video file not found: {video_path}")

    if not force:
        existing = load_uploaded_info(folder)
        if existing:
            return existing

    from googleapiclient.http import MediaFileUpload

    yt = _youtube_service(interactive=interactive)
    body = build_metadata(folder, blog_post_url=blog_post_url, privacy=privacy)
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", chunksize=1024 * 1024, resumable=True)

    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    response = None
    while response is None:
        _, response = request.next_chunk()

    video_id = response["id"]

    # Optional non-fatal thumbnail upload (requires verified YouTube channel)
    cover = _find_cover(folder)
    if cover:
        try:
            yt.thumbnails().set(
                videoId=video_id,
                media_body=MediaFileUpload(str(cover)),
            ).execute()
        except Exception as e:
            print(f"  Notice: YouTube custom thumbnail skipped ({e})")

    # Optional non-fatal captions upload
    srt_path = folder / "captions.srt"
    if srt_path.exists():
        try:
            yt.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": video_id,
                        "language": config.LANG_CODE if config.LANG_CODE in ("en", "hi") else "en",
                        "name": "Subtitles",
                        "isDraft": False,
                    }
                },
                media_body=MediaFileUpload(str(srt_path), mimetype="application/octet-stream"),
            ).execute()
        except Exception as e:
            print(f"  Notice: YouTube captions upload skipped ({e})")

    result = {
        "video_id": video_id,
        "url": f"https://youtu.be/{video_id}",
        "watch_url": f"https://www.youtube.com/watch?v={video_id}",
        "shorts_url": f"https://www.youtube.com/shorts/{video_id}",
        "embed_url": f"https://www.youtube.com/embed/{video_id}",
        "privacy": body["status"]["privacyStatus"],
        "title": body["snippet"]["title"],
        "uploaded_at": datetime.now().isoformat(timespec="seconds"),
    }
    _update_folder_artifacts(folder, result)
    return result


def main():
    ap = argparse.ArgumentParser(description="Upload trend_automation video to YouTube and update blog artifacts")
    ap.add_argument("folder", nargs="?", help="Output folder containing video.mp4 and content.json")
    ap.add_argument("--auth", action="store_true", help="Run one-time OAuth flow and save youtube_token.json")
    ap.add_argument("--privacy", choices=VALID_PRIVACY, default=None, help="Override YouTube video privacy")
    ap.add_argument("--blog-url", default=None, help="Full blog post URL to include in the YouTube description")
    ap.add_argument("--force", action="store_true", help="Upload again even if youtube.json already exists")
    args = ap.parse_args()

    if args.auth:
        creds = get_credentials(interactive=True)
        token_path = _resolve_path(config.YOUTUBE_TOKEN_FILE)
        print(f"YouTube OAuth authorized successfully. Token saved to: {token_path}")
        if creds.refresh_token:
            print("Refresh token present (headless auto-refresh enabled).")
        return

    if not args.folder:
        ap.error("Provide an output folder path, or pass --auth to set up YouTube OAuth.")

    res = upload_output(
        args.folder,
        privacy=args.privacy,
        blog_post_url=args.blog_url,
        force=args.force,
        interactive=True,
    )
    print(f"Uploaded to YouTube: {res['url']} (watch: {res['watch_url']}, privacy: {res['privacy']})")


if __name__ == "__main__":
    main()
