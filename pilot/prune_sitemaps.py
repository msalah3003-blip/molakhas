# -*- coding: utf-8 -*-
"""Drop sitemap entries whose page does not exist in the built site.

The site ships as a zip; some sitemaps list pages that were never built
(measured 2026-12-25: whole g3-sec chemistry sections return 404). A sitemap
that advertises dead URLs is worse than a smaller one, so every <url> block
whose <loc> has no file behind it is removed here, after unzip.

Never fails the build: any error is printed and the step exits 0.
"""
import glob, os, re, sys

ROOT_PREFIX = '/molakhas/'


def url_to_rel(loc):
    rest = loc.split('://', 1)[-1]
    if '/' not in rest:
        return None
    path = rest.split('/', 1)[1]          # host -> path
    if not path.startswith(ROOT_PREFIX):
        return None
    rel = path[len(ROOT_PREFIX):]
    if rel == '' or rel.endswith('/'):
        rel += 'index.html'
    return rel.split('#')[0].split('?')[0]


def main(site):
    total_removed = 0
    for sm in sorted(glob.glob(os.path.join(site, '**', '*.xml'), recursive=True)):
        try:
            text = open(sm, encoding='utf-8').read()
        except Exception:
            continue
        if '<urlset' not in text:
            continue
        blocks = re.findall(r'<url>.*?</url>', text, re.S)
        if not blocks:
            continue
        kept, removed = [], []
        for b in blocks:
            m = re.search(r'<loc>\s*([^<\s]+)\s*</loc>', b)
            if not m:
                kept.append(b); continue
            rel = url_to_rel(m.group(1))
            if rel is None or os.path.isfile(os.path.join(site, rel)):
                kept.append(b)
            else:
                removed.append(rel)
        if not removed:
            continue
        new = text
        for b in removed and [b for b in blocks if b not in kept]:
            new = new.replace(b, '', 1)
        new = re.sub(r'\n{3,}', '\n\n', new)
        open(sm, 'w', encoding='utf-8').write(new)
        total_removed += len(removed)
        print('pruned %d dead urls from %s (kept %d)'
              % (len(removed), os.path.relpath(sm, site), len(kept)))
        for r in removed[:12]:
            print('   -', r)
        if len(removed) > 12:
            print('   ... %d more' % (len(removed) - 12))
    print('sitemap prune: %d dead urls removed' % total_removed)


if __name__ == '__main__':
    try:
        main(sys.argv[1] if len(sys.argv) > 1 else '_site')
    except Exception as e:  # noqa: BLE001
        print('sitemap prune skipped: %s' % e)
