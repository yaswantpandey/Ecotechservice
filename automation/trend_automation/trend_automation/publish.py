#!/usr/bin/env python3
"""Publish a reviewed blog post to your website. Run it AFTER you have checked review.md.

  python publish.py output/2026-11-30-topic --target ecotech            saves a DRAFT directly in local Ecotech DB (no API key needed)
  python publish.py output/2026-11-30-topic --target wordpress          saves a DRAFT
  python publish.py output/2026-11-30-topic --target git --push          copies blog.html into your site repo, commits, pushes
  python publish.py output/2026-11-30-topic --target webhook             sends JSON to an endpoint on your site

Targets and the .env values they need:
  ecotech   : No API key needed locally (auto-detects local Ecotechservice repo);
              optionally set ECOTECH_SITE_PATH or ECOTECH_API_URL + ECOTECH_API_TOKEN for remote HTTP
  wordpress : WP_URL, WP_USER, WP_APP_PASSWORD       (WordPress Application Password, REST API)
  git       : SITE_REPO_PATH, SITE_BLOG_DIR          (folder inside the repo where blog pages live)
  webhook   : BLOG_WEBHOOK_URL, BLOG_WEBHOOK_TOKEN   (your own authenticated endpoint)
Posts are saved as drafts where the target supports it. Use --status publish to go live.
"""
import argparse
import glob
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import requests

import config
import youtube_upload


def load(folder):
    folder = Path(folder)
    if not (folder / "blog.html").exists() or not (folder / "content.json").exists():
        sys.exit(f"{folder} has no blog.html and content.json")
    content = json.loads((folder / "content.json").read_text(encoding="utf-8"))
    html = (folder / "blog.html").read_text(encoding="utf-8")
    return folder, content, html


def article_fragment(html, strip_video=False):
    """Body only (no <style>, no page shell, no duplicate H1 header or relative cover figure), so a CMS theme can style it."""
    m = re.search(r"<article>(.*)</article>", html, re.S)
    frag = m.group(1) if m else html
    frag = re.sub(r"<header>.*?</header>", "", frag, count=1, flags=re.S)
    frag = re.sub(r'<figure[^>]*>\s*<img[^>]*src=["\']cover\.(?:png|jpe?g|webp)["\'][^>]*>\s*</figure>', "", frag, count=1, flags=re.S | re.I)
    if strip_video:
        frag = re.sub(r'<section id="watch-video">.*?</section>', "", frag, count=1, flags=re.S | re.I)
    return frag.strip()


def check_review(folder, assume_yes, status):
    review = folder / "review.md"
    if review.exists():
        block = review.read_text(encoding="utf-8").split("## Numbers not found in the sources")[-1].split("##")[0]
        flagged = [l[2:].strip() for l in block.splitlines() if l.startswith("- ") and l[2:].strip() != "none"]
        if flagged:
            print(f"Warning: numbers not found in the sources: {', '.join(flagged)}")
    else:
        print("Warning: no review.md found.")

    # Never allow --status publish without explicit typed confirmation.
    must_confirm = (status == "publish") or (not assume_yes)
    if must_confirm:
        prompt = (
            "Publishing LIVE (--status publish). Type PUBLISH to continue: "
            if status == "publish"
            else "I have checked the facts. Type PUBLISH to continue: "
        )
        if input(prompt).strip() != "PUBLISH":
            sys.exit("Cancelled.")


def _find_php_with_pdo_mysql():
    candidates = []
    if shutil.which("php"):
        candidates.append(shutil.which("php"))
    for pattern in (r"C:\wamp64\bin\php\php*\php.exe", r"C:\xampp\php\php.exe"):
        candidates.extend(sorted(glob.glob(pattern), reverse=True))
    seen = set()
    fallback = None
    for exe in candidates:
        if exe in seen:
            continue
        seen.add(exe)
        try:
            r = subprocess.run([exe, "-m"], capture_output=True, text=True, timeout=10)
            if r.returncode == 0 and "pdo_mysql" in r.stdout.lower():
                if not r.stderr.strip():
                    return exe
                fallback = fallback or exe
        except Exception:
            continue
    return fallback


def _ecotech_site_root():
    env_path = config.env("ECOTECH_SITE_PATH")
    if env_path:
        return Path(env_path)
    # Default: <Ecotechservice>/automation/trend_automation/trend_automation/publish.py -> parents[3]
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "app" / "cli" / "publish_blog.php").exists():
            return parent
    return None


def _resolve_youtube_url(content, folder=None, override_url=None):
    if override_url:
        return youtube_upload.normalize_youtube_url(override_url) or override_url.strip()
    if folder:
        info = youtube_upload.load_uploaded_info(Path(folder))
        if info and info.get("url"):
            return info["url"]
    yt = content.get("youtube") or {}
    return yt.get("url") or ""


def to_ecotech(content, html, status, folder=None, update=False, youtube_url=None):
    b = content["blog"]
    slug_val = re.sub(r"[^a-z0-9-]+", "-", (content.get("slug") or b["title"]).lower()).strip("-") or "post"
    yt_url = _resolve_youtube_url(content, folder=folder, override_url=youtube_url)
    payload = {
        "title": b["title"],
        "slug": slug_val,
        "excerpt": b["meta_description"],
        "meta_title": b["title"],
        "keywords": [config.BRAND] + b.get("keywords", []),
        "status": status,
        "update": bool(update),
        "youtube_url": yt_url,
        "html": article_fragment(html, strip_video=bool(yt_url)),
    }

    cover = youtube_upload._find_cover(Path(folder)) if folder else None

    token = config.env("ECOTECH_API_TOKEN") or config.env("BLOG_WEBHOOK_TOKEN")
    if token:
        url = config.env("ECOTECH_API_URL", "https://ecotechservices.tech/api/blog/publish")
        r = requests.post(
            url,
            json=payload,
            timeout=60,
            headers={
                "Authorization": f"Bearer {token}",
                "X-Blog-Token": token,
                "User-Agent": "TrendAutomation/1.0",
            },
        )
        if r.status_code >= 300:
            sys.exit(f"Ecotech API error {r.status_code}: {r.text[:300]}")
        try:
            data = r.json()
            return f"id={data.get('id')} status={data.get('status')} url={data.get('url')}"
        except Exception:
            return r.text[:200] or "(accepted)"

    # Keyless local mode: copy cover image into public/uploads/blog and insert directly into local DB.
    site_root = _ecotech_site_root()
    if not site_root or not (site_root / "app" / "cli" / "publish_blog.php").exists():
        sys.exit("Could not find local Ecotechservice app/cli/publish_blog.php (set ECOTECH_SITE_PATH or ECOTECH_API_TOKEN)")

    if cover:
        blog_upload_dir = site_root / "public" / "uploads" / "blog"
        blog_upload_dir.mkdir(parents=True, exist_ok=True)
        dest_name = f"{slug_val}{cover.suffix.lower()}"
        shutil.copyfile(cover, blog_upload_dir / dest_name)
        payload["thumbnail"] = f"blog/{dest_name}"

    php_exe = _find_php_with_pdo_mysql()
    if not php_exe:
        sys.exit("No PHP CLI with pdo_mysql found (checked PATH, WAMP, XAMPP)")

    cli_script = site_root / "app" / "cli" / "publish_blog.php"
    r = subprocess.run(
        [php_exe, str(cli_script)],
        input=json.dumps(payload, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )
    if r.returncode != 0:
        sys.exit(f"Ecotech direct publish failed: {(r.stderr or r.stdout).strip()[:400]}")
    for line in reversed(r.stdout.strip().splitlines()):
        if line.strip().startswith("{"):
            data = json.loads(line.strip())
            return f"id={data.get('id')} status={data.get('status')} thumb={data.get('thumbnail')} url={data.get('url')}"
    return r.stdout.strip()[:200] or "(saved)"


def to_wordpress(content, html, status):
    base, user, pw = config.env("WP_URL").rstrip("/"), config.env("WP_USER"), config.env("WP_APP_PASSWORD")
    if not (base and user and pw):
        sys.exit("Set WP_URL, WP_USER and WP_APP_PASSWORD in .env")
    b = content["blog"]
    r = requests.post(f"{base}/wp-json/wp/v2/posts", auth=(user, pw), timeout=60, json={
        "title": b["title"], "slug": content.get("slug", ""), "status": status,
        "excerpt": b["meta_description"], "content": article_fragment(html)})
    if r.status_code >= 300:
        sys.exit(f"WordPress error {r.status_code}: {r.text[:300]}")
    return r.json().get("link", "(created)")


def to_git(content, html, push, folder):
    repo, sub = config.env("SITE_REPO_PATH"), config.env("SITE_BLOG_DIR", "blog")
    if not repo:
        sys.exit("Set SITE_REPO_PATH (and SITE_BLOG_DIR) in .env")
    slug = re.sub(r"[^a-z0-9-]+", "-", content.get("slug") or folder.name).strip("-")
    dest = Path(repo) / sub / f"{slug}.html"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(folder / "blog.html", dest)
    run = lambda *a: subprocess.run(["git", "-C", repo, *a], check=True, capture_output=True, text=True)
    run("add", str(dest.relative_to(repo)))
    run("commit", "-m", f"Add blog post: {content['blog']['title']}")
    if push:
        run("push")
    return f"{dest} ({'committed and pushed' if push else 'committed locally, not pushed'})"


def to_webhook(content, html, status):
    url, token = config.env("BLOG_WEBHOOK_URL"), config.env("BLOG_WEBHOOK_TOKEN")
    if not url:
        sys.exit("Set BLOG_WEBHOOK_URL (and BLOG_WEBHOOK_TOKEN) in .env")
    b = content["blog"]
    payload = {"title": b["title"], "slug": content.get("slug", ""), "excerpt": b["meta_description"],
               "keywords": [config.BRAND] + b.get("keywords", []), "status": status,
               "html": article_fragment(html), "full_page_html": html}
    r = requests.post(url, json=payload, timeout=60, headers={"Authorization": f"Bearer {token}"} if token else {})
    if r.status_code >= 300:
        sys.exit(f"Webhook error {r.status_code}: {r.text[:300]}")
    return r.text[:200] or "(accepted)"


def main():
    ap = argparse.ArgumentParser(description="Publish a reviewed post")
    ap.add_argument("folder")
    ap.add_argument("--target", required=True, choices=["ecotech", "wordpress", "git", "webhook"])
    ap.add_argument("--status", default="draft", choices=["draft", "publish"])
    ap.add_argument("--push", action="store_true", help="git target: also push")
    ap.add_argument("--update", action="store_true", help="ecotech target: update existing post with the same slug")
    ap.add_argument("--upload-youtube", action="store_true", help="upload video.mp4 to YouTube first and attach link to post")
    ap.add_argument("--youtube-url", default=None, help="explicit YouTube video URL to attach to the post")
    ap.add_argument("--youtube-privacy", choices=list(youtube_upload.VALID_PRIVACY), default=None, help="privacy when uploading to YouTube")
    ap.add_argument("--yes", action="store_true", help="skip confirmation for drafts (never skips for --status publish)")
    a = ap.parse_args()
    folder, content, html = load(a.folder)
    check_review(folder, a.yes, a.status)

    yt_url = a.youtube_url
    if a.upload_youtube and not yt_url:
        if (folder / "video.mp4").exists():
            yt_res = youtube_upload.upload_output(folder, privacy=a.youtube_privacy)
            yt_url = yt_res["url"]
            print("YouTube video:", yt_url)
            folder, content, html = load(folder)
        else:
            print("Warning: --upload-youtube skipped (video.mp4 not found in folder).")

    if a.target == "ecotech":
        result = to_ecotech(content, html, a.status, folder=folder, update=a.update, youtube_url=yt_url)
    elif a.target == "wordpress":
        result = to_wordpress(content, html, a.status)
    elif a.target == "git":
        result = to_git(content, html, a.push, folder)
    else:
        result = to_webhook(content, html, a.status)
    print("Done:", result)


if __name__ == "__main__":
    main()
