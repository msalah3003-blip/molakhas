#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Replace the article body of a page in the built tree with a written lesson.

main, 2026-12-28 15:55: the unit pages are the curriculum map, and 435 of them carry a title and a
lesson list and nothing else. The written lesson lives in the repo as a small HTML file under
content/lessons/, mirroring the page path, so the text is reviewable in a diff instead of being
buried in the 26 MB site zip.

A flat file name encodes the page path with a double underscore:
content/lessons/g3-sec__science-sci__physics__laser.html replaces the inside of
<article class="item"> ... </article> on _site/g3-sec/science-sci/physics/laser/index.html.
A missing target page is skipped and reported, never created.

Usage: python3 .github/inject_content.py _site [--dry-run]
"""
import argparse
import os
import re
import sys

SRC = 'content/lessons'
ARTICLE = re.compile(r'(<article class="item">)(.*?)(</article>)', re.S)
TITLE = re.compile(r'(<title>)(.*?)(</title>)', re.S)
LESSON_TITLE = re.compile(r'^\s*<!--\s*title:\s*(.+?)\s*-->\s*\n', re.S)
CRUMB = re.compile(r'(<nav class="crumbs"[^>]*>.*?)<span>(.*?)</span>(\s*</nav>)', re.S)
OGTITLE = re.compile(r'(<meta property="og:title" content=")[^"]*(")')
TWTITLE = re.compile(r'(<meta name="twitter:title" content=")[^"]*(")')
LDNAME = re.compile(r'("name"\s*:\s*")[^"]*(")')
LDJSON = re.compile(r'(<script type="application/ld\+json">)(.*?)(</script>)', re.S)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    if not os.path.isdir(SRC):
        print('no %s directory, nothing to inject' % SRC)
        return 0
    injected = skipped = 0
    for root, _d, files in os.walk(SRC):
        for name in files:
            if not name.endswith('.html'):
                continue
            src = os.path.join(root, name)
            rel = os.path.relpath(src, SRC)[: -len('.html')].replace('__', '/') + '/index.html'
            target = os.path.join(a.site, rel)
            if not os.path.isfile(target):
                print('SKIP %s: no page at %s' % (rel, target))
                skipped += 1
                continue
            body = open(src, encoding='utf-8').read()
            # an explicit lesson title beats the generated one: main's rule is that a chapter number
            # we cannot verify against the official syllabus is not published (2026-12-28 16:03).
            custom = LESSON_TITLE.match(body)
            if custom:
                body = body[custom.end():]
            page = open(target, encoding='utf-8', errors='surrogateescape').read()
            new, n = ARTICLE.subn(lambda m: m.group(1) + '\n' + body.rstrip() + '\n' + m.group(3), page, count=1)
            if not n:
                print('SKIP %s: no <article class="item"> in the page' % rel)
                skipped += 1
                continue
            injected += 1
            print('INJECT %s (%d chars of text)' % (rel, len(re.sub(r'<[^>]+>', ' ', body))))
            # the page is a written lesson now, so the title stops calling itself an overview
            if custom:
                new = TITLE.sub(lambda m: m.group(1) + custom.group(1) + ' | ملخّص' + m.group(3), new, count=1)
                # the breadcrumb ends with the page name, and the generated one carries a chapter
                # number nobody verified; the lesson's own title replaces it (main, 2026-12-28 16:09)
                new = CRUMB.sub(lambda m: m.group(1) + '<span>' + custom.group(1) + '</span>' + m.group(3), new, count=1)
                # the same unverified chapter number rides in the social and structured-data titles
                new = OGTITLE.sub(lambda m: m.group(1) + custom.group(1) + ' | ملخّص' + m.group(2), new, count=1)
                new = TWTITLE.sub(lambda m: m.group(1) + custom.group(1) + ' | ملخّص' + m.group(2), new, count=1)
                def _ld(m):
                    block = m.group(2)
                    if 'CollectionPage' not in block:
                        return m.group(0)
                    return m.group(1) + LDNAME.sub(lambda n: n.group(1) + custom.group(1) + n.group(2), block) + m.group(3)
                new = LDJSON.sub(_ld, new)
            else:
                new = TITLE.sub(lambda m: m.group(1) + re.sub(r'\s*[—–-]\s*نظرة عامة', '', m.group(2)) + m.group(3), new, count=1)
            if not a.dry_run:
                open(target, 'w', encoding='utf-8', errors='surrogateescape').write(new)
    print('lessons injected: %d, skipped: %d' % (injected, skipped))
    return 0


if __name__ == '__main__':
    sys.exit(main())
