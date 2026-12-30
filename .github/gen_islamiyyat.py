#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the /islamiyyat/ section from content files in the repo.

main, 2026-12-28 16:14: the site has 22 sections and not one religious section, while 50 religious
queries have nowhere to land. The articles live in content/islamiyyat/ as a manifest plus one small
HTML file each, so every sentence is reviewable in a diff and every source is visible in the file.

Each page is built from a donor page already in the built tree, so the header, footer, CSS and
scripts stay identical to the rest of the site. The generator only replaces the head fields and the
article body.

Usage: python3 .github/gen_islamiyyat.py _site [--dry-run]
"""
import argparse
import html
import json
import os
import re
import sys

SRC = 'content/islamiyyat'
BASE = 'https://msalah3003-blip.github.io/molakhas'
MARK = '<article class="item">'
DONORS = ('about.html', 'contact.html', 'grades.html', 'index.html')
TITLE = re.compile(r'(<title>)(.*?)(</title>)', re.S)
DESC = re.compile(r'(<meta name="description" content=")[^"]*(")')
CANON = re.compile(r'(<link rel="canonical" href=")[^"]*(")')
OGURL = re.compile(r'(<meta property="og:url" content=")[^"]*(")')
OGT = re.compile(r'(<meta property="og:title" content=")[^"]*(")')
OGD = re.compile(r'(<meta property="og:description" content=")[^"]*(")')
TWT = re.compile(r'(<meta name="twitter:title" content=")[^"]*(")')
TWD = re.compile(r'(<meta name="twitter:description" content=")[^"]*(")')
OGI = re.compile(r'(<meta property="og:image" content=")[^"]*(")')
TWI = re.compile(r'(<meta name="twitter:image" content=")[^"]*(")')
CRUMBS = re.compile(r'(<nav class="crumbs"[^>]*>).*?(</nav>)', re.S)
NOTICE = re.compile(r'<div class="notice">.*?</div></div>', re.S)

# The donor's footer links are relative and only resolve from the site root. An islamiyyat page
# sits two levels deep (/molakhas/islamiyyat/<slug>/), so the same footer pointed at
# /molakhas/islamiyyat/<slug>/grades.html and 404'd on 115 links across 23 pages (measured
# 2026-12-30). Root-relative hrefs resolve the same from every depth.
FOOTLINKS = ('grades.html', 'flashcards.html', 'memos/', 'g3-sec/', 'search.html',
             'about.html', 'contact.html', 'privacy.html', 'terms.html',
             'index.html', 'assets/', 'feed.xml')


def root_relative(tail):
    for n in FOOTLINKS:
        tail = tail.replace('href="%s' % n, 'href="/molakhas/%s' % n)
    return tail


def read(p):
    return open(p, encoding='utf-8', errors='surrogateescape').read()


def donor(site):
    for name in DONORS:
        p = os.path.join(site, name)
        if os.path.isfile(p) and MARK in read(p):
            return p
    for root, _d, files in os.walk(site):
        for f in files:
            if f.endswith('.html'):
                p = os.path.join(root, f)
                if MARK in read(p):
                    return p
    return None


def head_and_tail(tpl):
    i = tpl.index(MARK)
    j = tpl.index('</article>', i) + len('</article>')
    return tpl[:i], tpl[j:]


def page(tpl_head, tpl_tail, url, title, desc, body, crumbs, img=None, alt=None, imgsrc=None):
    out = root_relative(tpl_head)
    full = title + ' | ملخّص'
    out = TITLE.sub(lambda m: m.group(1) + html.escape(full, quote=False) + m.group(3), out, count=1)
    for rx, val in ((DESC, desc), (OGD, desc), (TWD, desc)):
        out = rx.sub(lambda m, v=val: m.group(1) + html.escape(v, quote=True) + m.group(2), out, count=1)
    for rx in (CANON, OGURL):
        out = rx.sub(lambda m: m.group(1) + url + m.group(2), out, count=1)
    if img:
        for rx in (OGI, TWI):
            out = rx.sub(lambda m, v=img: m.group(1) + html.escape(v, quote=True) + m.group(2), out, count=1)
        fig = ('<figure class="art-fig" style="margin:18px 0;text-align:center">'
               '<img src="../%s" alt="%s" loading="lazy" width="1200" height="630" '
               'style="max-width:100%%;height:auto"></figure>') % (
            html.escape(imgsrc or '', quote=True), html.escape(alt or '', quote=True))
        i = body.find('</h1>')
        if i != -1:
            j = i + len('</h1>')
            body = body[:j] + '\n  ' + fig + body[j:]
    for rx in (OGT, TWT):
        out = rx.sub(lambda m: m.group(1) + html.escape(full, quote=True) + m.group(2), out, count=1)
    out = CRUMBS.sub(lambda m: m.group(1) + crumbs + m.group(2), out, count=1)
    # the donor page carries the curriculum notice ("lessons not written yet"); it is true of a
    # lesson section, not of a religious article section (main, 2026-12-28 16:14)
    out = NOTICE.sub('', out, count=1)
    return out + MARK + '\n' + body.rstrip() + '\n' + root_relative(tpl_tail)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    man_path = os.path.join(SRC, 'manifest.json')
    if not os.path.isfile(man_path):
        print('no %s, nothing to build' % man_path)
        return 0
    man = json.load(open(man_path, encoding='utf-8'))
    d = donor(a.site)
    if not d:
        print('no donor page with <article class="item"> in %s' % a.site)
        return 2
    head, tail = head_and_tail(read(d))
    built = 0
    cards = []
    for item in man['articles']:
        slug, title, desc = item['slug'], item['title'], item['description']
        src = os.path.join(SRC, slug + '.html')
        if not os.path.isfile(src):
            print('SKIP %s: no %s' % (slug, src))
            continue
        body = read(src)
        url = '%s/islamiyyat/%s/' % (BASE, slug)
        crumbs = '<a href="../../index.html">الرئيسية</a> / <a href="../">إسلاميات</a> / <span>%s</span>' % html.escape(title)
        out_dir = os.path.join(a.site, 'islamiyyat', slug)
        if not a.dry_run:
            os.makedirs(out_dir, exist_ok=True)
            open(os.path.join(out_dir, 'index.html'), 'w', encoding='utf-8', errors='surrogateescape').write(
                page(head, tail, url, title, desc, body, crumbs,
                     img=('%s/islamiyyat/%s' % (BASE, item['image'])) if item.get('image') else None,
                     alt=item.get('alt'), imgsrc=item.get('image')))
        cards.append('<li><a href="%s/">%s</a><span class="lmeta">%s</span></li>' % (slug, html.escape(title), html.escape(desc)))
        built += 1
        print('BUILD /islamiyyat/%s/ (%d chars)' % (slug, len(re.sub(r'<[^>]+>', ' ', body))))
    hub_body = ('<p><span class="tag">إسلاميات</span></p>\n  <h1>إسلاميات</h1>\n'
                '  <p class="item-sub">%s</p>\n  <ul class="lesson-list">%s</ul>' % (html.escape(man['hub_description']), '\n    '.join(cards)))
    url = BASE + '/islamiyyat/'
    crumbs = '<a href="../index.html">الرئيسية</a> / <span>إسلاميات</span>'
    if not a.dry_run:
        os.makedirs(os.path.join(a.site, 'islamiyyat'), exist_ok=True)
        open(os.path.join(a.site, 'islamiyyat', 'index.html'), 'w', encoding='utf-8', errors='surrogateescape').write(
            page(head, tail, url, 'إسلاميات', man['hub_description'], hub_body, crumbs))
    print('BUILD /islamiyyat/ hub with %d articles' % built)
    return 0


if __name__ == '__main__':
    sys.exit(main())
