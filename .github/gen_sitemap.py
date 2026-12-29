#!/usr/bin/env python3
"""Write sitemap.xml for this site from the pages that actually exist in _site.

Order: main, 2026-12-26 11:00 — the site's own sitemap listed 3 URLs while the site serves
over two thousand pages, and /all-pages.html is built from the sitemap, so the index listed
three pages too. This writes one flat urlset with every page on disk.

Run from the repo root after the site is unzipped:  python3 .github/gen_sitemap.py _site
"""
import os
import posixpath
import re
import sys
import xml.etree.ElementTree as ET

BASE = "https://msalah3003-blip.github.io/molakhas"
SKIP_NAMES = {"404.html"}
SKIP_PREFIX = ("_design/",)
# 2026-12-27 20:36 (agent-01MAVAQEGFY027E91946DHW2GY, main's call): index-all pages are the
# section listings - real pages a reader lands on, index,follow - so they belong in the map.
# The print index stays out through its own noindex, not through this list.
GEN = ("all-pages", "page-")


NOINDEX = re.compile(r'<meta\s+name=["\']robots["\'][^>]*noindex', re.I)

# main, 2026-12-28 15:17: the noindex tag is written by thin_noindex.py on the built tree, and the
# map is written earlier in the same run, so a page that leaves the index stayed announced in the
# map - the exact contradiction the tag exists to remove. The length test is the same one, with the
# same stripping, applied here so the map is right whatever order the steps run in.
CHROME = re.compile(r'<(script|style|nav|footer|header)[^>]*>.*?</\1>', re.S | re.I)
TAGS = re.compile(r'<[^>]+>')
ENT = re.compile(r'&[a-zA-Z#0-9]+;')
THIN = 500
SITE_ROOT = [None]

HREF = re.compile(r'href=["\']([^"\'#?]+)', re.I)


def _norm_rel(page_dir, h):
    h = h.split('?')[0].split('#')[0]
    if h.startswith(('mailto:', 'javascript:', 'tel:')):
        return None
    if h.startswith('//') or h.startswith('http://') or h.startswith('https://'):
        i = h.find('/molakhas/')
        if i < 0:
            return None
        h = h[i + len('/molakhas/'):]
    elif h.startswith('/molakhas/'):
        h = h[len('/molakhas/'):]
    elif h.startswith('/'):
        return None
    return posixpath.normpath(posixpath.join(page_dir, h)).lstrip('./')


# 2026-12-29 (A-03): same list as thin_noindex.py - a navigation page stays in the map.
NEVER_THIN = {'contact.html', 'g1-sec/index.html', 'g3-prim/general/index.html'}


def _lists_children(html, rel, own_text_len=None, limit=None):
    """2026-12-28 (main 15:48): a unit page that links to its own lessons, or to its sibling units,
    is the curriculum map for that unit. It is not an empty stub however short its own text is, and
    the 500-character rule must not take it out of the map. 435 pages were excluded this way."""
    # 2026-12-29 (A-03): same rule as thin_noindex.py - a listing page with no text of its
    # own is thin; its links stay, it just leaves the index and this map.
    if own_text_len is not None and limit is not None and own_text_len < limit:
        return False

    rel = rel.replace(os.sep, '/')
    url_dir = posixpath.dirname(rel)
    key = url_dir if rel.endswith('index.html') else rel
    kids, sibs = set(), set()
    for h in HREF.findall(html):
        if h.endswith(('.css', '.js', '.svg', '.png', '.jpg', '.webp', '.xml', '.ico')):
            continue
        p = _norm_rel(url_dir, h)
        if not p or p == key or not url_dir:
            continue
        if p.startswith(url_dir + '/'):
            kids.add(p)
        elif posixpath.dirname(p) == url_dir:
            sibs.add(p)
    deep = len([x for x in url_dir.split('/') if x]) >= 1
    return len(kids) >= 1 or (deep and len(sibs) >= 2)


def _text_len(path):
    try:
        s = open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return None
    s = CHROME.sub(' ', s)
    s = TAGS.sub(' ', s)
    s = ENT.sub(' ', s)
    return len(re.sub(r'\s+', ' ', s).strip())


def _thin(path):
    """True when the page's own text is under THIN characters: it is not a page yet.

    A page that lists its sub-lessons or its sibling units is a listing page, never thin.
    """
    n = _text_len(path)
    if n is None or n >= THIN:
        return False
    _rel = os.path.relpath(path, SITE_ROOT[0]).replace(os.sep, '/')
    for _pre in ('x2/', 'x/'):
        if _rel.startswith(_pre):
            _rel = _rel[len(_pre):]
            break
    if _rel in NEVER_THIN or _rel.replace('index.html', '') in NEVER_THIN:
        return False
    try:
        html = open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return True
    rel = os.path.relpath(path, SITE_ROOT[0]).replace(os.sep, '/')
    return not _lists_children(html, rel, n, THIN)


def _noindex(path):
    """True when the page tells crawlers to keep it out of the index."""
    try:
        head = open(path, encoding='utf-8', errors='ignore').read(3000)
    except OSError:
        return False
    return bool(NOINDEX.search(head))


def main():
    base = sys.argv[1] if len(sys.argv) > 1 else "_site"
    SITE_ROOT[0] = base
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
            # main 17:00 (27 Dec): a page that carries noindex,follow must not be announced in the
            # map. The rule lives on the page, so a page that becomes indexable later enters the
            # map on the next build with no list to edit. Placeholder and print pages both work
            # this way.
            if _noindex(os.path.join(dirpath, f)):
                continue
            if _thin(os.path.join(dirpath, f)):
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
    print("sitemap.xml: %d URLs (thin pages under %d chars excluded)" % (len(urls), THIN))
    return 0



def _siblings():
    """main 17:42 (27 Dec): three or four sibling lessons in the footer of every page."""
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "molakhas_siblings.py")
    if not os.path.isfile(path):
        print("sibling links: script missing, skipped")
        return
    spec = importlib.util.spec_from_file_location("molakhas_siblings", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main(sys.argv[1] if len(sys.argv) > 1 else "_site")


def _print_breadcrumbs():
    """main 17:00 (27 Dec): the 417 print pages get their way up.

    Runs here, at the end of the sitemap step, so the published tree already has
    every link when the pagination step measures what is reachable. A failure
    prints and does not stop the deploy: a missing breadcrumb is a defect, a
    failed build is an outage.
    """
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(here, "molakhas_print_breadcrumbs.py")
    if not os.path.isfile(path):
        print("print breadcrumbs: script missing, skipped")
        return
    spec = importlib.util.spec_from_file_location("molakhas_print_breadcrumbs", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.main(sys.argv[1] if len(sys.argv) > 1 else "_site")


if __name__ == "__main__":
    # Breadcrumbs and their noindex tags run first: the map is written after them, and a page
    # that says noindex must not be in it.
    try:
        _print_breadcrumbs()
    except Exception as _e:
        print("print breadcrumbs skipped: %s" % _e)
    try:
        _siblings()
    except Exception as _e:
        print("sibling links skipped: %s" % _e)
    sys.exit(main())
