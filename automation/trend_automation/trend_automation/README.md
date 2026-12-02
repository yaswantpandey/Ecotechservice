# Trend to Blog and Video Automation

Finds a trending technology or science topic, reads the source articles, then writes a blog post (HTML) and builds a 1080x1920 vertical video with voice-over. Everything is saved to a folder for you to review. **Nothing is posted automatically.**

## What you get per run (`output/YYYY-MM-DD-topic/`)
| File | Purpose |
|---|---|
| `blog.html` | Finished, valid HTML5 blog page (SEO tags, JSON-LD, table of contents, key facts, FAQ, sources) |
| `video.mp4` | About 50 second vertical video with voice-over and on-screen text |
| `captions.srt` | Subtitles to upload with the video |
| `caption.txt` | Caption, keywords (yaswant.tech first) and hashtags (#yaswanttech first) |
| `review.md` | Numbers that were not found in the sources, source list, checklist |
| `content.json`, `sources.json` | Raw output for editing and re-use |

## How it works
1. **Trends**: Google Trends RSS, then pytrends as backup, plus Google News Technology and Science feeds.
2. **Topic**: Gemini picks topics that are really technology or science and not already in `history.json`. A keyword filter is the fallback.
3. **Research**: downloads the article text. Topics without enough source text are skipped.
4. **Writing**: Gemini may only use facts found in the sources, and must attribute them.
5. **Fact check**: every number in the blog and video that does not appear in the sources is listed in `review.md`.
6. **Blog and video**: rendered from templates, so the HTML is always well formed and the design stays the same.

## Setup
```
pip install -r requirements.txt
copy .env.example .env        (then add GEMINI_API_KEY)
python test_offline.py        (checks the blog and video builders, no key needed)
```
Install **ffmpeg** and make sure `ffmpeg` and `ffprobe` work in a terminal.

## Run
```
python main.py --once --dry-run          show the chosen topic and sources only
python main.py --once                    full run
python main.py --once --topic "your topic"
python main.py --loop --every-hours 24   keep running
python main.py --once --upload-drive     also copy the folder to Google Drive
python main.py --once --upload-youtube   also upload video.mp4 to YouTube & link it in the post
```
**Daily schedule without leaving a terminal open**
- Windows: Task Scheduler, action `python main.py --once`, start in this folder.
- Linux or Mac: `0 7 * * * cd /path/to/trend_automation && python main.py --once`

## Upload video to YouTube & attach link to the blog post
1. Enable **YouTube Data API v3** in Google Cloud Console and download a Desktop OAuth client JSON as `client_secrets.json` (or `credentials.json`) inside this folder (or set `YOUTUBE_CLIENT_ID`, `YOUTUBE_CLIENT_SECRET`, and `YOUTUBE_REFRESH_TOKEN` in `.env`).
2. Authorize once: `python youtube_upload.py --auth`
3. Upload & link into an output folder or while publishing:
```
python youtube_upload.py output/<folder> --privacy public
python publish.py output/<folder> --target ecotech --upload-youtube --status publish
```

## Publish the blog to your website (after you review)
```
python publish.py output/<folder> --target ecotech --upload-youtube   uploads video to YouTube & saves post to Ecotech DB
python publish.py output/<folder> --target wordpress                  saves a draft through the WordPress REST API
python publish.py output/<folder> --target git --push                 copies blog.html into your site repo, commits, pushes
python publish.py output/<folder> --target webhook                    sends JSON to your own endpoint
```
Fill only the matching values in `.env`. It shows any unverified numbers, then asks you to type PUBLISH. Posts go up as drafts unless you pass `--status publish`. When `youtube.json` exists (or `--upload-youtube` / `--youtube-url` is passed), the YouTube link and embed are automatically attached to the published post and `VideoObject` schema.

## One folder with your own video generator
Keep this project and your video generator in one workspace. The only connection point is `video.build(content, out_dir)` in `video.py`: it receives the writer JSON and must write `video.mp4` (and optionally `captions.srt`) into `out_dir`. Replace its body with a call to your generator and nothing else changes.

## Notes
- Google has no official Trends API. The RSS feed or pytrends can change or stop. If a source fails, the others are used. Check the printed counts after the first run.
- Voice-over uses `edge-tts` (free, needs internet). Voices: `en-IN-NeerjaNeural`, `en-IN-PrabhatNeural`, `hi-IN-SwaraNeural`, `hi-IN-MadhurNeural`. To use your own cloned voice, replace the `tts()` function in `video.py` so it writes an audio file for the given text.
- Hindi: set `CONTENT_LANGUAGE=hi`, `TTS_VOICE=hi-IN-SwaraNeural` and `FONT_PATH` to a Noto Sans Devanagari Bold `.ttf`.
- Drive upload needs `credentials.json` (OAuth client, Desktop app) in this folder. The first run opens a browser.
- Model name: `GEMINI_MODEL` in `.env`. Change it if the default alias is not available to your key.
- Always read `review.md` and check every number and name before you publish.

## Design rules built in
Solid navy background, off-white text, one orange accent. Square corners, no gradients, shadows, emojis, icon sets, cards or animated effects. Text stays out of the top 230 px and bottom 400 px of the video, so app buttons do not cover it.
