#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Make every exam page's question count match the questions it actually ships.

The problem: all 104 exam pages open with "20 سؤالًا اختيار من متعدد" in <p class="item-sub">,
but the real counts are 4, 8, 12, 16 and 20. Measured on the zip: 1,664 questions across 104
pages, not 2,080, and 70 pages state a number they do not have. A student opens a 4-question
page that promises 20.

Why here: the pages live inside molakhas-site.zip, not in the repo, so this runs on the
unzipped _site in the same build that publishes it. Nothing in the zip is rewritten, and the
number stays right if a page is regenerated with a different question count.

Count method: class="q" on the question blocks. Not the phrase "الإجابة الصحيحة", which also
appears in the page's own instructions and reads one too high.

Number style: the digit style already on the page is kept (Western 20 stays Western, ٢٠ stays
Arabic-Indic). The word after it follows Arabic grammar: 3-10 take أسئلة, 11 and up take سؤالًا.

Read-back: after writing, the sentence must show the counted number and the right word, or the
build fails and the last good deploy keeps serving.

Usage: python3 .github/fix_exam_count.py _site [--dry-run]
"""
import argparse
import os
import re
import sys

QBLOCK = re.compile(r'class="q"')
SUB = re.compile(r'(<p class="item-sub">)(.*?)(</p>)', re.S)
COUNTED = re.compile(r'([0-9\u0660-\u0669]{1,3})(\s*)(سؤالًا|أسئلة|سؤال)(\s+اختيار من متعدد)')
AR_DIGITS = '٠١٢٣٤٥٦٧٨٩'


def localize(n, like):
    """Write n in the same digit style as the number already on the page."""
    if like and all(('\u0660' <= c <= '\u0669') for c in like):
        return ''.join(AR_DIGITS[int(d)] for d in str(n))
    return str(n)


def word_for(n):
    return 'أسئلة' if 3 <= n <= 10 else 'سؤالًا'


def fix_page(path, dry_run):
    s = open(path, encoding='utf-8', errors='surrogateescape').read()
    n = len(QBLOCK.findall(s))
    if n == 0:
        return ('NO-QUESTIONS', 0, s)

    sub = SUB.search(s)
    if not sub:
        return ('NO-SUB', n, s)
    m = COUNTED.search(sub.group(2))
    if not m:
        return ('NO-SENTENCE', n, s)

    want = localize(n, m.group(1)) + m.group(2) + word_for(n) + m.group(4)
    new_sub = sub.group(2)[:m.start()] + want + sub.group(2)[m.end():]
    out = s[:sub.start(2)] + new_sub + s[sub.end(2):]

    # read back: the sentence must now carry the counted number and the matching word
    back = COUNTED.search(SUB.search(out).group(2))
    if not back or back.group(1) != localize(n, m.group(1)) or back.group(3) != word_for(n):
        return ('READ-BACK-FAILED', n, s)

    if out != s and not dry_run:
        open(path, 'w', encoding='utf-8', errors='surrogateescape').write(out)
    return ('CHANGED' if out != s else 'OK', n, out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('site')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    files = []
    for root, _d, names in os.walk(a.site):
        for name in names:
            if name == 'exam.html':
                files.append(os.path.join(root, name))
    files.sort()

    tally, problems, total = {}, [], 0
    for path in files:
        status, n, _ = fix_page(path, a.dry_run)
        tally[status] = tally.get(status, 0) + 1
        total += n
        if status in ('NO-QUESTIONS', 'NO-SUB', 'NO-SENTENCE', 'READ-BACK-FAILED'):
            problems.append('%s %s (%d questions)' % (status, os.path.relpath(path, a.site), n))

    print('exam pages: %d | questions: %d | %s%s'
          % (len(files), total, ', '.join('%s=%d' % kv for kv in sorted(tally.items())),
             ' (dry run)' if a.dry_run else ''))
    for p in problems:
        print('PROBLEM %s' % p)
    if problems:
        print('refusing to continue: %d page(s) could not be corrected' % len(problems))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
