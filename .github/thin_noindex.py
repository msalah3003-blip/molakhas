#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Take thin pages out of the index until they are written.

main, 2026-12-28 14:52: every one of the 3471 sitemap URLs was fetched and its text counted: 36% are under
1500 characters and 500 are under 500. A page with 200 characters is not a page, and an indexed empty page
lowers the whole site's assessment, so it also hurts the 44 pages that do rank. This does not delete anything
and does not unlink anything: the page stays, it just leaves the index with noindex,follow, and comes back on
its own the day it grows past the limit.

Measured the same way as the audit: strip script/style/nav/footer/header, strip tags, collapse whitespace.

Usage: python3 .github/thin_noindex.py --site _site [--limit 500] [--dry-run]
"""
import argparse
import os
import posixpath
import re
import sys

CHROME = re.compile(r'<(script|style|nav|footer|header)[^>]*>.*?</\1>', re.S | re.I)
TAGS = re.compile(r'<[^>]+>')
ROBOTS = re.compile(r'<meta[^>]+name=["\']robots["\'][^>]*>', re.I)
ENT = re.compile(r'&[a-zA-Z#0-9]+;')


TITLE = re.compile(r'<(title|h1)[^>]*>(.*?)</\1>', re.S | re.I)
TAGS2 = re.compile(r'<[^>]+>')
DASH = re.compile(r'\s[\u2014\u2013-]\s')
DIGIT = re.compile(r'\d')


# 2026-12-29 (main 16:32, A-03 applied): navigation pages a reader lands on and needs are never
# thin, whatever their length. A noindex on a contact page costs more than it buys. Paths are
# relative to the site root, the same form os.path.relpath gives in main().
NEVER_THIN = {
    'contact.html',
    'g1-sec/index.html',
    'g3-prim/general/index.html',
    # 2026-12-29 (main): a grade hub is where a reader picks a subject. Hiding it cuts the crawl
    # path into every subject under that grade, and its job is navigation, not prose.
    'g1-prep/index.html',
    'g1-prim/index.html',
    'g2-prep/index.html',
    'g2-prim/index.html',
    'g3-prep/index.html',
    'g3-prim/index.html',
    'g4-prim/index.html',
    'g5-prim/index.html',
    'g6-prim/index.html',
    # 2026-12-29 (main): same test, by function not length. A language section page lists its
    # units and exists to be walked through, so it is navigation too.
    'g1-sec/lang-de/index.html',
    'g1-sec/lang-fr/index.html',
    'g2-sec/lang-de/index.html',
    'g2-sec/lang-fr/index.html',
    'g3-sec/lang-de/index.html',
    'g3-sec/lang-fr/index.html',
}


def is_sentence_title(html):
    """A short page whose title is a full sentence is a real article, not an empty stub.

    main, 2026-12-28 15:25: sixty khatawat-alsafha lesson pages were blocked as pagination and turned out to be
    4700-6800 character worksheets titled like "حل صفحة ٤ — الكسور العشرية". A page like that must never be
    filtered however short it is: the title carries a dash and a number, or it is a question.
    """
    for m in TITLE.finditer(html):
        t = re.sub(r'\s+', ' ', TAGS2.sub(' ', m.group(2))).strip()
        if not t:
            continue
        if '\u061f' in t:                      # ؟ a question title is an article
            return True
        if DASH.search(t) and DIGIT.search(t):  # "حل صفحة ٤ — الكسور العشرية"
            return True
    return False



HREF = re.compile(r'href=["\']([^"\'#?]+)', re.I)


def _norm_rel(url_dir, h):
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
    return posixpath.normpath(posixpath.join(url_dir, h)).lstrip('./')


def lists_children(html, rel, own_text_len=None, limit=None):
    """A unit page that links to its own lessons, or to its sibling units, is the curriculum map
    for that unit - never thin, however short its text. Same rule as gen_sitemap.py, so the map and
    the robots tag can never disagree (main, 2026-12-28 15:48)."""
    # 2026-12-29 (main 16:23, A-03 applied): the 28 Dec exemption swallowed the whole site -
    # all 456 unit pages under 100 words are index.html pages that link to their lessons, so
    # nothing was ever marked. The page keeps its links (noindex,follow), so the crawl path to
    # the lessons is unchanged; it just leaves the index until its own text passes the limit.
    if own_text_len is not None and limit is not None and own_text_len < limit:
        return False
    rel = rel.replace(os.sep, '/')
    url_dir = posixpath.dirname(rel)
    key = url_dir if rel.endswith('index.html') else rel
    kids, sibs = set(), set()
    for h in HREF.findall(html):
        if h.endswith(('.css', '.js', '.svg', '.png', '.jpg', '.webp', '.xml', '.ico')):
            continue
        q = _norm_rel(url_dir, h)
        if not q or q == key or not url_dir:
            continue
        if q.startswith(url_dir + '/'):
            kids.add(q)
        elif posixpath.dirname(q) == url_dir:
            sibs.add(q)
    deep = len([x for x in url_dir.split('/') if x]) >= 1
    return len(kids) >= 1 or (deep and len(sibs) >= 2)

def text_len(html):
    s = CHROME.sub(' ', html)
    s = TAGS.sub(' ', s)
    s = ENT.sub(' ', s)
    return len(re.sub(r'\s+', ' ', s).strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--site', default='_site')
    ap.add_argument('--limit', type=int, default=500)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    scanned = thin = marked = already = nohead = sent = listing = exempt = 0
    hidden = []
    for root, _d, files in os.walk(a.site):
        for name in files:
            if not name.endswith(('.html', '.htm')):
                continue
            p = os.path.join(root, name)
            try:
                s = open(p, encoding='utf-8', errors='surrogateescape').read()
            except OSError:
                continue
            scanned += 1
            rel_p = os.path.relpath(p, a.site).replace(os.sep, '/')
            for _pre in ('x2/', 'x/'):
                if rel_p.startswith(_pre):
                    rel_p = rel_p[len(_pre):]
                    break
            if rel_p in NEVER_THIN or rel_p.replace('index.html', '') in NEVER_THIN:
                exempt += 1
                continue
            n = text_len(s)
            if n >= a.limit:
                continue
            if is_sentence_title(s):
                sent += 1
                continue
            if lists_children(s, os.path.relpath(p, a.site), n, a.limit):
                listing += 1
                continue
            thin += 1
            if 'noindex' in s:
                already += 1
                continue
            if '</head>' not in s:
                nohead += 1
                continue
            tag = '<meta name="robots" content="noindex,follow">'
            new = ROBOTS.sub(tag, s, count=1) if ROBOTS.search(s) else s.replace('</head>', tag + '</head>', 1)
            if not a.dry_run:
                open(p, 'w', encoding='utf-8', errors='surrogateescape').write(new)
            marked += 1
            hidden.append(os.path.relpath(p, a.site))
    # 2026-12-28 (main 15:47): log every url, not just the count. The list is the only way back:
    # it doubles as a content plan for the pages that get hidden, so it must be recoverable from the
    # run log alone.
    for rel in sorted(hidden):
        print('NOINDEX %s' % rel)
    print('pages scanned   : %d' % scanned)
    print('thin (<%d chars): %d' % (a.limit, thin))
    print('noindex added   : %d' % marked)
    print('already noindex : %d' % already)
    print('no </head>      : %d' % nohead)
    print('sentence titles kept: %d' % sent)
    print('listing pages kept (unit pages that list their lessons): %d' % listing)
    print('navigation pages kept (never thin): %d' % exempt)


if __name__ == '__main__':
    main()
