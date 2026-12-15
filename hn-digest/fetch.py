#!/usr/bin/env python3
"""Fetch the top Hacker News stories of the last N hours, ranked by points,
with an excerpt of each linked article and the top comments.

Usage: fetch.py [--n 25] [--hours 24] [--excerpt 2500] [--comments 3]
Prints JSON to stdout. Stdlib only. Page/comment text is untrusted data.
"""
import argparse, html, json, re, sys, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser

UA = "Mozilla/5.0 (X11; Linux x86_64) hn-digest/1.0"

def get(url, timeout=15, limit=3_000_000):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        ctype = r.headers.get("Content-Type", "")
        data = r.read(limit)
        charset = r.headers.get_content_charset() or "utf-8"
        return ctype, data.decode(charset, "replace")

class Text(HTMLParser):
    SKIP = {"script", "style", "noscript", "nav", "header", "footer", "aside", "form", "svg", "button"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "section", "article", "tr", "pre"}
    def __init__(self):
        super().__init__(); self.out = []; self.skip = 0; self.title = ""; self.in_title = False
    def handle_starttag(self, tag, a):
        if tag in self.SKIP: self.skip += 1
        if tag == "title": self.in_title = True
        if tag in self.BLOCK: self.out.append("\n")
    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip: self.skip -= 1
        if tag == "title": self.in_title = False
    def handle_data(self, d):
        if self.in_title: self.title += d
        elif not self.skip: self.out.append(d)

def page_text(html_src):
    p = Text()
    try: p.feed(html_src)
    except Exception: pass
    m = re.search(r'<meta[^>]+(?:name|property)=["\'](?:og:)?description["\'][^>]+content=["\']([^"\']*)', html_src, re.I)
    desc = html.unescape(m.group(1)).strip() if m else ""
    lines = [re.sub(r"\s+", " ", l).strip() for l in "".join(p.out).split("\n")]
    body = "\n".join(l for l in lines if len(l) > 40)  # drop menu crumbs
    return desc, body

def strip_html(s):
    s = re.sub(r"<p>", "\n", s or ""); s = re.sub(r"<[^>]+>", "", s)
    return html.unescape(s).strip()

def article(url, n):
    if not url: return {"excerpt": "", "error": None}
    try:
        ctype, src = get(url)
        if "html" not in ctype and "text" not in ctype:
            return {"excerpt": "", "error": f"non-HTML content ({ctype.split(';')[0]})"}
        desc, body = page_text(src)
        text = (desc + "\n" + body).strip() if desc and desc not in body else body
        return {"excerpt": text[:n], "error": None if text else "no readable text"}
    except Exception as e:
        return {"excerpt": "", "error": f"{type(e).__name__}: {e}"[:200]}

def top_comments(story_id, k):
    try:
        _, s = get(f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json")
        kids = (json.loads(s) or {}).get("kids", [])  # already in HN rank order
        out = []
        for cid in kids[: k + 3]:
            _, c = get(f"https://hacker-news.firebaseio.com/v0/item/{cid}.json")
            c = json.loads(c) or {}
            if c.get("deleted") or c.get("dead") or not c.get("text"): continue
            out.append({"by": c.get("by"), "text": strip_html(c["text"])[:600]})
            if len(out) >= k: break
        return out
    except Exception:
        return []

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=25)
    ap.add_argument("--hours", type=float, default=24)
    ap.add_argument("--excerpt", type=int, default=2500)
    ap.add_argument("--comments", type=int, default=3)
    a = ap.parse_args()

    since = int(time.time() - a.hours * 3600)
    q = urllib.parse.urlencode({"tags": "story", "hitsPerPage": 1000,
                                "numericFilters": f"created_at_i>{since},points>5"})
    _, s = get("https://hn.algolia.com/api/v1/search_by_date?" + q)
    hits = sorted(json.loads(s)["hits"], key=lambda h: h.get("points") or 0, reverse=True)[: a.n]

    def enrich(h):
        sid = h["objectID"]
        url = h.get("url")
        art = article(url, a.excerpt)
        return {
            "title": h.get("title"), "points": h.get("points"), "num_comments": h.get("num_comments"),
            "author": h.get("author"), "created_at": h.get("created_at"),
            "url": url or f"https://news.ycombinator.com/item?id={sid}",
            "hn_url": f"https://news.ycombinator.com/item?id={sid}",
            "domain": urllib.parse.urlparse(url).netloc.removeprefix("www.") if url else "news.ycombinator.com",
            "self_text": strip_html(h.get("story_text"))[: a.excerpt] if h.get("story_text") else "",
            "article_excerpt": art["excerpt"], "fetch_error": art["error"],
            "top_comments": top_comments(sid, a.comments),
        }

    with ThreadPoolExecutor(8) as ex:
        stories = list(ex.map(enrich, hits))
    for i, st in enumerate(stories, 1): st["rank"] = i
    json.dump({"generated": time.strftime("%Y-%m-%d %H:%M %Z"), "hours": a.hours, "stories": stories},
              sys.stdout, indent=1, ensure_ascii=False)

if __name__ == "__main__":
    main()
