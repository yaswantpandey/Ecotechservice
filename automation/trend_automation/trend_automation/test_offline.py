"""Offline self-test: renders the blog and the video from sample content. No API key, no internet needed.
Run:  python test_offline.py   -> writes ./test_output/ (blog.html, video.mp4, captions.srt)
The sample text is placeholder content for layout testing only."""
import shutil
from pathlib import Path

import blog_html
import cover_image
import verify
import video

# Keep offline test strictly offline/free (never consume paid TTS credits).
video.config.ELEVENLABS_API_KEY = ""

CONTENT = {
    "topic": "Sample topic", "slug": "sample-topic",
    "blog": {
        "title": "Sample Topic: How a New Chip Design Works",
        "meta_description": "A sample article used to test layout, structure and the video builder.",
        "intro": "This is sample text used to test the page layout. It has no real news in it.",
        "sections": [{"heading": f"Sample section {i}", "paragraphs": ["Sample paragraph one for layout. " * 6, "Sample paragraph two for layout. " * 5],
                      "bullets": ["First sample point", "Second sample point"] if i == 1 else []} for i in range(1, 5)],
        "key_facts": [{"label": "Sample label one", "value": "100"}, {"label": "Sample label two", "value": "2 nm"},
                      {"label": "Sample label three", "value": "Sample Name"}, {"label": "Sample label four", "value": "2026"}],
        "faq": [{"q": f"Sample question {i}?", "a": "Sample answer for layout."} for i in range(1, 4)],
        "conclusion": "Sample conclusion text for layout testing.",
        "keywords": ["sample keyword", "layout test"],
    },
    "video": {"title": "Sample Topic in 50 seconds",
              "scenes": [{"narration": "This sample scene tests the voice-over and the text on screen.", "on_screen": "Sample hook: what is this topic?"}] +
                        [{"narration": f"This is sample scene number {i} for the layout test.", "on_screen": f"Sample point {i}"} for i in range(2, 6)],
              "cta": "Follow for the next one."},
    "social": {"caption": "Sample caption.", "hashtags": ["#sample", "#test", "#layout", "#video"]},
}
SOURCES = [{"title": "Sample source one", "url": "https://example.com/one", "source": "Example", "text": "100 sample text 2 nm 2026 " * 20},
           {"title": "Sample source two", "url": "https://example.com/two", "source": "Example", "text": "more sample text " * 30}]

out = Path("test_output")
shutil.rmtree(out, ignore_errors=True)
out.mkdir()
cover_path = cover_image._build_pillow_cover(CONTENT, out / "cover.png")
(out / "blog.html").write_text(blog_html.render(CONTENT, SOURCES, cover_filename=cover_path.name), encoding="utf-8")
print("numbers not in sources:", verify.unmatched_numbers(CONTENT, SOURCES))
print("building video (silent if no internet for voice-over)...")
print(video.build(CONTENT, out))
shutil.rmtree(out / "_work", ignore_errors=True)
print("OK ->", out.resolve())
