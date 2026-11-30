"""Fetch the text of source articles so the writer can use real facts only."""
import trafilatura

import trends

MIN_TOTAL_CHARS = 900


class InsufficientSources(Exception):
    pass


def fetch_text(url, limit=6000):
    try:
        r = trends.get_with_retry(url, headers=trends.UA, timeout=20, tries=2, backoff=1.0, allow_redirects=True)
        if r.status_code != 200:
            return ""
        return (trafilatura.extract(r.text, include_comments=False, include_tables=False) or "")[:limit]
    except Exception:
        return ""


def search_news(query, geo):
    try:
        r = trends.get_with_retry(trends.news_url_search(query, geo), headers=trends.UA, timeout=20, tries=3, backoff=1.5)
        r.raise_for_status()
        return trends.parse_news_rss(r.content)[:8]
    except Exception:
        return []


def gather(entry, geo, max_sources=4):
    articles = list(entry.get("articles", []))
    if len(articles) < 3:
        articles += search_news(entry.get("search_query") or entry["title"], geo)
    seen, sources = set(), []
    for a in articles:
        if len(sources) >= max_sources:
            break
        key = (a.get("title") or a["url"]).lower()
        if key in seen:
            continue
        seen.add(key)
        text = fetch_text(a["url"])
        if len(text) < 400:                      # page blocked or redirect: fall back to the feed snippet
            text = " ".join(x for x in (a.get("title", ""), a.get("snippet", "")) if x)
        if len(text) >= 60:
            sources.append({"title": a.get("title", ""), "url": a["url"], "source": a.get("source", ""), "text": text})
    if sum(len(s["text"]) for s in sources) < MIN_TOTAL_CHARS or len(sources) < 2:
        raise InsufficientSources(f"not enough source text for '{entry['title']}'")
    return sources
