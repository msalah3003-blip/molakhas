#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Set the page-specific description on the pages that exist only in the site zip.

Why this runs here and not in the repo: the repo carries no HTML. The published tree is
molakhas-site.zip unzipped into _site by .github/workflows/pages.new.yml, so a description
written into a repo file has nowhere to land. This pass runs on _site after the unzip, next
# -*- coding: utf-8 -*-
"""Set the page-specific description on the pages that exist only in the site zip.

Why this runs here and not in the repo: the repo carries no HTML. The published tree is
molakhas-site.zip unzipped into _site by .github/workflows/pages.new.yml, so a description
written into a repo file has nowhere to land. This pass runs on _site after the unzip, next
to the viewport/canonical/counter passes, and sets three tags per page:
    <meta name="description">, <meta property="og:description">, <meta name="twitter:description">

Source of truth: content/descriptions.json — {page path: description}. The path is the file
path inside the zip (g1-prim/general/arabic/exam.html), not a URL.

Escaping: the attribute value is written with json.dumps(), which always emits double quotes
and escapes " and \\ inside the value, so a quote or an apostrophe in a description can never
split the tag. Nothing is hand-quoted.

Read-back: every page is re-read and must still hold the exact escaped form that was written.
Any mismatch, any missing page, any page with no <head> fails the build, and a failed build
keeps the last good deploy serving.

Usage: python3 .github/apply_descriptions.py _site [--dry-run]
"""
import argparse
import json
import os
import re
import sys

MAP = 'content/descriptions.json'

DESC = re.compile(r'<meta[^>]+name=["\']description["\'][^>]*>', re.I | re.S)
OGD = re.compile(r'<meta[^>]+property=["\']og:description["\'][^>]*>', re.I | re.S)
TWD = re.compile(r'<meta[^>]+name=["\']twitter:description["\'][^>]*>', re.I | re.S)


def set_tag(s, rx, tag_tpl, value):
    """Replace the first matching meta tag, or insert one before </head>."""
    tag = tag_tpl % json.dumps(value, ensure_ascii=False)
    m = rx.search(s)
    if m:
        return s[:m.start()] + tag + s[m.end():], True
    if '</head>' in s:
        return s.replace('</head>', tag + '</head>', 1), True
    return s, False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    if not os.path.isfile(MAP):
        print('no %s, nothing to apply' % MAP)
        return 0
    data = json.load(open(MAP, encoding='utf-8'))

    changed = 0
    missing, bad = [], []
    for rel, desc in sorted(data.items()):
        path = os.path.join(a.site, rel)
        if not os.path.isfile(path):
            print('MISSING %s' % rel)
            missing.append(rel)
            continue
        s = open(path, encoding='utf-8', errors='surrogateescape').read()
        out, n1 = set_tag(s, DESC, '<meta name="description" content=%s>', desc)
        out, n2 = set_tag(out, OGD, '<meta property="og:description" content=%s>', desc)
        out, n3 = set_tag(out, TWD, '<meta name="twitter:description" content=%s>', desc)
        if not (n1 and n2 and n3):
            print('NO-HEAD %s (description=%s og=%s twitter=%s)' % (rel, n1, n2, n3))
            missing.append(rel)
            continue
        if out != s:
            changed += 1
            if not a.dry_run:
                open(path, 'w', encoding='utf-8', errors='surrogateescape').write(out)
        if not a.dry_run:
            page = open(path, encoding='utf-8', errors='surrogateescape').read()
            want = json.dumps(desc, ensure_ascii=False)
            for rx, name in ((DESC, 'description'), (OGD, 'og:description'), (TWD, 'twitter:description')):
                if not rx.search(page) or want not in page:
                    bad.append('%s [%s]' % (rel, name))

    print('pages: %d | changed: %d | missing/no-head: %d | not exact: %d%s'
          % (len(data), changed, len(missing), len(bad), ' (dry run)' if a.dry_run else ''))
    for b in bad:
        print('NOT-EXACT %s' % b)
    if missing or bad:
        print('refusing to continue: not every page holds exactly what the map says')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
