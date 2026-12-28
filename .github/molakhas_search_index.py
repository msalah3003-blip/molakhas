#!/usr/bin/env python3
"""Load the search index on the search page, and put the section's pages in it.

main 2026-12-29 00:30: assets/search-index.js ships 542 entries and no page loads it:
search.html had one script, assets/app.js, and app.js reads window.SEARCH_INDEX||[] without
fetching anything. So every search on /molakhas/ answered "no results" - a site-wide dead
feature on 542 lessons. Two things happen here, in the built tree, after the unzip:

1. search.html gets <script src="assets/search-index.js" defer></script> before app.js. The
   order matters: app.js reads the array at parse time, so the index has to be there first.
2. every page in the built tree that the index does not already carry gets an entry, built from
   the page itself - its <title>, its meta description and its own path. That is what makes a
   new section indexed on the run that publishes it, instead of on the run after someone
   remembers. Existing entries are never rewritten: this adds, it does not reorder or replace.

Usage:  python3 molakhas_search_index.py _site
"""
import html
import json
import os
import re
import sys

TAG = '<script src="assets/search-index.js" defer></script>'
APP = '<script src="assets/app.js" defer></script>'
TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.S | re.I)
DESC = re.compile(r'<meta\s+name=["\']description["\']\s+content=["\']([^"\']*)', re.I)
SKIP_DIRS = {'.git', 'assets', 'print', '_design', 'img'}


def page_facts(path):
    try:
        head = open(path, encoding='utf-8', errors='ignore').read(4000)
    except OSError:
        return None, None
    t = TITLE.search(head)
    d = DESC.search(head)
    title = html.unescape(re.sub(r'<[^>]+>', '', t.group(1))).strip() if t else ''
    desc = html.unescape(d.group(1)).strip() if d else ''
    return title or None, desc or None


def section_of(rel):
    parts = rel.split('/')
    return parts[0] if len(parts) > 1 else ''


def load_index(path):
    raw = open(path, encoding='utf-8').read()
    m = re.search(r'window\.SEARCH_INDEX\s*=\s*(\[.*\])\s*;?\s*$', raw, re.S)
    if not m:
        raise SystemExit('search-index.js does not match window.SEARCH_INDEX=[...]')
    return json.loads(m.group(1)), raw[:m.start(1)], raw[m.end(1):]


def main(base='_site', extra_path=''):
    if not os.path.isdir(base):
        print('no %s directory' % base)
        return 2
    sp = os.path.join(base, 'search.html')
    if os.path.isfile(sp):
        s = open(sp, encoding='utf-8').read()
        if 'assets/search-index.js' not in s and APP in s:
            s = s.replace(APP, TAG + '\n' + APP, 1)
            open(sp, 'w', encoding='utf-8').write(s)
            print('search.html: index script added before app.js')
        elif 'assets/search-index.js' in s:
            print('search.html: index script already there')
        else:
            print('search.html: app.js tag not found - nothing added')
    else:
        print('no search.html in the built tree')

    ip = os.path.join(base, 'assets', 'search-index.js')
    if not os.path.isfile(ip):
        print('no assets/search-index.js - index untouched')
        return 0
    entries, head, tail = load_index(ip)

    def norm_u(u):
        u = str(u or '')
        if u.endswith('/index.html'):
            u = u[:-len('index.html')]
        return u.rstrip('/')

    have = {norm_u(e.get('u')) for e in entries}
    added = 0
    if extra_path and os.path.isfile(extra_path):
        extra = json.load(open(extra_path, encoding='utf-8'))
        for e in extra:
            u = str(e.get('u') or '')
            if not u or norm_u(u) in have:
                continue
            entries.append({'t': e.get('t', ''), 's': e.get('s', ''), 'u': u,
                            'c': e.get('c', ''), 'k': e.get('k', '')})
            have.add(norm_u(u))
            added += 1
        print('injected %d of %d supplied entries' % (added, len(extra)))
        # a new article in a section the file covers is indexed on the build that publishes it:
        # the section names come from the file, so no second list has to be maintained.
        sections = {str(e.get('u') or '').split('/')[0] for e in extra} - {''}
        auto = 0
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith('.')]
            for fn in filenames:
                if fn != 'index.html':
                    continue
                path = os.path.join(dirpath, fn)
                rel = os.path.relpath(path, base).replace(os.sep, '/')
                if norm_u(rel) in have or section_of(rel) not in sections:
                    continue
                title, desc = page_facts(path)
                if not title:
                    continue
                entries.append({'t': title.split('\u2014')[0].strip()[:90],
                                's': (title.split('\u2014')[-1].strip() if '\u2014' in title else title)[:120],
                                'u': rel, 'c': section_of(rel),
                                'k': ('%s %s' % (title, desc))[:300]})
                have.add(norm_u(rel))
                auto += 1
        if auto:
            print('new pages indexed from those sections: %d' % auto)
        added += auto

    if added:
        out = head + json.dumps(entries, ensure_ascii=False, separators=(',', ':')) + tail
        open(ip, 'w', encoding='utf-8').write(out)
    by_sec = {}
    for e in entries:
        by_sec[e.get('c')] = by_sec.get(e.get('c'), 0) + 1
    print('search index: %d entries (%d added this build)' % (len(entries), added))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '_site',
                  sys.argv[2] if len(sys.argv) > 2 else ''))
