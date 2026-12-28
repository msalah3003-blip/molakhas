#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Write each exam page's own description from content/descriptions.json.

Why here: the pages live inside molakhas-site.zip, so the description is written on the unzipped
_site tree in the same build that publishes it. Nothing in the zip is rewritten.

Order matters: this runs AFTER fix_exam_count.py. The description carries the question count
("16 سؤال اختيار من متعدد"), so it must be written onto a page whose count is already correct.

Number style: the description text is used exactly as written. The tag is written whole in double
quotes with html.escape, so an apostrophe or an ampersand cannot end the attribute early.

Read-back: every page must read back exactly the text in the map, or the build fails and the last
good deploy keeps serving.

Usage: python3 .github/apply_descriptions.py _site [--dry-run]
"""
import argparse
import html
import json
import os
import re
import sys

TAG = re.compile(r'<meta[^>]+name=["\']description["\'][^>]*>', re.I)
OG = re.compile(r'<meta[^>]+property=["\']og:description["\'][^>]*>', re.I)
GET = re.compile(r'<meta[^>]+name=["\']description["\'][^>]*content=["\']([^"\']*)', re.I)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--map', default='content/descriptions.json')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    data = json.load(open(a.map, encoding='utf-8'))
    changed = same = missing = 0
    for key, desc in data.items():
        rel = key + 'index.html' if key.endswith('/') else key
        path = os.path.join(a.site, rel)
        if not os.path.isfile(path):
            print('MISSING %s' % rel)
            missing += 1
            continue
        s = open(path, encoding='utf-8', errors='surrogateescape').read()
        tag = '<meta name="description" content="%s">' % html.escape(desc, quote=True)
        if TAG.search(s):
            out = TAG.sub(tag, s, count=1)
        elif '</title>' in s:
            out = s.replace('</title>', '</title>\n' + tag, 1)
        else:
            out = tag + '\n' + s
        og = '<meta property="og:description" content="%s">' % html.escape(desc, quote=True)
        if OG.search(out):
            out = OG.sub(og, out, count=1)
        if out == s:
            same += 1
        else:
            changed += 1
            if not a.dry_run:
                open(path, 'w', encoding='utf-8', errors='surrogateescape').write(out)

    bad = []
    if not a.dry_run:
        for key, desc in data.items():
            rel = key + 'index.html' if key.endswith('/') else key
            path = os.path.join(a.site, rel)
            if not os.path.isfile(path):
                continue
            m = GET.search(open(path, encoding='utf-8', errors='surrogateescape').read())
            if not m or html.unescape(m.group(1)) != desc:
                bad.append(rel)
    print('descriptions: %d pages | changed=%d same=%d missing=%d%s'
          % (len(data), changed, same, missing, ' (dry run)' if a.dry_run else ''))
    for b in bad[:20]:
        print('NOT-EXACT %s' % b)
    if missing or bad:
        print('refusing to finish: %d missing, %d not exact' % (missing, len(bad)))
        sys.exit(1)


if __name__ == '__main__':
    main()
