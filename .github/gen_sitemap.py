#!/usr/bin/env python3
"""Write sitemap.xml for this site from the pages that actually exist in _site.

Order: main, 2026-12-26 11:00 — the site's own sitemap listed 3 URLs while the site serves
over two thousand pages, and /all-pages.html is built from the sitemap, so the index listed
three pages too. This writes one flat urlset with every page on disk.

Run from the repo root after the site is unzipped:  python3 .github/gen_sitemap.py _site
"""
import os
import sys
import xml.etree.ElementTree as ET

BASE = "https://msalah3003-blip.github.io/molakhas"
SKIP_NAMES = {"404.html"}
SKIP_PREFIX = ("_design/",)
GEN = ("all-pages", "index-all", "page-")


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "_site"
    if not os.path.isdir(base):
        print("no %s directory" % base)
        return 2
    urls = []
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(('.', '_')))
        for f in sorted(filenames):
            if not f.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(dirpath, f), base).replace(os.sep, "/")
            if rel in SKIP_NAMES or rel.startswith(SKIP_PREFIX):
                continue
            if f.startswith(GEN):
                continue
            if rel == "index.html":
                loc = BASE + "/"
            elif rel.endswith("/index.html"):
                loc = BASE + "/" + rel[: -len("index.html")]
            else:
                loc = BASE + "/" + rel
            urls.append(loc)
    urls = sorted(set(urls))
    root = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for u in urls:
        el = ET.SubElement(root, "url")
        ET.SubElement(el, "loc").text = u
    out = os.path.join(base, "sitemap.xml")
    ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=True)
    print("sitemap.xml: %d URLs" % len(urls))
    return 0


if __name__ == "__main__":
    sys.exit(main())
