#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Move the build notice from the top of the page to just before the footer.

main, 2026-12-28 15:55: the notice is honest and the reader needs it, but it was the first ~60
characters on 1895 pages, so every page opened with the same repeated sentence instead of its own
unit name. The words stay exactly the same; only their position changes: out of the top, in above
the footer, after the lesson list.

Usage: python3 .github/banner_move.py _site [--dry-run]
"""
import argparse
import os
import re
import sys

NOTICE = re.compile(r'<div class="notice">.*?</div></div>', re.S)
FOOTER = re.compile(r'<footer\b', re.I)
TOP_BOUND = re.compile(r'<header\b', re.I)
# keep it looking like a closing note rather than a top bar
INLINE = 'style="border-bottom:0;border-top:1px solid var(--line);margin-top:28px"'


def move(html):
    m = NOTICE.search(html)
    if not m:
        return html, 'no-notice'
    block = m.group(0)
    head = html[:m.start()]
    if TOP_BOUND.search(head):
        return html, 'not-at-top'
    f = FOOTER.search(html, m.end())
    if not f:
        return html, 'no-footer'
    rest = html[:m.start()] + html[m.end():]
    f2 = FOOTER.search(rest)
    moved = block.replace('<div class="notice">', '<div class="notice" ' + INLINE + '>', 1)
    out = rest[:f2.start()] + moved + rest[f2.start():]
    return out, 'moved'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    scanned = moved = other = 0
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
            out, why = move(s)
            if why != 'moved':
                other += 1
                continue
            moved += 1
            if not a.dry_run:
                open(p, 'w', encoding='utf-8', errors='surrogateescape').write(out)
    print('pages scanned   : %d' % scanned)
    print('notice moved    : %d' % moved)
    print('left alone      : %d' % other)
    return 0


if __name__ == '__main__':
    sys.exit(main())
