# Prompt for Google Antigravity

Open the `trend_automation` folder as the workspace, then paste everything below into the agent.

---

You are working on a Python project called trend_automation. It finds a trending technology or science topic, writes a blog post in HTML and builds a vertical video, then saves everything to `output/` for human review. Read README.md and every .py file first.

## Rules that must never be broken
1. Never post or publish anything automatically. Files are saved for review only.
2. Never invent facts. The writer may only use facts present in the downloaded sources. Keep `verify.py` and the `review.md` step.
3. Keep the visual rules: solid navy background (#0F1B2D), off-white text (#EDE8DC), one orange accent (#E85D04). Square corners. No gradients, drop shadows, glow, emojis, icon sets, rainbow or neon colours, rows of three cards, or animated arrows. Video text stays out of the top 230 px and bottom 400 px.
4. Keep "yaswant.tech" as the first keyword and #yaswanttech as the first hashtag in caption.txt.
5. Writing style in all generated text: plain direct sentences, no hype, and never the pattern "it's not X, it's Y".
6. Never print or log API keys or tokens. `.env`, `credentials.json` and `token.json` stay out of version control.

## Tasks
1. Create a virtual environment, install requirements.txt, and confirm ffmpeg works.
2. Run `python test_offline.py`. Fix anything that fails. Open `test_output/blog.html` and a frame from `test_output/video.mp4` and confirm they follow the visual rules.
3. Run `python main.py --once --dry-run` with real network access. Check that each source in `trends.py` returns items. If Google changed a feed format, fix the parser and save a small sample of that feed under `tests/data/`.
4. Add pytest tests for: `verify.unmatched_numbers`, `blog_html.render` (output must parse as valid HTML5 and escape special characters), the trend and news RSS parsers (using the saved samples), and `writer._validate`.
5. With a real GEMINI_API_KEY in `.env`, run `python main.py --once`. Open `review.md`, `blog.html` and `video.mp4`. Report any number or claim that is not supported by `sources.json`, and any layout problem in the video.
6. Improve robustness: retry network calls with backoff, handle a missing voice-over cleanly, and never let one failed step delete earlier output.
7. Add a `run_daily` script for my operating system that runs `python main.py --once` and writes a log file.
8. If a custom voice model is available later, keep `video.tts()` as the single place to swap the voice.

9. Publishing: read `publish.py`. My website is https://ecotechservices.tech/blog. Find out how it accepts new posts (check the site's source, any CMS, or the repo I give you) and make the matching target in `publish.py` work. Posts must save as drafts by default. Never publish without my typed confirmation.
10. My own video generator lives in this same workspace. Wire it in by replacing the body of `video.build(content, out_dir)` so it writes `video.mp4` and `captions.srt`. Keep the same function signature, and keep a fallback to the current slide builder.

## Done when
- `python test_offline.py` and the pytest suite pass.
- A real run produces blog.html, video.mp4, captions.srt, caption.txt and review.md.
- You give me a short report: what you changed, what you tested, and what still needs my manual check.
