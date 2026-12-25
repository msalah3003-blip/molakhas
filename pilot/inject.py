# -*- coding: utf-8 -*-
"""Pilot: put one real, credited photo above the content on 20 lesson pages.

Runs inside the deploy workflow after the site zip is unpacked:
    python3 pilot/inject.py _site

Nothing else on the page is touched: the figure is inserted before the first
<div class="toc">, and one small <style> block goes into <head>.
"""
import json, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
STYLE = ("<style>"
         ".pilot-photo{margin:0 0 2rem;border:1px solid #e4d9c2;border-radius:16px;overflow:hidden;background:#fffdf8}"
         ".pilot-photo img{display:block;width:100%;max-height:280px;object-fit:cover}"
         ".pilot-photo figcaption{font-size:.8rem;line-height:1.7;color:#7a7566;padding:.55rem .9rem}"
         ".pilot-photo figcaption a{color:#0d6b5b}"
         "@media (max-width:760px){.pilot-photo img{max-height:180px}}"
         "</style>")

def esc(s):
    return (s or '').replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')

def find_root(site):
    if os.path.isdir(os.path.join(site, 'g1-prep')):
        return site
    try:
        subs = [d for d in sorted(os.listdir(site)) if os.path.isdir(os.path.join(site, d))]
    except OSError:
        subs = []
    for d in subs:
        if os.path.isdir(os.path.join(site, d, 'g1-prep')):
            return os.path.join(site, d)
    print('pilot: site root not found; top level = %s' % subs[:10])
    return site


def main(site):
    site = find_root(site)
    items = json.load(open(os.path.join(HERE, 'images.json'), encoding='utf-8'))
    dst_dir = os.path.join(site, 'img', 'pilot')
    os.makedirs(dst_dir, exist_ok=True)
    done = 0
    for it in items:
        page = os.path.join(site, it['page'])
        if not os.path.isfile(page):
            print('pilot: skip, page not found: %s' % it['page'])
            continue
        src_img = os.path.join(HERE, it['img'])
        if not os.path.isfile(src_img):
            print('pilot: skip, image not in repo: %s' % it['img'])
            continue
        try:
            shutil.copy(src_img, os.path.join(dst_dir, it['img']))
        except OSError as e:
            print('pilot: skip, copy failed: %s' % e)
            continue
        depth = it['page'].count('/')          # g1-prep/general/science/cell/x.html -> 4
        src = '../' * depth + 'img/pilot/' + it['img']
        author = (it.get('artist') or '').strip()
        if not author or author == 'مصدر الصورة':
            author = 'Wikimedia Commons'
        credit = esc(author)
        if it.get('lic'):
            credit += ' · ' + esc(it['lic'])
        if it.get('src'):
            credit = ('<a href="%s" rel="noopener nofollow" target="_blank">%s</a>'
                      % (esc(it['src']), credit))
        fig = ('<figure class="pilot-photo">'
               '<img src="%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async">'
               '<figcaption>%s</figcaption></figure>'
               % (src, esc(it['alt']), it['w'], it['h'], credit))
        html = open(page, encoding='utf-8').read()
        if 'class="pilot-photo"' in html:
            continue
        i = html.find('<div class="toc">')
        if i < 0:
            print('pilot: skip, no toc anchor: %s' % it['page'])
            continue
        html = html[:i] + fig + '\n    ' + html[i:]
        if '.pilot-photo{' not in html:
            j = html.find('</head>')
            html = html[:j] + STYLE + html[j:]
        open(page, 'w', encoding='utf-8').write(html)
        done += 1
    print('pilot photos: %d pages' % done)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else '_site')
