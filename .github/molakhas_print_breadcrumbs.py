#!/usr/bin/env python3
"""Give every print page a way up.

The 417 pages in /print/ are A4 print views of a lesson. They carry no site
chrome at all, so a crawler that lands on one has nowhere to go: measured on the
built tree, they are reachable only through /print/index-all.html and every one
of them is a dead end. They are also in sitemap-all.xml (417 of 1,665 locs).

This adds one line under <body>: home / grade / subject / lesson, with the grade
and subject resolved from the page's own <title> ("LESSON — SUBJECT — GRADE") and
checked against the tree, so a link is written only when the target exists. The
line is hidden when the page is printed, because the printed sheet stays clean.

Usage:  python3 molakhas_print_breadcrumbs.py _site
"""
import os
import re
import sys

BASE = '/molakhas/'
ORD = {'الأول': '1', 'الاول': '1', 'الثاني': '2', 'الثالث': '3',
       'الرابع': '4', 'الخامس': '5', 'السادس': '6'}
STAGE = {'الابتدائي': 'prim', 'الإعدادي': 'prep', 'الاعدادي': 'prep', 'الثانوي': 'sec'}
SUBJ = {'اللغة العربية': 'arabic', 'العربية': 'arabic', 'الرياضيات': 'math',
        'العلوم': 'science', 'اللغة الإنجليزية': 'english', 'الإنجليزية': 'english',
        'اللغة الفرنسية': 'french', 'الفرنسية': 'french',
        'الدراسات الاجتماعية': 'studies', 'الدراسات': 'studies',
        'التربية الدينية': 'religion', 'الدين': 'religion',
        'الفيزياء': 'physics', 'الكيمياء': 'chemistry', 'الأحياء': 'biology',
        'التاريخ': 'history', 'الجغرافيا': 'geography', 'الفلسفة': 'philosophy',
        'اكتشف': 'discover', 'English': 'english', 'Math': 'math', 'Science': 'science'}
TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.S | re.I)
GRADE_RE = re.compile(r'الصف\s+(\S+)\s+(الابتدائي|الإعدادي|الاعدادي|الثانوي)')

STYLE = ('<style>@media print{.print-up{display:none!important}}'
         '.print-up{font:13px/1.6 "Noto Sans Arabic",Tahoma,Arial,sans-serif;'
         'direction:rtl;margin:0 0 10px;padding:6px 0;border-bottom:1px solid #ccc;color:#555}'
         '.print-up a{color:#0b5;text-decoration:none}.print-up a:hover{text-decoration:underline}'
         '</style>')


def subject_dirs(base):
    """(grade_dir, subject_slug) -> path of that subject's index.html, when it exists."""
    found = {}
    for dirpath, dirnames, filenames in os.walk(base):
        rel = os.path.relpath(dirpath, base).replace(os.sep, '/')
        parts = rel.split('/')
        if not parts or not re.match(r'^g[1-6]-(prim|prep|sec)$', parts[0]):
            continue
        if 'index.html' not in filenames:
            continue
        slug = parts[-1]
        found.setdefault((parts[0], slug), rel + '/index.html')
    return found


def main(base='_site'):
    if not os.path.isdir(base):
        print('no %s directory' % base)
        return 2
    subs = subject_dirs(base)
    pdir = os.path.join(base, 'print')
    if not os.path.isdir(pdir):
        print('print: no print directory, nothing to do')
        return 0
    done = skipped = 0
    unresolved = []
    for fn in sorted(os.listdir(pdir)):
        if not fn.endswith('.html'):
            continue
        path = os.path.join(pdir, fn)
        s = open(path, encoding='utf-8', errors='surrogateescape').read()
        if 'class="print-up"' in s:
            skipped += 1
            continue
        m = TITLE.search(s)
        if not m:
            unresolved.append((fn, 'no title'))
            continue
        title = m.group(1).strip()
        bits = [b.strip() for b in title.split('—')]
        grade = None
        for b in bits:
            g = GRADE_RE.search(b)
            if g and ORD.get(g.group(1)) and STAGE.get(g.group(2)):
                grade = 'g%s-%s' % (ORD[g.group(1)], STAGE[g.group(2)])
                break
        if not grade or not os.path.isfile(os.path.join(base, grade, 'index.html')):
            unresolved.append((fn, 'grade'))
            continue
        # The filename carries the subject as its prefix (math-, arabic-, science-...), and that
        # prefix is the folder name the section uses. It is more reliable than the title, which
        # says «الرياضيات البحتة» where the folder says math.
        # Two tokens first: g3-sec keeps math-pure and math-applied as separate folders, and
        # «math-» alone would land on the wrong one (or none).
        slug = None
        for cand in ('-'.join(fn.split('-')[:2]), fn.split('-')[0]):
            if (grade, cand) in subs:
                slug = cand
                break
        if not slug and fn.startswith('german') and (grade, 'lang-de') in subs:
            slug = 'lang-de'
        if slug is None:
            slug = fn.split('-')[0]
        if (grade, slug) not in subs:
            alt = None
            for b in bits:
                if b in SUBJ:
                    alt = SUBJ[b]
                    break
            slug = alt if alt and (grade, slug if False else alt) in subs else slug
        if not slug or (grade, slug) not in subs:
            unresolved.append((fn, 'subject'))
            continue
        lesson = bits[0]
        crumbs = ['<a href="%sindex.html">الرئيسية</a>' % BASE,
                  '<a href="%s%s/index.html">%s</a>' % (BASE, grade, re.search(r'الصف\s+\S+\s+\S+', title).group(0)),
                  '<a href="%s%s">%s</a>' % (BASE, subs[(grade, slug)], bits[1] if len(bits) > 1 else slug),
                  '<span>%s</span>' % lesson]
        line = ('<nav class="print-up" aria-label="مسار التنقل">%s · '
                '<a href="%sprint/index-all.html">كل النسخ للطباعة</a></nav>'
                % (' / '.join(crumbs), BASE))
        body = re.search(r'<body[^>]*>', s, re.I)
        if not body:
            unresolved.append((fn, 'no body'))
            continue
        s = s[:body.end()] + line + s[body.end():]
        if '</head>' in s and 'print-up' not in s.split('</head>')[0]:
            s = s.replace('</head>', STYLE + '</head>', 1)
        # main 17:00 (27 Dec): a print view is a duplicate of the lesson, so it stays reachable
        # and leaves the index. The sitemap builder skips noindex pages, which is what keeps it
        # out of the map without a list anybody has to maintain.
        if '<meta name="robots"' in s:
            s = re.sub(r'<meta name="robots" content="[^"]*">',
                       '<meta name="robots" content="noindex,follow">', s, count=1)
        else:
            s = s.replace('</head>', '<meta name="robots" content="noindex,follow"></head>', 1)
        open(path, 'w', encoding='utf-8', errors='surrogateescape').write(s)
        done += 1
    # 2026-12-27 20:36 (agent-01MAVAQEGFY027E91946DHW2GY, main ruled it): the print index lists
    # print views and every one of them is noindex; announcing the list itself is the same
    # contradictory signal. It carried no robots tag, so it is written here, not assumed.
    idx = os.path.join(pdir, 'index-all.html')
    if os.path.isfile(idx):
        t = open(idx, encoding='utf-8', errors='surrogateescape').read()
        if 'noindex' not in t:
            if '<meta name="robots"' in t:
                t = re.sub(r'<meta name="robots" content="[^"]*">',
                           '<meta name="robots" content="noindex,follow">', t, count=1)
            else:
                t = t.replace('</head>', '<meta name="robots" content="noindex,follow"></head>', 1)
            open(idx, 'w', encoding='utf-8', errors='surrogateescape').write(t)
            print('print index: noindex,follow written')
    print('print breadcrumbs: %d written, %d already had one, %d unresolved' % (done, skipped, len(unresolved)))
    for fn, why in unresolved[:12]:
        print('  unresolved (%s): %s' % (why, fn))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else '_site'))
