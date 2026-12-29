#!/usr/bin/env python3
"""Wrap unwrapped math expressions in <bdi dir="ltr"> so they render LTR inside RTL prose.

Idempotent: text already inside <bdi> is left alone, and running twice changes nothing.
Usage: python3 .github/wrap_math_bdi.py [--apply] [--json] [paths...]
Without --apply it only reports.
"""
import os, re, sys, json

GREEK = 'ΔαβθπλμΩωρΣσφγδεζηικνξτυχψ'
SUP = '⁰¹²³⁴⁵⁶⁷⁸⁹'
MATHY = set('=+−×÷·*^<>%') | set(GREEK) | set(SUP)

RUN = re.compile(
    r'[A-Za-z0-9' + re.escape(GREEK) + SUP + r' =+\-−×÷·*/^()\[\]<>%.,\'′°]{2,}'
)
SKIP_EXT = re.compile(r'\.(zip|pdf|com|io|org|net|eg|html?|png|jpe?g|svg|css|js)\b', re.I)
NUMHYP = re.compile(r'(?<![A-Za-z])\d+\s*[-−]\s*\d+')


ATOM = re.compile(r'[A-Za-z0-9' + re.escape(GREEK) + SUP + r']')


def is_math(run):
    if '://' in run or SKIP_EXT.search(run):
        return False
    if not ATOM.search(run):
        return False
    if any(ch in MATHY for ch in run):
        return True
    if NUMHYP.search(run) and len(run) <= 14:
        return True
    return False


def trim(run):
    """Strip surrounding spaces and sentence punctuation, keep brackets balanced."""
    run = run.strip()
    while run and run[0] in " .,'":
        run = run[1:]
    while run and run[-1] in " .,'°":
        run = run[:-1]
    # drop an unbalanced trailing bracket rather than emitting broken markup
    if run.endswith(')') and run.count('(') < run.count(')'):
        run = run[:-1].rstrip()
    if run.startswith('(') and run.count('(') > run.count(')'):
        run = run[1:].lstrip()
    return run


def process_text(text):
    """Wrap math runs in one text segment. Returns (new_text, n_wrapped)."""
    out = []
    pos = 0
    n = 0
    for m in RUN.finditer(text):
        raw = m.group(0)
        if not is_math(raw):
            continue
        core = trim(raw)
        if not core or not is_math(core):
            continue
        start = m.start() + raw.index(core)
        end = start + len(core)
        # a run that opens with an operator needs the token it applies to
        if core[0] in '+=−×÷*/·^':
            j = start
            while j > pos and text[j - 1] == ' ':
                j -= 1
            k = j
            while k > pos and ((text[k - 1].isascii() and text[k - 1].isalnum())
                               or text[k - 1] in GREEK + SUP):
                k -= 1
            if k < j:
                start = k
        # a leading list marker ("2.", "3)") belongs outside the wrap
        mm = re.match(r'(\d+[.)])\s*', text[start:end])
        if mm and mm.end() < len(text[start:end]):
            start += mm.end()
        core = text[start:end].strip()
        if not core or not is_math(core):
            continue
        if start < pos:
            continue
        # a full stop that ends the segment belongs to the formula: left outside,
        # an RTL line puts it on the left edge (".Q = mcΔT"), which is the bug.
        tail = text[end:]
        if core[-1] not in '.:،' and re.fullmatch(r'[\s.،]*', tail):
            m2 = re.match(r'(\s*)([.،])', tail)
            if m2:
                core = core + m2.group(1) + m2.group(2)
                end += m2.end()
        out.append(text[pos:start])
        out.append('<bdi dir="ltr">' + core + '</bdi>')
        pos = end
        n += 1
    out.append(text[pos:])
    return ''.join(out), n


TAG = re.compile(r'<[^>]+>')
SKIP_ELEMENTS = ('script', 'style', 'pre', 'code', 'textarea', 'title')


def process_html(html):
    parts = []
    pos = 0
    depth_skip = 0
    bdi_depth = 0
    n = 0
    for m in TAG.finditer(html):
        text = html[pos:m.start()]
        tag = m.group(0)
        low = tag.lower()
        if text and depth_skip == 0 and bdi_depth == 0:
            new, k = process_text(text)
            n += k
            parts.append(new)
        elif text:
            parts.append(text)
        if re.match(r'<\s*(' + '|'.join(SKIP_ELEMENTS) + r')\b', low):
            depth_skip += 1
        elif re.match(r'<\s*/\s*(' + '|'.join(SKIP_ELEMENTS) + r')\s*>', low):
            depth_skip = max(0, depth_skip - 1)
        elif re.match(r'<\s*bdi\b', low):
            bdi_depth += 1
        elif re.match(r'<\s*/\s*bdi\s*>', low):
            bdi_depth = max(0, bdi_depth - 1)
        parts.append(tag)
        pos = m.end()
    parts.append(html[pos:])
    return ''.join(parts), n


def main():
    args = sys.argv[1:]
    apply_ = '--apply' in args
    as_json = '--json' in args
    paths = [a for a in args if not a.startswith('--')]
    if not paths:
        paths = []
        for root, _dirs, files in os.walk('x2'):
            for f in files:
                if f.endswith('.html'):
                    paths.append(os.path.join(root, f))
    rows = []
    total = 0
    changed = 0
    for p in sorted(paths):
        try:
            src = open(p, encoding='utf-8').read()
        except OSError:
            continue
        new, k = process_html(src)
        if k:
            changed += 1
            total += k
            rows.append({'path': p, 'wrapped': k})
            if apply_ and new != src:
                open(p, 'w', encoding='utf-8').write(new)
    if as_json:
        print(json.dumps({'files_scanned': len(paths), 'files_changed': changed,
                          'wrapped': total, 'rows': rows}, ensure_ascii=False))
    else:
        for r in rows:
            print(f"{r['wrapped']:4d}  {r['path']}")
        print(f"-- scanned {len(paths)} files, changed {changed}, wrapped {total}")


if __name__ == '__main__':
    main()
