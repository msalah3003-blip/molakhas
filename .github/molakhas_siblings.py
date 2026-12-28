#!/usr/bin/env python3
"""Put three sibling lessons in the footer of every page, above the legal links.

main 17:42 (27 Dec): the section is connected through generated list pages and nothing else, so
the only inlinks a lesson gets are pagination. This adds real topical neighbours: for a lesson
page, the other lessons in its unit; for a unit page, the other units in its subject. The three
legal links (about, contact, privacy, terms) stay exactly where they are - AdSense review needs
privacy reachable from every page.

Usage:  python3 molakhas_siblings.py _site
"""
import html
import json
import os
import re
import sys

BASE = '/molakhas/'
MAX = 4
ANCHOR = '<div class="foot-grid">'
TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.S | re.I)
STYLE = ('<style>.sib{margin:0 0 14px}.sib h4{margin:0 0 6px;font-size:15px}'
         '.sib ul{margin:0;padding-inline-start:18px}.sib li{margin:0 0 4px}</style>')


def title_of(path):
    try:
        head = open(path, encoding='utf-8', errors='ignore').read(3000)
    except OSError:
        return None
    m = TITLE.search(head)
    if not m:
        return None
    t = html.unescape(re.sub(r'<[^>]+>', '', m.group(1))).strip()
    return t.split('—')[0].strip()[:80] or None


RELATED_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                              'content', 'islamiyyat', 'related.json')
_RELATED = None


def related_map():
    """slug -> [slug, ...] from content/islamiyyat/related.json, or {} when it is not there.

    main 23:30 (28 Dec): the footer list was the first four files in the folder, alphabetical, so
    every article pointed at ayman/buyu/dhikr/hajj-arafah and 17 of 22 articles had no inlink from
    any other article. The map is authored by topic and it is directed - A naming B does not mean B
    names A - so it is read as written and nothing is inferred. No file, no change: the alphabetical
    list stays the fallback rather than the section losing its links.
    """
    global _RELATED
    if _RELATED is None:
        try:
            with open(RELATED_PATH, encoding='utf-8') as f:
                data = json.load(f)
            _RELATED = {str(k): [str(x) for x in v] for k, v in data.items()
                        if isinstance(v, list)}
        except Exception:
            _RELATED = {}
    return _RELATED


def _related_siblings(base, rel):
    """Topic neighbours for a page under islamiyyat/, or [] when the map has nothing for it."""
    parts = rel.split('/')
    if len(parts) != 3 or parts[0] != 'islamiyyat' or parts[2] != 'index.html':
        return []
    m = related_map()
    out = []
    for slug in m.get(parts[1], []):
        cand = 'islamiyyat/%s/index.html' % slug
        if cand != rel and os.path.isfile(os.path.join(base, cand)) and cand not in out:
            out.append(cand)
    return out[:MAX]


def siblings(base, rel):
    """Pages a reader would call neighbours of this one.

    A unit page (index.html) is next to the other units of its subject, and to the other subjects
    of its track when the subject has only one unit. A lesson page is next to the other lessons in
    its unit. Listing a page's own children as its siblings is what made the first version put one
    link on a unit page.
    """
    d = os.path.dirname(os.path.join(base, rel))
    is_index = os.path.basename(rel) == 'index.html'
    topic = _related_siblings(base, rel)
    if topic:
        return topic
    out = []

    def add(path):
        r = os.path.relpath(path, base).replace(os.sep, '/')
        if r != rel and r not in out:
            out.append(r)

    if is_index:
        parent = os.path.dirname(d)
        if os.path.isdir(parent):
            for sub in sorted(os.listdir(parent)):
                idx = os.path.join(parent, sub, 'index.html')
                if sub != os.path.basename(d) and os.path.isfile(idx):
                    add(idx)
        if len(out) < 3:
            track = os.path.dirname(parent) if parent else ''
            if track and os.path.isdir(track):
                for sub in sorted(os.listdir(track)):
                    idx = os.path.join(track, sub, 'index.html')
                    if os.path.isfile(idx):
                        add(idx)
    else:
        if os.path.isdir(d):
            for f in sorted(os.listdir(d)):
                if f.endswith('.html') and f != os.path.basename(rel):
                    add(os.path.join(d, f))
        if len(out) < 3:
            # a lesson alone in its unit: take lessons from the other units of the same subject
            subject = os.path.dirname(d)
            if os.path.isdir(subject):
                for unit in sorted(os.listdir(subject)):
                    ud = os.path.join(subject, unit)
                    if not os.path.isdir(ud) or ud == d:
                        continue
                    for f in sorted(os.listdir(ud)):
                        if f.endswith('.html') and f != 'index.html':
                            add(os.path.join(ud, f))
                            if len(out) >= MAX:
                                return out
    return out


def main(base='_site'):
    if not os.path.isdir(base):
        print('no %s directory' % base)
        return 2
    done = skipped = 0
    for dirpath, dirnames, filenames in os.walk(base):
        dirnames[:] = [x for x in dirnames if not x.startswith(('.', '_'))]
        for fn in sorted(filenames):
            if not fn.endswith('.html'):
                continue
            path = os.path.join(dirpath, fn)
            rel = os.path.relpath(path, base).replace(os.sep, '/')
            if rel in ('404.html',) or rel.startswith(('_design/', 'print/')):
                continue
            try:
                s = open(path, encoding='utf-8', errors='surrogateescape').read()
            except OSError:
                continue
            if 'class="sib"' in s or ANCHOR not in s:
                skipped += 1
                continue
            picks = [x for x in siblings(base, rel) if x != rel][:MAX]
            if not picks:
                skipped += 1
                continue
            items = []
            for x in picks:
                label = title_of(os.path.join(base, x)) or os.path.basename(x)
                items.append('<li><a href="%s%s">%s</a></li>'
                             % (BASE, html.escape(x[:-len('index.html')] if x.endswith('index.html') else x),
                                html.escape(label)))
            block = ('<nav class="sib" aria-label="دروس قريبة"><h4>دروس قريبة</h4><ul>%s</ul></nav>'
                     % ''.join(items))
            s = s.replace(ANCHOR, block + ANCHOR, 1)
            if 'class="sib"' not in s.split('</head>')[0]:
                s = s.replace('</head>', STYLE + '</head>', 1)
            open(path, 'w', encoding='utf-8', errors='surrogateescape').write(s)
            done += 1
    print('sibling links: %d pages, %d skipped' % (done, skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '_site'))
