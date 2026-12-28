#!/usr/bin/env python3
"""Give the islamiyyat section a visible link on the home page.

main 23:30 (28 Dec): the section was reachable from one place on /molakhas/ - a line at the bottom
of the "كل الأقسام" list, under twelve school-year rows. A section that exists only in the last
list of the page is a section search engines see and readers do not. This adds it to the header nav
and to the hero actions, on the home page only: the inner pages keep their own nav, and adding a
link to every page's header is a different change.

Idempotent: a page that already carries the link is left alone.

Usage:  python3 islamiyyat_hub_link.py _site
"""
import os
import sys

HREF = 'islamiyyat/index.html'
NAV_ANCHOR = '<li><a href="search.html">بحث</a></li>'
NAV_ITEM = '<li><a href="%s">إسلاميات</a></li>' % HREF
HERO_ANCHOR = '<a class="btn btn-ghost" href="grades.html">كل السنوات الدراسية</a>'
HERO_ITEM = HERO_ANCHOR + '\n      <a class="btn btn-ghost" href="%s">إسلاميات: ٢٢ مقالًا</a>' % HREF


def main(base='_site'):
    path = os.path.join(base, 'index.html')
    if not os.path.isfile(path):
        print('no %s' % path)
        return 2
    s = open(path, encoding='utf-8', errors='surrogateescape').read()
    if 'href="%s"' % HREF in s:
        print('home page already links the section')
        return 0
    changed = 0
    if NAV_ANCHOR in s:
        s = s.replace(NAV_ANCHOR, NAV_ITEM + NAV_ANCHOR, 1)
        changed += 1
    if HERO_ANCHOR in s:
        s = s.replace(HERO_ANCHOR, HERO_ITEM, 1)
        changed += 1
    if not changed:
        print('no anchor found on the home page - nothing written')
        return 3
    open(path, 'w', encoding='utf-8', errors='surrogateescape').write(s)
    print('home page: %d link(s) added' % changed)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '_site'))
