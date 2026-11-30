"""Gemini calls: choose a topic, then write the blog and the video script from the sources."""
import json
import re
import time

import config
import trends

SCHEMA = """{
  "topic": "short topic name",
  "slug": "lowercase-words-with-hyphens",
  "blog": {
    "title": "max 65 characters, plain and specific",
    "meta_description": "max 155 characters",
    "intro": "2 to 3 sentences that say what happened and why it matters",
    "sections": [ {"heading": "...", "paragraphs": ["..."], "bullets": ["optional"]} ],
    "key_facts": [ {"label": "what the number is", "value": "the number or name, exactly as in the sources"} ],
    "faq": [ {"q": "...", "a": "..."} ],
    "conclusion": "2 to 3 sentences",
    "keywords": ["6 to 8 search keywords"]
  },
  "video": {
    "title": "max 60 characters",
    "scenes": [ {"narration": "spoken sentence(s)", "on_screen": "max 12 words shown on screen"} ],
    "cta": "one short closing line"
  },
  "social": { "caption": "2 to 3 sentences", "hashtags": ["#tag", "..."] }
}"""

RULES = """Hard rules:
- Use ONLY facts that appear in SOURCES. Never invent numbers, dates, names, quotes, acronym expansions, or background claims not stated in SOURCES.
- If SOURCES do not give a detail or number, do not add it from memory. Fewer solid facts are better than many weak ones.
- Attribute important claims to the source name ("according to <source>"). If sources disagree or are unclear, say so.
- Write plain, direct sentences. No hype, no clickbait, no emojis. Never use "it's not X, it's Y", "not just X, Y", or "not merely X; Y".
- Explain technical terms only using facts present in SOURCES.
- Language of all text: {language}.
- Blog: 4 to 6 sections, 700 to 1000 words in total, 4 to 6 key_facts, exactly 3 faq items.
- Video: 5 to 7 scenes. The whole narration must be 100 to 130 words, so the video runs about 50 seconds. The first scene is a hook that states the topic.
- social.hashtags: 4 to 6 hashtags.
Return JSON only, matching this schema exactly:
"""


def _client():
    from google import genai
    from google.genai import types
    if not config.GEMINI_API_KEY:
        raise RuntimeError("Set GEMINI_API_KEY in .env")
    return genai.Client(api_key=config.GEMINI_API_KEY, http_options=types.HttpOptions(api_version="v1beta"))


def _json_call(prompt, temperature=0.4, tries=3, backoff=2.0):
    from google.genai import types
    client = _client()
    last = None
    for attempt in range(tries):
        try:
            resp = client.models.generate_content(
                model=config.GEMINI_MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(response_mime_type="application/json", temperature=temperature),
            )
            text = (resp.text or "").strip()
            text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()
            return json.loads(text)
        except Exception as e:
            last = e
            msg = str(e)
            if "404" in msg or "401" in msg or "403" in msg or "NOT_FOUND" in msg:
                break
            if attempt < tries - 1:
                time.sleep(backoff * (2 ** attempt))
    raise RuntimeError(f"Model did not return valid JSON: {last}")


def pick_topics(cands, used, n=3):
    """Return up to n candidate entries, best first. Falls back to a keyword filter if Gemini is unavailable."""
    used_l = {u.lower() for u in used}
    pool = [c for c in cands if c["title"].lower() not in used_l]
    seen, uniq = set(), []
    for c in pool:
        if c["title"].lower() not in seen:
            seen.add(c["title"].lower())
            uniq.append(c)
    uniq = uniq[:70]
    if not uniq:
        return []
    try:
        listing = "\n".join(f"{i}: {c['title']} [{c['origin']}] {c['traffic']}" for i, c in enumerate(uniq))
        prompt = (
            "You choose topics for an educational technology and science channel.\n"
            "From the list, choose up to 3 topics that are clearly about technology or science, are newsworthy today, "
            "and can be explained accurately to a general audience. Skip sports, entertainment, politics, crime, "
            "celebrity and finance news. Prefer topics that appear in more than one source.\n"
            f"Already covered (do not repeat or closely repeat): {sorted(used)[-30:]}\n\n"
            f"LIST:\n{listing}\n\n"
            'Return JSON only: {"picks": [{"index": 0, "search_query": "good news search query for this topic"}]}')
        picks = _json_call(prompt, temperature=0.2).get("picks", [])
        out = []
        for p in picks[:n]:
            c = dict(uniq[int(p["index"])])
            c["search_query"] = p.get("search_query") or c["title"]
            out.append(c)
        if out:
            return out
    except Exception as e:
        print(f"  topic selection with Gemini failed ({e}); using keyword filter")
    return [c for c in uniq if trends.is_tech_science(c["title"])][:n]


def _validate(c):
    p = []
    try:
        b, v = c["blog"], c["video"]
        words = len(re.findall(r"\w+", " ".join([b["intro"], b["conclusion"]] +
                    [x for s in b["sections"] for x in s["paragraphs"]])))
        nar = len(re.findall(r"\w+", " ".join(s["narration"] for s in v["scenes"])))
        if not 4 <= len(b["sections"]) <= 6: p.append("blog needs 4 to 6 sections")
        if words < 600: p.append(f"blog has only {words} words, needs 700 to 1000")
        if not 4 <= len(b["key_facts"]) <= 6: p.append("key_facts must have 4 to 6 items")
        if len(b["faq"]) != 3: p.append("faq must have exactly 3 items")
        if not 5 <= len(v["scenes"]) <= 7: p.append("video needs 5 to 7 scenes")
        if not 90 <= nar <= 150: p.append(f"narration has {nar} words, needs 100 to 130")
        if not 4 <= len(c["social"]["hashtags"]) <= 6: p.append("need 4 to 6 hashtags")
        if len(b["title"]) > 70: p.append("blog title too long")
    except (KeyError, TypeError) as e:
        p.append(f"missing or malformed field: {e}")
    return p


def generate(topic, sources, tries=3):
    src_text = "\n\n".join(
        f"[{i + 1}] {s['source'] or 'source'} | {s['title']}\nURL: {s['url']}\n{s['text']}" for i, s in enumerate(sources))
    base = (f"You are an editor for a technology and science education channel (brand: {config.BRAND}).\n"
            f"Write one blog post and one short-video script about: {topic}\n\n"
            + RULES.format(language=config.LANGUAGE_NAME) + SCHEMA + f"\n\nSOURCES:\n{src_text}")
    prompt, content = base, None
    for attempt in range(tries):
        content = _json_call(prompt)
        problems = _validate(content)
        if not problems:
            return content
        print(f"  draft {attempt + 1} had problems: {problems}")
        prompt = base + "\n\nYour previous draft had these problems. Fix all of them and return the full JSON again:\n- " + "\n- ".join(problems)
    content["_warnings"] = problems
    return content
