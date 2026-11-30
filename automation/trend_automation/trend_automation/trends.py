"""Collect trending topics. Google has no official Trends API, so several sources are tried."""
import html
import re
import time
import xml.etree.ElementTree as ET

import requests

UA = {"User-Agent": "Mozilla/5.0 (compatible; TrendAutomation/1.0)"}
TECH_SCIENCE = re.compile(
    r"\b(ai|a\.i\.|artificial intelligence|chip|chips|semiconductor|quantum|robot|robotics|space|nasa|isro|"
    r"satellite|rocket|moon|mars|launch|software|app|apps|cyber|hack|breach|security|data|cloud|5g|6g|"
    r"battery|ev|electric|solar|energy|physics|chemistry|biology|genome|vaccine|medicine|research|study|"
    r"scientists|science|technology|tech|processor|gpu|openai|google|microsoft|apple|nvidia|telescope|climate|"
    r"asteroid|comet|eclipse|discovery|laboratory|engineer)\b",
    re.I,
)


def get_with_retry(url, headers=None, timeout=20, tries=3, backoff=1.5, allow_redirects=True):
    """HTTP GET with exponential backoff on network errors, 429, and 5xx responses."""
    last_err = None
    for attempt in range(tries):
        try:
            r = requests.get(
                url,
                headers=headers or UA,
                timeout=timeout,
                allow_redirects=allow_redirects,
            )
            if r.status_code in (429, 500, 502, 503, 504):
                last_err = requests.HTTPError(f"HTTP {r.status_code} for {url}", response=r)
            else:
                return r
        except requests.RequestException as e:
            last_err = e
        if attempt < tries - 1:
            time.sleep(backoff * (2 ** attempt))
    if last_err is not None:
        raise last_err
    raise RuntimeError(f"Request failed for {url}")


def _local(tag):
    return tag.rsplit("}", 1)[-1]


def _clean(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def trends_rss(geo):
    r = get_with_retry(f"https://trends.google.com/trending/rss?geo={geo}", headers=UA, timeout=20)
    r.raise_for_status()
    root = ET.fromstring(r.content)
    out = []
    for item in root.iter("item"):
        title = _clean(item.findtext("title"))
        traffic, articles = "", []
        for c in item:
            name = _local(c.tag)
            if name == "approx_traffic":
                traffic = (c.text or "").strip()
            elif name == "news_item":
                d = {_local(x.tag): (x.text or "").strip() for x in c}
                if d.get("news_item_url"):
                    articles.append({
                        "title": _clean(d.get("news_item_title")),
                        "url": d["news_item_url"],
                        "source": d.get("news_item_source", ""),
                        "snippet": "",
                    })
        if title:
            out.append({"title": title, "origin": "google_trends", "traffic": traffic, "articles": articles})
    return out


def trends_pytrends(geo):
    try:
        from pytrends.request import TrendReq
    except ImportError:
        return []
    pn = {"IN": "india", "US": "united_states", "GB": "united_kingdom"}.get(geo, "india")
    last_err = None
    for attempt in range(2):
        try:
            df = TrendReq(hl="en-US", tz=330).trending_searches(pn=pn)
            return [{"title": str(t), "origin": "pytrends", "traffic": "", "articles": []} for t in df[0].tolist()[:25]]
        except Exception as e:
            last_err = e
            if "404" in str(e):
                break
            if attempt == 0:
                time.sleep(1.5)
    raise last_err


def parse_news_rss(content):
    root = ET.fromstring(content)
    items = []
    for item in root.iter("item"):
        title = _clean(item.findtext("title"))
        source = _clean(item.findtext("source"))
        if source and title.endswith(" - " + source):
            title = title[: -len(source) - 3]
        items.append({
            "title": title,
            "url": (item.findtext("link") or "").strip(),
            "source": source,
            "snippet": _clean(item.findtext("description")),
        })
    return items


def news_url_topic(topic, geo):
    return f"https://news.google.com/rss/headlines/section/topic/{topic}?hl=en-{geo}&gl={geo}&ceid={geo}:en"


def news_url_search(query, geo):
    return f"https://news.google.com/rss/search?q={requests.utils.quote(query)}&hl=en-{geo}&gl={geo}&ceid={geo}:en"


def news_topic(topic, geo):
    r = get_with_retry(news_url_topic(topic, geo), headers=UA, timeout=20)
    r.raise_for_status()
    return [{"title": a["title"], "origin": f"news_{topic.lower()}", "traffic": "", "articles": [a]}
            for a in parse_news_rss(r.content)[:20]]


def collect(geo):
    """Return a list of candidate topics from every source that works."""
    cands = []
    for name, fn in (("google trends rss", lambda: trends_rss(geo)),
                     ("pytrends", lambda: trends_pytrends(geo)),
                     ("google news technology", lambda: news_topic("TECHNOLOGY", geo)),
                     ("google news science", lambda: news_topic("SCIENCE", geo))):
        try:
            got = fn()
            print(f"  {name}: {len(got)} items")
            cands += got
        except Exception as e:
            print(f"  {name} failed: {e}")
    return cands


def is_tech_science(title):
    return bool(TECH_SCIENCE.search(title))
