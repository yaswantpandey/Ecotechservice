"""Generate a 16:10 editorial cover image for a blog post (Gemini Image with Pillow fallback)."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

import config
import video

COVER_W, COVER_H = 1200, 750
BG, FG, MUTED, ACCENT, LINE = video.BG, video.FG, video.MUTED, video.ACCENT, video.LINE


def _build_gemini_cover(content, out_path):
    from google import genai
    from google.genai import types

    if not config.GEMINI_API_KEY:
        raise RuntimeError("GEMINI_API_KEY is not set")

    b = content["blog"]
    prompt = (
        f"Minimal flat editorial illustration for a technology and science article titled '{b['title']}'. "
        f"Topic summary: {b.get('meta_description', '')}. "
        f"Visual style: solid deep navy background ({config.BG}), crisp warm off-white ({config.FG}) "
        f"and slate ({config.LINE}) geometric lines, single safety-orange accent ({config.ACCENT}). "
        "Clean vector-like editorial composition, 16:10 landscape, no text, no letters, no numbers, "
        "no gradients, no drop shadows, no neon glow, no watermarks."
    )
    client = genai.Client(
        api_key=config.GEMINI_API_KEY,
        http_options=types.HttpOptions(api_version="v1beta"),
    )
    resp = client.models.generate_content(
        model=config.GEMINI_IMAGE_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(response_modalities=["IMAGE"]),
    )
    for cand in getattr(resp, "candidates", []) or []:
        for part in getattr(cand.content, "parts", []) or []:
            inline = getattr(part, "inline_data", None)
            if inline and getattr(inline, "data", None):
                out_path.write_bytes(inline.data)
                return out_path
    raise RuntimeError("Gemini returned no image bytes")


def _build_pillow_cover(content, out_path):
    """Deterministic Rule-3-compliant 1200x750 editorial cover card fallback."""
    b = content["blog"]
    img = Image.new("RGB", (COVER_W, COVER_H), BG)
    d = ImageDraw.Draw(img)

    pad = 84
    max_w = COVER_W - 2 * pad

    # Brand badge + square marker
    d.rectangle((pad, pad + 6, pad + 16, pad + 22), fill=ACCENT)
    d.text((pad + 30, pad), config.BRAND.upper(), font=video.font(28, bold=True), fill=ACCENT)

    # Headline
    y = pad + 74
    size = 64
    fnt = video.font(size, bold=True)
    lines = video.wrap(d, b["title"], fnt, max_w)
    while len(lines) > 3 and size > 42:
        size -= 4
        fnt = video.font(size, bold=True)
        lines = video.wrap(d, b["title"], fnt, max_w)
    for line in lines[:4]:
        d.text((pad, y), line, font=fnt, fill=FG)
        y += int(size * 1.24)

    # Accent divider
    y += 22
    d.rectangle((pad, y, pad + 140, y + 6), fill=ACCENT)

    # Subtitle / meta description
    y += 32
    sub_fnt = video.font(30, bold=False)
    for line in video.wrap(d, b.get("meta_description", ""), sub_fnt, max_w)[:3]:
        if y + 40 > COVER_H - 150:
            break
        d.text((pad, y), line, font=sub_fnt, fill=MUTED)
        y += 40

    # Bottom key-facts strip
    facts = b.get("key_facts") or []
    if facts:
        strip_y = COVER_H - 125
        d.line((pad, strip_y, COVER_W - pad, strip_y), fill=LINE, width=2)
        col_w = max_w // min(3, len(facts))
        for idx, fact in enumerate(facts[:3]):
            fx = pad + idx * col_w
            d.text((fx, strip_y + 20), str(fact["value"])[:22], font=video.font(32, bold=True), fill=FG)
            d.text((fx, strip_y + 62), str(fact["label"])[:28], font=video.font(22, bold=False), fill=MUTED)

    img.save(out_path, format="PNG")
    return out_path


def build(content, out_dir):
    """Generate `cover.png` inside `out_dir` and return its Path."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "cover.png"
    try:
        return _build_gemini_cover(content, out_path)
    except Exception as e:
        print(f"  Gemini cover image skipped ({str(e)[:120]}); building editorial PNG cover")
        return _build_pillow_cover(content, out_path)
