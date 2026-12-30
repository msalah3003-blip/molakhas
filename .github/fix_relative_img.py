#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make a relative <img src> absolute when it would 404 from the page's own URL.

Why (مسار ١٠، وكيل ١٢٤ · 30/12): a page copied to another path keeps the body's relative
`src="img/x.png"`. On the original path it resolves; on the copy it points at a directory that
does not exist and the image 404s. The rewrite happens on the staged tree, never on the source,
so the published copy is correct whatever path the page ends up on.

Only a reference that provably breaks is rewritten. The target is resolved against the page's own
served URL; if that file is missing, the file is looked up by name inside an `img/` directory of
the same tree, and the src becomes the absolute https URL of the file that does exist. If the name
matches more than one file, the page's own canonical decides; with no decision the reference is
left exactly as written and counted as ambiguous - never guessed.
"""
import pathlib
import re
import sys

BASE = 'https://msalah3003-blip.github.io/molakhas/'
SRC = re.compile(r'(<img\b[^>]*?\bsrc=")([^"]+)(")', re.I)
CANON = re.compile(r'<link[^>]+rel=["\']canonical["\'][^>]+href=["\']([^"\']+)', re.I)


def main():
    site = pathlib.Path(sys.argv[sys.argv.index('--site') + 1]).resolve()
    index = {}
    for f in site.rglob('*.png'):
        if f.parent.name == 'img':
            index.setdefault(f.name, []).append(f)
    fixed = left = ambiguous = missing = 0
    for p in sorted(site.rglob('*.html')):
        text = p.read_text(encoding='utf-8', errors='surrogateescape')
        m_canon = CANON.search(text)
        canon = m_canon.group(1) if m_canon else ''
        changed = False
        for m in list(SRC.finditer(text)):
            src = m.group(2)
            if src.startswith(('http://', 'https://', '//', 'data:', '/')):
                continue
            if (p.parent / src).exists():
                left += 1
                continue
            cands = index.get(pathlib.PurePosixPath(src).name, [])
            if len(cands) == 1:
                pick = cands[0]
            elif len(cands) > 1:
                pick = next((c for c in cands if c.parent.parent.name in canon), None)
                if pick is None:
                    ambiguous += 1
                    continue
            else:
                missing += 1
                continue
            abs_url = BASE + pick.relative_to(site).as_posix()
            text = text[:m.start(2)] + abs_url + text[m.end(2):]
            changed = True
            fixed += 1
        if changed:
            p.write_text(text, encoding='utf-8', errors='surrogateescape')
    print('relative img: %d made absolute, %d already resolved, %d ambiguous, %d not found'
          % (fixed, left, ambiguous, missing))


if __name__ == '__main__':
    main()
