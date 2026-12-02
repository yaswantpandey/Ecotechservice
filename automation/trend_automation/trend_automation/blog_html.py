"""Render the blog as one self-contained, valid HTML5 page. All text is escaped."""
import html
import json
import re
from datetime import date

import config
from youtube_upload import extract_youtube_id


def esc(s):
    return html.escape(str(s), quote=True)


def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "section"


CSS = f"""
:root{{--bg:{config.BG};--fg:{config.FG};--muted:{config.MUTED};--accent:{config.ACCENT};--line:{config.LINE}}}
*{{box-sizing:border-box}}
html{{background:var(--bg);color-scheme:dark}}
body{{margin:0;color:var(--fg);font:18px/1.75 -apple-system,"Segoe UI",Roboto,Helvetica,Arial,"Noto Sans","Noto Sans Devanagari",sans-serif}}
.skip{{position:absolute;left:-999px}} .skip:focus{{left:12px;top:12px;background:var(--fg);color:var(--bg);padding:8px 12px}}
main{{max-width:720px;margin:0 auto;padding:56px 20px 96px}}
h1{{font-size:2.3rem;line-height:1.2;margin:0 0 16px}}
h2{{font-size:1.55rem;line-height:1.3;margin:56px 0 14px;padding-top:16px;border-top:3px solid var(--accent)}}
h3{{font-size:1.15rem;margin:28px 0 6px}}
p{{margin:0 0 18px}} ul,ol{{padding-left:1.3rem;margin:0 0 18px}} li{{margin-bottom:8px}}
a{{color:var(--accent);text-decoration:underline;text-underline-offset:3px}}
a:focus-visible{{outline:2px solid var(--fg);outline-offset:3px}}
.meta{{color:var(--muted);font-size:.95rem;margin:0 0 28px}}
.lead{{font-size:1.2rem;border-left:4px solid var(--accent);padding-left:16px}}
nav.toc{{border:1px solid var(--line);padding:16px 20px;margin:0 0 8px}}
nav.toc p{{margin:0 0 8px;color:var(--muted);font-size:.9rem;text-transform:uppercase;letter-spacing:.06em}}
nav.toc ol{{margin:0}}
table{{width:100%;border-collapse:collapse;margin:0 0 18px}}
th,td{{text-align:left;padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{color:var(--muted);font-weight:600;width:55%}} td{{font-weight:700}}
.video-box{{margin:0 0 18px;border:1px solid var(--line);padding:12px}}
.video-frame{{position:relative;padding-bottom:56.25%;height:0;overflow:hidden;margin-bottom:10px}}
.video-frame iframe{{position:absolute;top:0;left:0;width:100%;height:100%;border:0}}
.note{{color:var(--muted);font-size:.95rem;border-top:1px solid var(--line);margin-top:56px;padding-top:16px}}
footer{{color:var(--muted);font-size:.95rem;margin-top:40px}}
"""


def render(content, sources, today=None, lang="en", cover_filename=None, youtube_url=None):
    b = content["blog"]
    today = today or date.today().isoformat()
    url = f"{config.SITE_URL}/{content.get('slug', slug(b['title']))}.html" if config.SITE_URL else ""
    cover_url = f"{config.SITE_URL}/{cover_filename}" if (config.SITE_URL and cover_filename) else ""

    raw_yt = youtube_url or (content.get("youtube") or {}).get("url") or ""
    yt_id = extract_youtube_id(raw_yt)
    yt_watch = f"https://youtu.be/{yt_id}" if yt_id else ""
    yt_embed = f"https://www.youtube.com/embed/{yt_id}" if yt_id else ""

    ld = {"@context": "https://schema.org", "@type": "Article", "headline": b["title"],
          "description": b["meta_description"], "datePublished": today, "dateModified": today,
          "inLanguage": lang, "author": {"@type": "Person", "name": config.BRAND},
          "keywords": ", ".join(b.get("keywords", []))}
    if url:
        ld["mainEntityOfPage"] = url
    if cover_url:
        ld["image"] = cover_url
    if yt_id:
        ld["video"] = {
            "@type": "VideoObject",
            "name": (content.get("video") or {}).get("title") or b["title"],
            "description": b["meta_description"],
            "thumbnailUrl": f"https://i.ytimg.com/vi/{yt_id}/hqdefault.jpg",
            "uploadDate": today,
            "embedUrl": yt_embed,
            "contentUrl": yt_watch,
        }
    ld_json = json.dumps(ld, ensure_ascii=False).replace("</", "<\\/")

    words = len(re.findall(r"\w+", " ".join([b["intro"], b["conclusion"]] +
                [p for s in b["sections"] for p in s["paragraphs"]])))
    minutes = max(1, round(words / 200))

    sections = [
        s for s in b["sections"]
        if not (s["heading"].strip().lower() == "conclusion" and b.get("conclusion"))
    ]
    toc = "".join(f'<li><a href="#{esc(slug(s["heading"]))}">{esc(s["heading"])}</a></li>' for s in sections)
    body = []
    for s in sections:
        body.append(f'<section id="{esc(slug(s["heading"]))}"><h2>{esc(s["heading"])}</h2>')
        body += [f"<p>{esc(p)}</p>" for p in s["paragraphs"]]
        if s.get("bullets"):
            body.append("<ul>" + "".join(f"<li>{esc(x)}</li>" for x in s["bullets"]) + "</ul>")
        body.append("</section>")
    facts = "".join(f"<tr><th scope='row'>{esc(f['label'])}</th><td>{esc(f['value'])}</td></tr>" for f in b["key_facts"])
    faq = "".join(f"<h3>{esc(q['q'])}</h3><p>{esc(q['a'])}</p>" for q in b["faq"])
    srcs = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener noreferrer" target="_blank">{esc(s["title"] or s["url"])}</a>'
                   + (f" ({esc(s['source'])})" if s.get("source") else "") + "</li>" for s in sources)
    canon = f'<link rel="canonical" href="{esc(url)}">' if url else ""
    og_img = f'<meta property="og:image" content="{esc(cover_url)}">' if cover_url else ""
    cover_fig = (
        f'<figure style="margin:0 0 28px"><img src="{esc(cover_filename)}" alt="{esc(b["title"])}" '
        f'width="1200" height="750" style="display:block;width:100%;height:auto;border:1px solid var(--line)"></figure>'
        if cover_filename else ""
    )
    video_sec = (
        f'<section id="watch-video"><h2>Watch the video summary</h2>'
        f'<div class="video-box"><div class="video-frame">'
        f'<iframe src="{esc(yt_embed)}" title="{esc(b["title"])}" '
        f'allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
        f'allowfullscreen loading="lazy"></iframe></div>'
        f'<p><a href="{esc(yt_watch)}" target="_blank" rel="noopener noreferrer">Watch on YouTube</a></p>'
        f'</div></section>'
        if yt_id else ""
    )
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(b['title'])}</title>
<meta name="description" content="{esc(b['meta_description'])}">
<meta name="keywords" content="{esc(', '.join([config.BRAND] + b.get('keywords', [])))}">
<meta name="author" content="{esc(config.BRAND)}">
<meta property="og:type" content="article">
<meta property="og:title" content="{esc(b['title'])}">
<meta property="og:description" content="{esc(b['meta_description'])}">
{og_img}
<meta name="twitter:card" content="summary">
{canon}
<script type="application/ld+json">{ld_json}</script>
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#content">Skip to content</a>
<main id="content">
<article>
<header>
<h1>{esc(b['title'])}</h1>
<p class="meta">By {esc(config.BRAND)} &middot; <time datetime="{esc(today)}">{esc(today)}</time> &middot; {minutes} min read</p>
</header>
{cover_fig}
<p class="lead">{esc(b['intro'])}</p>
<nav class="toc" aria-label="Contents"><p>Contents</p><ol>{toc}</ol></nav>
{''.join(body)}
{video_sec}
<section id="key-facts"><h2>Key facts</h2><table><tbody>{facts}</tbody></table></section>
<section id="faq"><h2>Frequently asked questions</h2>{faq}</section>
<section id="conclusion"><h2>Conclusion</h2><p>{esc(b['conclusion'])}</p></section>
<section id="sources"><h2>Sources</h2><ol>{srcs}</ol></section>
<p class="note">This article was written with AI assistance from the sources listed above and reviewed before publishing. Check the original sources for the latest details.</p>
</article>
<footer>{esc(config.BRAND)}</footer>
</main>
</body>
</html>
"""
