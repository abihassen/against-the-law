"""Write _episodes/*.md from a Podbean RSS feed.

Usage: python3 -I tools/import_episodes.py <podbean-feed.xml> <repo-dir>

Every value is copied from the feed item as is. Front matter strings are
written as JSON strings, which are valid YAML double-quoted scalars, so
quotes, colons and newlines in titles and show notes survive unchanged.
"""
import json, os, sys, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse

I = "{http://www.itunes.com/dtds/podcast-1.0.dtd}"
C = "{http://purl.org/rss/1.0/modules/content/}"


def q(s):
    return json.dumps(s, ensure_ascii=False)


def filename(url):
    n = os.path.basename(urlparse(url).path)
    if not n or n in (".", ".."):
        raise ValueError("no file name in " + url)
    return n


def main(feed, repo):
    out = os.path.join(repo, "_episodes")
    os.makedirs(out, exist_ok=True)
    items = ET.parse(feed).getroot().find("channel").findall("item")
    slugs = set()
    for it in items:
        link = it.findtext("link")
        slug = urlparse(link).path.rstrip("/").split("/")[-1]
        if not slug or slug in slugs:
            raise ValueError("bad or duplicate slug from " + link)
        slugs.add(slug)
        pub = it.findtext("pubDate").strip()
        enc = it.find("enclosure")
        notes = it.findtext(C + "encoded") or it.findtext("description") or ""
        fm = [
            ("title", q(it.findtext("title"))),
            ("date", q(parsedate_to_datetime(pub).strftime("%Y-%m-%d %H:%M:%S %z"))),
            ("pub_date", q(pub)),
            ("guid", q(it.findtext("guid"))),
            ("slug", q(slug)),
            ("podbean_link", q(link)),
            ("audio", q(filename(enc.get("url")))),
            ("length", enc.get("length")),
            ("type", q(enc.get("type"))),
            ("duration", q(it.findtext(I + "duration") or "")),
        ]
        for tag in ("episode", "season", "episodeType"):
            v = it.findtext(I + tag)
            if v:
                fm.append((tag.replace("episodeType", "episode_type"), q(v)))
        img = it.find(I + "image")
        if img is not None:
            fm.append(("image", q(filename(img.get("href")))))
        fm.append(("notes_html", "true" if "<p" in notes or "<br" in notes else "false"))
        fm.append(("notes", q(notes)))
        body = "---\n" + "".join(f"{k}: {v}\n" for k, v in fm) + "---\n"
        with open(os.path.join(out, slug + ".md"), "w", encoding="utf-8") as f:
            f.write(body)
    print(f"wrote {len(items)} episodes to {out}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
