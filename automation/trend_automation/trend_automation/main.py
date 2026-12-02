#!/usr/bin/env python3
"""Trending tech/science topic -> blog (HTML) + vertical video. Saves files for review. Never posts anything.

  python main.py --once                    one run now
  python main.py --loop --every-hours 24   keep running
  python main.py --once --topic "James Webb telescope"   skip trend search
  python main.py --once --dry-run          only show the chosen topic and sources
"""
import argparse
import importlib.util
import json
import re
import shutil
import sys
import time
import traceback
from datetime import date, datetime
from pathlib import Path

import blog_html
import config
import cover_image
import research
import trends
import verify
import video
import writer

HISTORY = Path("history.json")


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "topic"


def load_history():
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def _has_video_backend():
    if importlib.util.find_spec("av") is not None:
        return True
    if shutil.which("ffmpeg") is not None:
        return True
    if importlib.util.find_spec("imageio_ffmpeg") is not None:
        return True
    return False


def choose(args, used):
    if args.topic:
        entries = [{"title": args.topic, "origin": "manual", "traffic": "", "articles": []}]
    else:
        print("Collecting trends...")
        entries = writer.pick_topics(trends.collect(config.GEO), used)
    if not entries:
        raise RuntimeError("No usable topic found")
    for e in entries:
        print(f"Trying topic: {e['title']}")
        try:
            return e, research.gather(e, config.GEO)
        except research.InsufficientSources as err:
            print(f"  skipped: {err}")
    raise RuntimeError("None of the topics had enough source text")


def caption_text(content):
    tags = [config.BRAND_TAG] + [h for h in content["social"]["hashtags"] if h.lower() != config.BRAND_TAG]
    kws = [config.BRAND] + [k for k in content["blog"].get("keywords", []) if k.lower() != config.BRAND.lower()]
    return (f"{content['social']['caption'].strip()}\n\nMore at {config.BRAND}\n\n"
            f"Keywords: {', '.join(kws)}\n\n{' '.join(tags)}\n")


def review_text(content, sources, unmatched):
    lines = ["# Review before publishing\n", "## Numbers not found in the sources\n"]
    lines += [f"- {n}" for n in unmatched] or ["- none"]
    if content.get("_warnings"):
        lines += ["\n## Draft warnings\n"] + [f"- {w}" for w in content["_warnings"]]
    lines += ["\n## Sources used\n"] + [f"- {s['source']} | {s['title']} | {s['url']}" for s in sources]
    lines += ["\n## Checklist\n", "- [ ] Every number and name matches a source", "- [ ] Blog reads naturally",
              "- [ ] Video voice and text are correct", "- [ ] Caption and hashtags are fine"]
    return "\n".join(lines) + "\n"


def run_once(args):
    history = load_history()
    entry, sources = choose(args, [h["topic"] for h in history])
    print(f"Using {len(sources)} sources:")
    for s in sources:
        print(f"  - {s['source']} | {s['title'][:80]}")
    if args.dry_run:
        return
    print("Writing with Gemini...")
    content = writer.generate(entry["title"], sources)
    unmatched = verify.unmatched_numbers(content, sources)
    out = config.OUTPUT_DIR / f"{date.today().isoformat()}-{slugify(content.get('slug') or entry['title'])}"
    out.mkdir(parents=True, exist_ok=True)
    cover_filename = None
    if not args.no_image:
        print("Generating cover image...")
        try:
            cover_path = cover_image.build(content, out)
            cover_filename = cover_path.name
        except Exception as e:
            print(f"Cover image generation failed: {e}")

    (out / "blog.html").write_text(
        blog_html.render(content, sources, lang=config.LANG_CODE, cover_filename=cover_filename),
        encoding="utf-8",
    )
    (out / "content.json").write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "sources.json").write_text(json.dumps(sources, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "caption.txt").write_text(caption_text(content), encoding="utf-8")
    (out / "review.md").write_text(review_text(content, sources, unmatched), encoding="utf-8")

    video_built = False
    if not args.no_video:
        print("Building video...")
        try:
            video.build(content, out)
            video_built = (out / "video.mp4").exists()
        except Exception as e:
            print(f"Video build failed (earlier outputs preserved in {out}): {e}")
        finally:
            shutil.rmtree(out / "_work", ignore_errors=True)

    youtube_url = ""
    if video_built and (args.upload_youtube or config.AUTO_UPLOAD_YOUTUBE):
        print("Uploading video to YouTube...")
        try:
            import youtube_upload
            yt_res = youtube_upload.upload_output(out, privacy=args.youtube_privacy)
            youtube_url = yt_res["url"]
            print(f"YouTube video: {youtube_url}")
        except Exception as e:
            print(f"YouTube upload failed (outputs preserved in {out}): {e}")

    if args.upload_drive:
        try:
            import drive_upload
            print("Drive folder:", drive_upload.upload_folder(out, config.DRIVE_FOLDER_ID))
        except Exception as e:
            print(f"Drive upload failed (outputs preserved in {out}): {e}")

    hist_entry = {"date": datetime.now().isoformat(timespec="seconds"), "topic": entry["title"], "folder": str(out)}
    if youtube_url:
        hist_entry["youtube_url"] = youtube_url
    history.append(hist_entry)
    HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nDone: {out}\nOpen review.md and check the facts before you post anything.")
    if unmatched:
        print(f"Check these numbers against the sources: {', '.join(unmatched)}")


def main():
    ap = argparse.ArgumentParser(description="Trending topic to blog and video")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--once", action="store_true")
    g.add_argument("--loop", action="store_true")
    ap.add_argument("--every-hours", type=float, default=24)
    ap.add_argument("--topic")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-video", action="store_true")
    ap.add_argument("--no-image", action="store_true")
    ap.add_argument("--upload-drive", action="store_true")
    ap.add_argument("--upload-youtube", action="store_true")
    ap.add_argument("--youtube-privacy", choices=["public", "unlisted", "private"], default=None)
    args = ap.parse_args()
    if not args.dry_run and not config.GEMINI_API_KEY:
        sys.exit("Set GEMINI_API_KEY in .env")
    if not args.no_video and not args.dry_run and not _has_video_backend():
        sys.exit("Neither PyAV nor ffmpeg is installed or on PATH")
    if args.once:
        run_once(args)
        return
    while True:
        try:
            run_once(args)
        except Exception:
            traceback.print_exc()
        print(f"Sleeping {args.every_hours} hours...")
        time.sleep(args.every_hours * 3600)


if __name__ == "__main__":
    main()
