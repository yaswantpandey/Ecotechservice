"""Fetch the text of source articles so the writer can use real facts only."""
import re
import urllib.parse
import xml.etree.ElementTree as ET
import requests
import trafilatura

import trends

MIN_TOTAL_CHARS = 900


class InsufficientSources(Exception):
    pass


def unwrap_url(url):
    m = re.search(r'[?&]url=([^&]+)', url)
    if m:
        try:
            return urllib.parse.unquote(m.group(1))
        except Exception:
            pass
    return url


def fetch_text(url, limit=6000):
    url = unwrap_url(url)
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


def search_bing(query):
    try:
        url = f"https://www.bing.com/news/search?q={requests.utils.quote(query)}&format=rss"
        r = trends.get_with_retry(url, headers=trends.UA, timeout=15)
        if r.status_code != 200:
            return []
        root = ET.fromstring(r.content)
        items = []
        for item in root.iter('item'):
            title = (item.findtext('title') or '').strip()
            link = unwrap_url((item.findtext('link') or '').strip())
            desc = (item.findtext('description') or '').strip()
            if link:
                items.append({'title': title, 'url': link, 'source': 'bing_news', 'snippet': desc})
        return items[:8]
    except Exception:
        return []


def gather(entry, geo, max_sources=4):
    q = entry.get("search_query") or entry["title"]
    articles = list(entry.get("articles", []))
    articles += search_bing(q)
    articles += search_news(q, geo)

    seen_urls, sources = set(), []
    # First pass: collect high-quality full text sources (>= 400 chars)
    for a in articles:
        if len(sources) >= max_sources:
            break
        real_url = unwrap_url(a.get("url", ""))
        if not real_url or real_url in seen_urls:
            continue
        seen_urls.add(real_url)
        text = fetch_text(real_url)
        if len(text) >= 400:
            sources.append({
                "title": a.get("title", ""),
                "url": real_url,
                "source": a.get("source", ""),
                "text": text
            })

    # Second pass: if needed, supplement with snippets
    if sum(len(s["text"]) for s in sources) < MIN_TOTAL_CHARS:
        for a in articles:
            if len(sources) >= max_sources:
                break
            real_url = unwrap_url(a.get("url", ""))
            if real_url in [s["url"] for s in sources]:
                continue
            text = " ".join(x for x in (a.get("title", ""), a.get("snippet", "")) if x)
            if len(text) >= 60:
                sources.append({
                    "title": a.get("title", ""),
                    "url": real_url,
                    "source": a.get("source", ""),
                    "text": text
                })

    if sum(len(s["text"]) for s in sources) < MIN_TOTAL_CHARS or len(sources) < 2:
        raise InsufficientSources(f"not enough source text for '{entry['title']}'")
    return sources
