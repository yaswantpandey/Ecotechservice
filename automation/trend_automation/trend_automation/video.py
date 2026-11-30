"""Build a 1080x1920 vertical video: PyAV kinetic-type engine (from make_reel.py) with ffmpeg slide fallback."""
import asyncio
from fractions import Fraction
from pathlib import Path
import re
import shutil
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import config

W, H, FPS = 1080, 1920, 30
SAFE_TOP, SAFE_BOTTOM = 230, 400          # keep all text clear of top 230 px and bottom 400 px
SIDE = 80
SAFE_W = W - 2 * SIDE
SR = 44100
FADE_IN = 0.25
FADE_OUT = 0.15

BG, FG, MUTED, ACCENT, LINE = (
    tuple(int(c[i:i + 2], 16) for i in (1, 3, 5))
    for c in (config.BG, config.FG, config.MUTED, config.ACCENT, config.LINE)
)

FONTS = {
    True: [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/Nirmala.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
    ],
    False: [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ],
}


def font(size, bold=True):
    paths = ([config.FONT_PATH] if config.FONT_PATH else []) + FONTS[bold]
    for p in paths:
        if p and Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)


def wrap(draw, text, fnt, max_w):
    lines, cur = [], ""
    for word in text.split():
        t = (cur + " " + word).strip()
        if draw.textlength(t, font=fnt) <= max_w:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


def _ease_out(p):
    p = min(max(p, 0.0), 1.0)
    return 1.0 - (1.0 - p) ** 3


def _parse_tokens(text, accent):
    """Parse '*accent*' spans and '\\n' line breaks into [(word, colour|None), ...]."""
    tokens, buf, on = [], "", False
    for ch in text:
        if ch == "*":
            tokens.extend((w, accent if on else None) for w in buf.split())
            buf, on = "", not on
        elif ch == "\n":
            tokens.extend((w, accent if on else None) for w in buf.split())
            buf = ""
            tokens.append((None, None))
        else:
            buf += ch
    tokens.extend((w, accent if on else None) for w in buf.split())

    merged = []
    for word, colour in tokens:
        if word and merged and merged[-1][0] and word[0] in ".,;:!?%)":
            prev, prev_colour = merged[-1]
            merged[-1] = (prev + word, prev_colour)
        else:
            merged.append((word, colour))
    return merged


def _build_text_layer(text, max_w, max_h, align="left", start_size=74, min_size=44):
    """Render kinetic beat text as an RGBA layer within max_w x max_h."""
    probe = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    size = start_size
    fnt = font(size, bold=True)
    lines = []

    while size >= min_size:
        fnt = font(size, bold=True)
        space = probe.textlength(" ", font=fnt)
        line_h = int(size * 1.26)
        lines, cur, cur_w = [], [], 0.0
        for word, colour in _parse_tokens(text, ACCENT):
            if word is None:
                lines.append(cur)
                cur, cur_w = [], 0.0
                continue
            w = probe.textlength(word, font=fnt)
            add = w if not cur else space + w
            if cur and cur_w + add > max_w:
                lines.append(cur)
                cur, cur_w = [(word, colour)], w
            else:
                cur.append((word, colour))
                cur_w += add
        lines.append(cur)
        lines = [ln for ln in lines if ln] or [[(" ", None)]]
        if len(lines) * line_h <= max_h:
            break
        size -= 4

    line_h = int(size * 1.26)
    space = probe.textlength(" ", font=fnt)
    block_h = len(lines) * line_h
    layer = Image.new("RGBA", (max_w + 8, block_h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    for li, line in enumerate(lines):
        widths = [probe.textlength(w, font=fnt) for w, _ in line]
        total = sum(widths) + space * max(0, len(line) - 1)
        x = 0.0 if align == "left" else max(0.0, (max_w - total) / 2.0)
        y = li * line_h + (line_h - size) * 0.25
        for (word, colour), w in zip(line, widths):
            d.text((x, y), word, font=fnt, fill=(colour or FG) + (255,))
            x += w + space
    return layer


def _build_stats_layer(facts, max_w, max_h):
    """Render KEY NUMBERS table strictly within max_w x max_h."""
    layer = Image.new("RGBA", (max_w + 8, max_h + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    y = 0
    d.text((0, y), "KEY NUMBERS", font=font(38, bold=True), fill=ACCENT + (255,))
    y += 72
    for f in facts[:4]:
        if y + 120 > max_h:
            break
        d.line((0, y, max_w, y), fill=LINE + (255,), width=3)
        y += 22
        vf, size = font(68, bold=True), 68
        while d.textlength(str(f["value"]), font=vf) > max_w and size > 36:
            size -= 6
            vf = font(size, bold=True)
        d.text((0, y), str(f["value"]), font=vf, fill=FG + (255,))
        y += size + 12
        for line in wrap(d, str(f["label"]), font(36, bold=False), max_w)[:2]:
            d.text((0, y), line, font=font(36, bold=False), fill=MUTED + (255,))
            y += 44
        y += 26
    return layer


def _base(title, idx, total):
    """Solid navy plate with safe-zone header, rule, and progress bar (y=230..1520)."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    # Top header starts strictly at SAFE_TOP (230 px)
    d.rectangle((SIDE, SAFE_TOP + 8, SIDE + 14, SAFE_TOP + 22), fill=ACCENT)
    d.text((SIDE + 26, SAFE_TOP), config.BRAND.upper(), font=font(32, bold=True), fill=ACCENT)

    y = SAFE_TOP + 58
    for line in wrap(d, title, font(40, bold=False), SAFE_W)[:2]:
        d.text((SIDE, y), line, font=font(40, bold=False), fill=MUTED)
        y += 52
    d.rectangle((SIDE, y + 16, SIDE + 160, y + 22), fill=ACCENT)

    # Bottom progress bar & counter sit strictly above H - SAFE_BOTTOM (1520 px)
    py = H - SAFE_BOTTOM - 36  # 1484
    d.rectangle((SIDE, py, W - SIDE, py + 6), fill=LINE)
    d.rectangle((SIDE, py, SIDE + int(SAFE_W * (idx + 1) / total), py + 6), fill=ACCENT)
    d.text((SIDE, py - 52), f"{idx + 1:02d} / {total:02d}", font=font(32, bold=False), fill=MUTED)

    return img, d, y + 72


async def _edge(text, voice, path):
    import edge_tts
    await edge_tts.Communicate(text, voice).save(path)


def _tts_elevenlabs(text, path):
    """Synthesize speech via ElevenLabs REST API. Returns True on success."""
    import requests

    if not config.ELEVENLABS_API_KEY:
        return False
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{config.ELEVENLABS_VOICE_ID}"
    r = requests.post(
        url,
        headers={
            "xi-api-key": config.ELEVENLABS_API_KEY,
            "accept": "audio/mpeg",
            "content-type": "application/json",
        },
        params={"output_format": "mp3_44100_128"},
        json={
            "text": text,
            "model_id": config.ELEVENLABS_MODEL_ID,
            "voice_settings": {"stability": 0.45, "similarity_boost": 0.75},
        },
        timeout=60,
    )
    if r.status_code == 200 and len(r.content) > 1000:
        Path(path).write_bytes(r.content)
        return True
    raise RuntimeError(f"ElevenLabs HTTP {r.status_code}: {r.text[:160]}")


def tts(text, path):
    """Single voice-over hook. Uses ElevenLabs when configured, falling back to edge-tts."""
    if config.ELEVENLABS_API_KEY:
        try:
            if _tts_elevenlabs(text, path):
                return True
        except Exception as e:
            print(f"  ElevenLabs TTS unavailable ({e}); falling back to edge-tts")

    for attempt in range(3):
        try:
            asyncio.run(_edge(text, config.TTS_VOICE, str(path)))
            if Path(path).exists() and Path(path).stat().st_size > 1000:
                return True
        except Exception as e:
            if attempt < 2:
                time.sleep(1.0 * (2 ** attempt))
            else:
                print(f"  voice-over failed ({e}); this scene will be silent")
    return False


def _load_audio_pyav(path, sr=SR):
    """Decode an audio file to stereo float32 ndarray at `sr` using PyAV."""
    import av
    with av.open(str(path)) as c:
        res = av.AudioResampler(format="fltp", layout="stereo", rate=sr)
        chunks = []
        for frame in c.decode(audio=0):
            chunks.extend(f.to_ndarray() for f in res.resample(frame))
        chunks.extend(f.to_ndarray() for f in res.resample(None))
    return np.concatenate(chunks, axis=1) if chunks else np.zeros((2, 0), np.float32)


def _prepare_scenes(content):
    v, b = content["video"], content["blog"]
    scenes = []
    for i, s in enumerate(v["scenes"]):
        scenes.append({
            "kind": "hook" if i == 0 else "body",
            "narration": s["narration"],
            "on_screen": s["on_screen"],
        })
    scenes.append({"kind": "stats", "narration": "", "facts": b["key_facts"]})
    cta_text = v["cta"].strip()
    if config.BRAND.lower() in cta_text.lower():
        cta_screen = re.sub(re.escape(config.BRAND), f"*{config.BRAND}*", cta_text, flags=re.I)
    else:
        cta_screen = f"{cta_text}\n*{config.BRAND}*"
    scenes.append({
        "kind": "cta",
        "narration": cta_text,
        "on_screen": cta_screen,
    })
    return scenes


def srt_time(t):
    h, m, s = int(t // 3600), int(t % 3600 // 60), t % 60
    return f"{h:02d}:{m:02d}:{int(s):02d},{int((s % 1) * 1000):03d}"


def _build_pyav(content, out_dir):
    """Primary video builder adapted from cybersecurityAivideo/make_reel.py (PyAV + Pillow)."""
    import av

    out_dir = Path(out_dir)
    work = out_dir / "_work"
    work.mkdir(parents=True, exist_ok=True)

    title = content["video"]["title"]
    scenes = _prepare_scenes(content)
    total = len(scenes)

    t = 0.0
    srt_lines = []
    timeline = []
    for i, s in enumerate(scenes):
        mp3 = work / f"s{i:02d}.mp3"
        has_audio = bool(s.get("narration")) and tts(s["narration"], mp3)
        audio = _load_audio_pyav(mp3, SR) if has_audio else np.zeros((2, 0), np.float32)
        if audio.shape[1] > 0:
            dur = audio.shape[1] / SR + 0.45
        elif s.get("narration"):
            dur = max(3.5, len(s["narration"].split()) / 2.4 + 0.5)
        else:
            dur = 4.0

        base_img, _, body_top = _base(title, i, total)
        body_bottom = H - SAFE_BOTTOM - 108  # 1412, well clear of counter & progress bar
        avail_h = max(200, body_bottom - body_top)

        if s["kind"] == "stats":
            layer = _build_stats_layer(s["facts"], SAFE_W, avail_h)
            layer_x = SIDE
            layer_y = body_top + max(0, (avail_h - layer.height) // 4)
        elif s["kind"] in ("hook", "cta"):
            start_sz = 84 if s["kind"] == "hook" else 76
            layer = _build_text_layer(s["on_screen"], SAFE_W, avail_h, align="center", start_size=start_sz, min_size=44)
            layer_x = SIDE
            layer_y = body_top + max(0, (avail_h - layer.height) // 3)
        else:
            text_w = SAFE_W - 34
            layer = _build_text_layer(s["on_screen"], text_w, avail_h, align="left", start_size=72, min_size=44)
            layer_x = SIDE + 34
            layer_y = body_top + max(0, (avail_h - layer.height) // 3)

        timeline.append({
            "kind": s["kind"],
            "start": t,
            "dur": dur,
            "audio": audio,
            "base": base_img,
            "layer": layer,
            "lx": layer_x,
            "ly": layer_y,
        })
        if s.get("narration"):
            srt_lines.append(
                f"{len(srt_lines) + 1}\n{srt_time(t)} --> {srt_time(t + max(0.5, dur - 0.3))}\n{s['narration']}\n"
            )
        t += dur

    total_dur = max(0.5, t)
    master = np.zeros((2, int(total_dur * SR) + 1024), np.float32)
    for item in timeline:
        audio = item["audio"]
        if audio.shape[1] > 0:
            at = int(item["start"] * SR)
            end = min(master.shape[1], at + audio.shape[1])
            master[:, at:end] += audio[:, : end - at]
    master = np.clip(master, -1.0, 1.0)

    final = out_dir / "video.mp4"
    out = av.open(str(final), "w", format="mp4")
    try:
        vs = out.add_stream("libx264", rate=FPS)
        vs.width, vs.height, vs.pix_fmt = W, H, "yuv420p"
        vs.options = {"crf": "20", "preset": "veryfast"}

        ast = out.add_stream("aac", rate=SR)
        ast.layout = "stereo"
        ast.time_base = Fraction(1, SR)

        n_frames = int(round(total_dur * FPS))
        seg_idx = 0
        for k in range(n_frames):
            tsec = k / FPS
            while seg_idx + 1 < len(timeline) and tsec >= timeline[seg_idx]["start"] + timeline[seg_idx]["dur"]:
                seg_idx += 1
            item = timeline[seg_idx]
            local = tsec - item["start"]
            alpha = _ease_out(local / FADE_IN)
            remaining = item["dur"] - local
            if remaining < FADE_OUT:
                alpha *= _ease_out(remaining / FADE_OUT)

            img = item["base"].copy()
            if alpha > 0.01:
                lyr = item["layer"]
                if alpha < 0.999:
                    lyr = lyr.copy()
                    lyr.putalpha(lyr.getchannel("A").point(lambda a: int(a * alpha)))
                img.paste(lyr, (item["lx"], item["ly"]), lyr)
                if item["kind"] == "body":
                    d = ImageDraw.Draw(img)
                    rh = max(24, int(lyr.height * 0.72))
                    ry = item["ly"] + max(0, (lyr.height - rh) // 2)
                    d.line((SIDE, ry, SIDE, ry + rh), fill=ACCENT, width=6)

            frame = av.VideoFrame.from_image(img)
            frame.pts = k
            frame.time_base = Fraction(1, FPS)
            for pkt in vs.encode(frame):
                out.mux(pkt)

        for pkt in vs.encode():
            out.mux(pkt)

        pos = 0
        total_samples = int(round(total_dur * SR))
        for i in range(0, total_samples, 1024):
            chunk = np.ascontiguousarray(master[:, i : min(i + 1024, total_samples)])
            if chunk.shape[1] == 0:
                break
            fr = av.AudioFrame.from_ndarray(chunk, format="fltp", layout="stereo")
            fr.sample_rate = SR
            fr.pts = pos
            fr.time_base = Fraction(1, SR)
            pos += chunk.shape[1]
            for pkt in ast.encode(fr):
                out.mux(pkt)
        for pkt in ast.encode():
            out.mux(pkt)
    finally:
        out.close()

    srt_path = out_dir / "captions.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
    return final, srt_path


# ── Fallback slide builder (ffmpeg) ─────────────────────────────────────────

def _ffmpeg_bin():
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def _ffprobe_bin():
    return shutil.which("ffprobe")


def duration(path):
    probe = _ffprobe_bin()
    if probe:
        r = subprocess.run(
            [probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
            capture_output=True, text=True,
        )
        try:
            return float(r.stdout.strip())
        except ValueError:
            return 0.0
    try:
        import av
        with av.open(str(path)) as c:
            return float(c.duration) / av.time_base if c.duration else 0.0
    except Exception:
        return 0.0


def slide_text(title, text, idx, total, path):
    img, d, y = _base(title, idx, total)
    clean_text = text.replace("*", "")
    avail = (H - SAFE_BOTTOM - 108) - y
    size = 76
    fnt = font(size)
    lines = wrap(d, clean_text, fnt, SAFE_W)
    while len(lines) * (size + 18) > avail and size > 44:
        size -= 6
        fnt = font(size)
        lines = wrap(d, clean_text, fnt, SAFE_W)
    y += max(0, (avail - len(lines) * (size + 18)) // 3)
    for line in lines:
        d.text((SIDE, y), line, font=fnt, fill=FG)
        y += size + 18
    img.save(path)


def slide_stats(title, facts, idx, total, path):
    img, _, y = _base(title, idx, total)
    avail = (H - SAFE_BOTTOM - 108) - y
    layer = _build_stats_layer(facts, SAFE_W, max(200, avail))
    img.paste(layer, (SIDE, y), layer)
    img.save(path)


def _build_slides_ffmpeg(content, out_dir):
    """Fallback slide builder using ffmpeg."""
    ffmpeg = _ffmpeg_bin()
    if not ffmpeg:
        raise RuntimeError("Neither PyAV nor ffmpeg is available to render video")

    out_dir = Path(out_dir)
    work = out_dir / "_work"
    work.mkdir(parents=True, exist_ok=True)
    v, b = content["video"], content["blog"]
    scenes = [{"kind": "text", "narration": s["narration"], "on_screen": s["on_screen"]} for s in v["scenes"]]
    scenes.append({"kind": "stats", "narration": "", "facts": b["key_facts"]})
    scenes.append({"kind": "text", "narration": v["cta"], "on_screen": f"{v['cta']}  {config.BRAND}"})
    total = len(scenes)
    clips, srt, t = [], [], 0.0
    for i, s in enumerate(scenes):
        png, mp3, mp4 = work / f"s{i:02d}.png", work / f"s{i:02d}.mp3", work / f"s{i:02d}.mp4"
        (slide_stats(v["title"], s["facts"], i, total, png) if s["kind"] == "stats"
         else slide_text(v["title"], s["on_screen"], i, total, png))
        has_audio = bool(s["narration"]) and tts(s["narration"], mp3)
        if has_audio:
            dur = max(2.0, duration(mp3) + 0.5)
        else:
            dur = max(3.5, len(s["narration"].split()) / 2.4 + 0.5) if s["narration"] else 4.0
        cmd = [ffmpeg, "-y", "-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", str(png)]
        cmd += ["-i", str(mp3)] if has_audio else ["-f", "lavfi", "-t", f"{dur:.2f}", "-i", "anullsrc=r=44100:cl=stereo"]
        cmd += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
                "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-af", "apad", "-shortest", str(mp4)]
        subprocess.run(cmd, check=True, capture_output=True)
        clips.append(mp4)
        if s["narration"]:
            srt.append(f"{len(srt) + 1}\n{srt_time(t)} --> {srt_time(t + dur - 0.3)}\n{s['narration']}\n")
        t += dur
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{c.name}'\n" for c in clips), encoding="utf-8")
    final = out_dir / "video.mp4"
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", "-movflags", "+faststart", str(final)],
        check=True, capture_output=True,
    )
    srt_path = out_dir / "captions.srt"
    srt_path.write_text("\n".join(srt), encoding="utf-8")
    return final, srt_path


def build(content, out_dir):
    """content is the writer JSON. Returns (video_path, srt_path)."""
    try:
        return _build_pyav(content, out_dir)
    except Exception as e:
        print(f"  PyAV video builder failed ({e}); falling back to ffmpeg slide builder")
        return _build_slides_ffmpeg(content, out_dir)
