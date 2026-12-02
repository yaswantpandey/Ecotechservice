from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import blog_html
import cover_image
import publish
import trends
import verify
import video
import writer
import youtube_upload

DATA_DIR = Path(__file__).resolve().parent / "data"

VOID_TAGS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}


class StrictHTML5Validator(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.tags = []
        self.in_ld_json = False
        self.ld_json_chunks = []

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        self.tags.append(tag)
        if tag == "script":
            attr_map = dict(attrs)
            if attr_map.get("type") == "application/ld+json":
                self.in_ld_json = True
        if tag not in VOID_TAGS:
            self.stack.append(tag)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "script" and self.in_ld_json:
            self.in_ld_json = False
        if tag in VOID_TAGS:
            return
        assert self.stack, f"Unexpected closing tag </{tag}>"
        top = self.stack.pop()
        assert top == tag, f"Mismatched tag: expected </{top}>, got </{tag}>"

    def handle_data(self, data):
        if self.in_ld_json:
            self.ld_json_chunks.append(data)


def _sample_content():
    return {
        "topic": "Quantum chip milestone",
        "slug": "quantum-chip-milestone",
        "blog": {
            "title": "New Quantum Chip Cuts Error Rates in Lab Tests",
            "meta_description": "Researchers tested a 105-qubit processor that lowered error rates.",
            "intro": "Engineers tested a new 105-qubit chip in 2026. The design reduced errors across 400 cycles.",
            "sections": [
                {
                    "heading": f"Section {i}",
                    "paragraphs": [("Word " * 90).strip(), ("Detail " * 80).strip()],
                    "bullets": ["First point", "Second point"] if i == 1 else [],
                }
                for i in range(1, 5)
            ],
            "key_facts": [
                {"label": "Qubit count", "value": "105"},
                {"label": "Test cycles", "value": "400"},
                {"label": "Year", "value": "2026"},
                {"label": "Lab", "value": "Example Lab"},
            ],
            "faq": [{"q": f"Question {i}?", "a": f"Answer {i}."} for i in range(1, 4)],
            "conclusion": "The chip remains experimental and awaits independent replication.",
            "keywords": ["quantum chip", "error correction"],
        },
        "video": {
            "title": "Quantum Chip Cuts Errors",
            "scenes": [
                {"narration": " ".join(["word"] * 22), "on_screen": "105-qubit chip tested"}
                for _ in range(5)
            ],
            "cta": "Follow for more.",
        },
        "social": {
            "caption": "Researchers tested a 105-qubit chip.",
            "hashtags": ["#quantum", "#science", "#tech", "#chips"],
        },
    }


def test_unmatched_numbers():
    content = {
        "blog": {
            "title": "Chip runs 1,200 cycles at 3.5 GHz and 99% yield",
            "sections": [{"paragraphs": ["It uses 7 cores."]}],
        },
        "video": {
            "scenes": [{"narration": "It hits 1200 cycles and 42 watts."}],
        },
    }
    sources = [
        {"title": "Report", "text": "The processor reached 1200 cycles at 3.5 GHz using 7 cores."}
    ]
    # 1,200 normalizes to 1200 (matched); 7 is single-digit (ignored); 99 and 42 are unmatched.
    assert verify.unmatched_numbers(content, sources) == ["42", "99"]


def test_blog_html_render_valid_and_escaped():
    content = _sample_content()
    content["blog"]["title"] = 'Chip <script>alert("xss")</script> & More'
    content["blog"]["sections"][0]["paragraphs"][0] = 'Text with <b>bold</b> & "quotes" </script>'
    content["blog"]["key_facts"][0]["value"] = "<img src=x onerror=alert(1)>"
    sources = [
        {"title": 'Source & "One"', "url": "https://example.com/?a=1&b=2", "source": "Example <News>", "text": "body"}
    ]

    out = blog_html.render(content, sources, today="2026-11-30", lang="en")
    assert out.startswith("<!DOCTYPE html>")
    assert '<script>alert("xss")</script>' not in out
    assert "<img src=x onerror=alert(1)>" not in out
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in out

    parser = StrictHTML5Validator()
    parser.feed(out)
    parser.close()
    assert parser.stack == []
    for required in ("html", "head", "title", "body", "main", "article", "footer"):
        assert required in parser.tags

    ld = json.loads("".join(parser.ld_json_chunks))
    assert ld["@type"] == "Article"
    assert ld["headline"] == content["blog"]["title"]


def test_trends_rss_parser_with_saved_sample():
    sample = (DATA_DIR / "google_trends_rss.xml").read_bytes()
    mock_resp = MagicMock(status_code=200, content=sample)
    mock_resp.raise_for_status = MagicMock()
    with patch("trends.get_with_retry", return_value=mock_resp):
        items = trends.trends_rss("IN")
    assert len(items) >= 1
    first = items[0]
    assert first["title"]
    assert first["origin"] == "google_trends"
    assert isinstance(first["articles"], list)


def test_news_rss_parser_with_saved_samples():
    for fname in ("google_news_tech.xml", "google_news_science.xml"):
        sample = (DATA_DIR / fname).read_bytes()
        items = trends.parse_news_rss(sample)
        assert len(items) >= 1
        assert items[0]["title"]
        assert items[0]["url"].startswith("http")


def test_writer_validate_accepts_valid_and_catches_errors():
    valid = _sample_content()
    assert writer._validate(valid) == []

    bad = _sample_content()
    bad["blog"]["title"] = "A" * 71
    bad["blog"]["sections"] = bad["blog"]["sections"][:2]
    bad["blog"]["key_facts"] = bad["blog"]["key_facts"][:2]
    bad["blog"]["faq"] = bad["blog"]["faq"][:1]
    bad["video"]["scenes"] = bad["video"]["scenes"][:2]
    bad["social"]["hashtags"] = ["#one"]
    problems = writer._validate(bad)
    assert any("sections" in p for p in problems)
    assert any("key_facts" in p for p in problems)
    assert any("faq" in p for p in problems)
    assert any("scenes" in p for p in problems)
    assert any("hashtags" in p for p in problems)
    assert any("title too long" in p for p in problems)


def test_publish_article_fragment_strips_shell_and_header():
    html = blog_html.render(_sample_content(), [{"title": "S", "url": "https://example.com", "source": "Ex", "text": "x"}])
    frag = publish.article_fragment(html)
    assert "<style>" not in frag
    assert "<h1>" not in frag
    assert "<section id=\"key-facts\">" in frag


def test_video_srt_time():
    assert video.srt_time(0.0) == "00:00:00,000"
    assert video.srt_time(65.25) == "00:01:05,250"


def test_publish_to_ecotech_keyless_draft(tmp_path):
    content = _sample_content()
    html = blog_html.render(content, [{"title": "S", "url": "https://example.com", "source": "Ex", "text": "x"}])
    fake_proc = MagicMock(returncode=0, stdout='{"ok":true,"id":42,"slug":"quantum-chip-milestone","status":"draft","url":"http://localhost/admin/blog/edit?id=42"}\n', stderr="")
    with patch.object(publish.config, "env", return_value=""), \
         patch("publish._find_php_with_pdo_mysql", return_value="php"), \
         patch("publish._ecotech_site_root", return_value=tmp_path), \
         patch("publish.subprocess.run", return_value=fake_proc) as run_mock:
        cli_dir = tmp_path / "app" / "cli"
        cli_dir.mkdir(parents=True)
        (cli_dir / "publish_blog.php").write_text("<?php", encoding="utf-8")
        res = publish.to_ecotech(content, html, "draft")
    assert "id=42" in res
    assert "status=draft" in res
    sent = json.loads(run_mock.call_args.kwargs["input"])
    assert sent["status"] == "draft"
    assert "<h1>" not in sent["html"]


def test_cover_image_pillow_fallback(tmp_path):
    content = _sample_content()
    out = cover_image._build_pillow_cover(content, tmp_path / "cover.png")
    assert out.exists()
    from PIL import Image
    with Image.open(out) as im:
        assert im.size == (1200, 750)


def test_tts_falls_back_to_edge_when_elevenlabs_fails(tmp_path):
    out_mp3 = tmp_path / "voice.mp3"

    async def fake_edge(text, voice, path):
        Path(path).write_bytes(b"ID3" + b"\x00" * 1500)

    with patch.object(video.config, "ELEVENLABS_API_KEY", "dummy-key"), \
         patch("video._tts_elevenlabs", side_effect=RuntimeError("quota")), \
         patch("video._edge", side_effect=fake_edge):
        ok = video.tts("Hello world", out_mp3)
    assert ok is True
    assert out_mp3.exists() and out_mp3.stat().st_size > 1000


def test_youtube_id_extraction_and_metadata(tmp_path):
    assert youtube_upload.extract_youtube_id("https://www.youtube.com/watch?v=dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert youtube_upload.extract_youtube_id("https://youtu.be/dQw4w9WgXcQ?si=abc") == "dQw4w9WgXcQ"
    assert youtube_upload.extract_youtube_id("https://youtube.com/shorts/dQw4w9WgXcQ") == "dQw4w9WgXcQ"
    assert youtube_upload.extract_youtube_id("https://example.com/not-youtube") is None

    content = _sample_content()
    (tmp_path / "content.json").write_text(json.dumps(content), encoding="utf-8")
    (tmp_path / "caption.txt").write_text("Quick summary caption.", encoding="utf-8")
    meta = youtube_upload.build_metadata(tmp_path, blog_post_url="https://ecotechservices.tech/blog/post?slug=quantum-chip-milestone", privacy="unlisted")
    assert len(meta["snippet"]["title"]) <= 100
    assert "#Shorts" in meta["snippet"]["title"]
    assert "https://ecotechservices.tech/blog/post?slug=quantum-chip-milestone" in meta["snippet"]["description"]
    assert meta["status"]["privacyStatus"] == "unlisted"


def test_youtube_upload_updates_blog_html_and_publish_payload(tmp_path):
    content = _sample_content()
    sources = [{"title": "Example Source", "url": "https://example.com/src", "source": "Ex", "text": "body"}]
    (tmp_path / "content.json").write_text(json.dumps(content), encoding="utf-8")
    (tmp_path / "sources.json").write_text(json.dumps(sources), encoding="utf-8")
    (tmp_path / "caption.txt").write_text("Summary caption.", encoding="utf-8")
    (tmp_path / "blog.html").write_text(blog_html.render(content, sources), encoding="utf-8")
    (tmp_path / "video.mp4").write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 64)

    fake_req = MagicMock()
    fake_req.next_chunk.return_value = (None, {"id": "abc123XYZ89"})
    fake_yt = MagicMock()
    fake_yt.videos.return_value.insert.return_value = fake_req

    with patch("youtube_upload._youtube_service", return_value=fake_yt):
        res = youtube_upload.upload_output(tmp_path, privacy="public")

    assert res["video_id"] == "abc123XYZ89"
    assert res["url"] == "https://youtu.be/abc123XYZ89"
    assert (tmp_path / "youtube.json").exists()

    updated_html = (tmp_path / "blog.html").read_text(encoding="utf-8")
    assert "https://youtu.be/abc123XYZ89" in updated_html
    assert "https://www.youtube.com/embed/abc123XYZ89" in updated_html

    parser = StrictHTML5Validator()
    parser.feed(updated_html)
    parser.close()
    assert parser.stack == []
    ld = json.loads("".join(parser.ld_json_chunks))
    assert ld["video"]["@type"] == "VideoObject"
    assert ld["video"]["contentUrl"] == "https://youtu.be/abc123XYZ89"

    # Publish payload carries youtube_url cleanly and strips duplicate inline #watch-video
    fake_proc = MagicMock(returncode=0, stdout='{"ok":true,"id":77,"slug":"quantum-chip-milestone","youtube_url":"https://youtu.be/abc123XYZ89","status":"draft","url":"http://localhost/admin/blog/edit?id=77"}\n', stderr="")
    updated_content = json.loads((tmp_path / "content.json").read_text(encoding="utf-8"))
    with patch.object(publish.config, "env", return_value=""), \
         patch("publish._find_php_with_pdo_mysql", return_value="php"), \
         patch("publish._ecotech_site_root", return_value=tmp_path), \
         patch("publish.subprocess.run", return_value=fake_proc) as run_mock:
        cli_dir = tmp_path / "app" / "cli"
        cli_dir.mkdir(parents=True)
        (cli_dir / "publish_blog.php").write_text("<?php", encoding="utf-8")
        publish.to_ecotech(updated_content, updated_html, "draft", folder=tmp_path)

    sent = json.loads(run_mock.call_args.kwargs["input"])
    assert sent["youtube_url"] == "https://youtu.be/abc123XYZ89"
    assert 'id="watch-video"' not in sent["html"]


def test_elevenlabs_tts_uses_official_sdk_and_default_voice(tmp_path):
    assert video.config.ELEVENLABS_VOICE_ID == "PGnJCOJM679NpBwi71JI"
    out_mp3 = tmp_path / "short_voice.mp3"
    fake_client = MagicMock()
    fake_client.text_to_speech.convert.return_value = [b"ID3" + b"\x00" * 1500]
    with patch.object(video.config, "ELEVENLABS_API_KEY", "dummy-key"), \
         patch.object(video.config, "ELEVENLABS_VOICE_ID", "PGnJCOJM679NpBwi71JI"), \
         patch("elevenlabs.ElevenLabs", return_value=fake_client) as cls_mock:
        ok = video._tts_elevenlabs("Short video narration test.", out_mp3)

    assert ok is True
    assert out_mp3.exists() and out_mp3.stat().st_size > 1000
    cls_mock.assert_called_once_with(api_key="dummy-key")
    call_kwargs = fake_client.text_to_speech.convert.call_args.kwargs
    assert call_kwargs["voice_id"] == "PGnJCOJM679NpBwi71JI"
    assert call_kwargs["text"] == "Short video narration test."


