#!/usr/bin/env python3
"""Build the static blog from src/*.md into the site root. Usage: python3 build.py"""
import html, re, datetime
from pathlib import Path
import markdown

ROOT = Path(__file__).resolve().parent
SITE = "https://outfmur.github.io"
TITLE = "Jeffrey Yang (outfmur)"
DESC = "Notes on practical AI agent workflows and engineering discipline."

def parse(path):
    text = path.read_text(encoding="utf-8")
    meta = {}
    if text.startswith("---\n"):
        end = text.index("\n---", 4)
        for line in text[4:end].splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip().strip('"')
        text = text[end + 4:].lstrip("\n")
    m = re.search(r"^# (.+)$", text, re.M)
    meta.setdefault("title", m.group(1).strip() if m else path.stem)
    text = re.sub(r"^# .+\n", "", text, count=1, flags=re.M)
    return meta, text

def image_size(path):
    """Return (width, height) for PNG or JPEG files, or None if unknown."""
    try:
        data = Path(path).read_bytes()
    except OSError:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = int.from_bytes(data[i + 2:i + 4], "big")
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                return int.from_bytes(data[i + 7:i + 9], "big"), int.from_bytes(data[i + 5:i + 7], "big")
            i += 2 + seg
    return None

def page(title, body, canonical, description, prefix, image=None, image_alt="", image_size=None):
    home = prefix if prefix else "./"
    image_meta = ""
    twitter_image = ""
    if image:
        iu = html.escape(f"{SITE}/{image}")
        dims = f'<meta property="og:image:width" content="{image_size[0]}">\n<meta property="og:image:height" content="{image_size[1]}">\n' if image_size else ""
        image_meta = f'<meta property="og:image" content="{iu}">\n{dims}<meta property="og:image:alt" content="{html.escape(image_alt)}">\n'
        twitter_image = f'<meta name="twitter:image" content="{iu}">\n'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="article">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:site_name" content="{html.escape(TITLE)}">
{image_meta}<meta name="twitter:card" content="{'summary_large_image' if image else 'summary'}">
<meta name="twitter:title" content="{html.escape(title)}">
<meta name="twitter:description" content="{html.escape(description)}">
{twitter_image}<link rel="alternate" type="application/rss+xml" title="{html.escape(TITLE)}" href="{SITE}/feed.xml">
<link rel="stylesheet" href="{prefix}style.css">
</head>
<body>
<header class="site"><a href="{home}">{html.escape(TITLE)}</a> <span class="desc">{html.escape(DESC)}</span></header>
<main>
{body}
</main>
<footer><a href="{home}">Home</a> | <a href="{prefix}feed.xml">RSS</a> | <a href="https://github.com/outfmur">GitHub</a></footer>
</body>
</html>
"""

def summary(md_text, n=200):
    for para in md_text.split("\n\n"):
        p = para.strip()
        if p and not p.startswith("#") and not p.startswith("|"):
            p = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", p)
            p = re.sub(r"[*_]", "", p).replace(chr(96), "").replace("\n", " ")
            return p if len(p) <= n else p[:n].rsplit(" ", 1)[0] + "..."
    return DESC

posts = []
for src in sorted((ROOT / "src").glob("*.md")):
    meta, md_text = parse(src)
    slug = meta.get("slug", src.stem)
    body = markdown.markdown(md_text, extensions=["tables", "fenced_code", "sane_lists"])
    url = f"{SITE}/posts/{slug}/"
    date = meta.get("date", "")
    cover = meta.get("cover", "")
    cover_html = ""
    if cover:
        alt = html.escape(meta.get("cover_alt", meta["title"]))
        size = image_size(ROOT / cover)
        dims = f' width="{size[0]}" height="{size[1]}"' if size else ""
        cover_html = f'<figure class="cover"><img src="../../{html.escape(cover)}" alt="{alt}"{dims}></figure>\n'
    head = f'<article>\n<h1>{html.escape(meta["title"])}</h1>\n<p class="meta">{html.escape(date)} | {html.escape(meta.get("author", "Jeffrey Yang"))}</p>\n{cover_html}{body}\n</article>'
    out = ROOT / "posts" / slug
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page(meta["title"], head, url, summary(md_text), "../../", cover or None, meta.get("cover_alt", meta["title"]), image_size(ROOT / cover) if cover else None), encoding="utf-8")
    posts.append((date, meta["title"], slug, url, summary(md_text)))

posts.sort(reverse=True)
items = "\n".join(f'<li><a href="posts/{s}/">{html.escape(t)}</a> <span class="meta">{d}</span><p>{html.escape(sm)}</p></li>' for d, t, s, u, sm in posts)
index_body = f'<h1>{html.escape(TITLE)}</h1>\n<p>{html.escape(DESC)}</p>\n<h2>Posts</h2>\n<ul class="posts">\n{items}\n</ul>'
(ROOT / "index.html").write_text(page(TITLE, index_body, SITE + "/", DESC, ""), encoding="utf-8")

rss_items = "\n".join(
    f"<item><title>{html.escape(t)}</title><link>{u}</link><guid>{u}</guid><description>{html.escape(sm)}</description>"
    f"<pubDate>{datetime.datetime.strptime(d, '%Y-%m-%d').strftime('%a, %d %b %Y')} 00:00:00 +0800</pubDate></item>"
    for d, t, s, u, sm in posts)
feed = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel><title>{html.escape(TITLE)}</title><link>{SITE}/</link><description>{html.escape(DESC)}</description>
{rss_items}
</channel></rss>
"""
(ROOT / "feed.xml").write_text(feed, encoding="utf-8")
(ROOT / ".nojekyll").write_text("", encoding="utf-8")
print(f"built {len(posts)} post(s)")
