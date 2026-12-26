# --- ad units (Adsterra + Monetag only: these sites carry no AdSense) ---
_AD_MT = "<script>(function(s){s.dataset.zone='%s',s.src='https://nap5k.com/tag.min.js'})" \
         "([document.documentElement, document.body].filter(Boolean).pop().appendChild(document.createElement('script')))</script>"
AD_HEAD = (_AD_MT % "12515460") + (_AD_MT % "12515464")
AD_END = (_AD_MT % "12515465") + (_AD_MT % "12515466")
AD_BANNER = ('<div class="ad-slot ad-slot-a" data-ad-slot="a" style="text-align:center;margin:18px 0;'
             'overflow:hidden;min-height:90px"><script>atOptions = { \'key\' : \'8ea432186d9eb9fa57b73ae557cb0fe2\', '
             '\'format\' : \'iframe\', \'height\' : 90, \'width\' : 728, \'params\' : {} };</script>'
             '<script data-cfasync="false" src="https://bauval.org/22/8ea432186d9eb9fa57b73ae557cb0fe2"></script></div>')
AD_BOX = ('<div class="ad-slot ad-slot-b" data-ad-slot="b" style="text-align:center;margin:18px 0;'
          'overflow:hidden;min-height:250px"><script>atOptions = { \'key\' : \'8447dd9fe112fc63f9d6cfebd56a6566\', '
          '\'format\' : \'iframe\', \'height\' : 250, \'width\' : 300, \'params\' : {} };</script>'
          '<script data-cfasync="false" src="https://bauval.org/22/8447dd9fe112fc63f9d6cfebd56a6566"></script></div>')


def with_ads(html):
    """No ad units. main, 2026-12-26 13:05: zero ad networks on any GitHub Pages repo.

    This used to inject 3 Adsterra units + 4 Monetag tags per page. The publish step stripped them
    afterwards, and when that step was deleted at 12:50 (51116a8) the ads went straight to readers —
    measured at 13:11 on /molakhas/ (3 atOptions + 3 bauval + 4 nap5k). The generator is where the
    code came from, so the generator is where it stops.
    """
    return html

# --- end ad units ---
#!/usr/bin/env python3
"""Restyle lesson pages to the d4 template.

Wrapper only. Every content node inside <article class="item"> is copied
byte for byte; the script inserts a hero wrapper, decorative section numbers,
a stylesheet link and a class on <html>. Nothing is rewritten, reordered or
dropped.

  python3 tools/restyle.py --site _site --batch batch1 --apply
  python3 tools/restyle.py --site _site --batch batch1 --revert
  python3 tools/restyle.py --site _site --batch batch1 --check

A batch file (tools/batches/<name>.txt) lists lesson paths relative to the
site root, one per line. Backups of the pre-change pages are written to
_design/prev/<path> and recorded in _design/prev/<batch>.json.
"""
import argparse, json, os, re, shutil, sys

CSS = r"""/* d4 template restyle. Wrapper only: nothing here changes text or order. */
html.tpl-d4{background:#f7f1e3}
.tpl-d4 body{background:#f7f1e3;color:#12211d}
.tpl-d4 .wrap{max-width:1000px}
.tpl-d4 .item{max-width:820px;margin:0 auto;padding:0 0 3rem}

/* hero */
.tpl-d4 .d4-hero{position:relative;overflow:hidden;background:#04201c;color:#f7f1e3;border-radius:20px;
 padding:clamp(1.6rem,4vw,3.2rem);margin:1rem 0 2.4rem}
.tpl-d4 .d4-hero .d4-orn{position:absolute;inset:0;width:100%;height:100%;opacity:.9;pointer-events:none}
.tpl-d4 .d4-hero > *{position:relative;z-index:1}
.tpl-d4 .d4-hero .tag{background:rgba(247,241,227,.1);color:#f0c979;border:1px solid rgba(240,201,121,.28);
 border-radius:999px;padding:.2rem .7rem;font-size:.78rem;text-decoration:none}
.tpl-d4 .d4-hero .tag bdi{color:#f7f1e3}
.tpl-d4 .d4-hero h1{font-size:clamp(1.9rem,5vw,3.3rem);line-height:1.18;margin:.9rem 0 .7rem;color:#f7f1e3}
.tpl-d4 .d4-hero .item-sub{font-size:clamp(1rem,2vw,1.18rem);line-height:1.85;color:#cfe0da;max-width:56ch;margin:0}
.tpl-d4 .d4-hero p{margin:0 0 .6rem}

/* table of contents */
.tpl-d4 .toc{background:#fffdf8;border:1px solid #e4d9c2;border-radius:14px;padding:1rem 1.2rem;margin:0 0 2.4rem}
.tpl-d4 .toc b{display:block;font-size:.82rem;letter-spacing:.08em;color:#7a7566;margin-bottom:.6rem}
.tpl-d4 .toc ol{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:.45rem}
.tpl-d4 .toc li{margin:0}
.tpl-d4 .toc a{display:inline-block;padding:.3rem .7rem;border-radius:999px;background:#f2ead8;
 color:#0d3d34;text-decoration:none;font-size:.86rem;border:1px solid #e4d9c2}
.tpl-d4 .toc a:hover{background:#c8892a;color:#fffdf8;border-color:#c8892a}

/* section headings: a number leads the block */
.tpl-d4 h2{position:relative;font-size:clamp(1.35rem,3vw,1.9rem);line-height:1.3;color:#08281f;
 margin:3rem 0 1rem;padding-top:1.5rem;border-top:1px solid #e4d9c2}
.tpl-d4 h2 .d4-n{display:inline-block;min-width:2.1rem;margin-inline-end:.6rem;color:#c8892a;
 font-size:.95rem;font-weight:700;letter-spacing:.08em;vertical-align:.15em}
.tpl-d4 h2::after{content:"";position:absolute;top:-1px;inset-inline-start:0;width:3.4rem;height:3px;background:#c8892a}
.tpl-d4 h3{font-size:clamp(1.1rem,2.4vw,1.35rem);color:#0d3d34;margin:1.8rem 0 .6rem}

/* body text */
.tpl-d4 .prose p,.tpl-d4 .item > p{font-size:1.03rem;line-height:1.95;color:#20302c;max-width:68ch}
.tpl-d4 .prose ul,.tpl-d4 .prose ol,.tpl-d4 .item > ul{font-size:1.03rem;line-height:1.95;color:#20302c;padding-inline-start:1.2rem}
.tpl-d4 .prose li,.tpl-d4 .item > ul li{margin:.35rem 0}
.tpl-d4 .prose b,.tpl-d4 .item b{color:#08281f}

/* notes */
.tpl-d4 .note{background:#fffdf8;border:1px solid #e4d9c2;border-inline-start:4px solid #c8892a;
 border-radius:12px;padding:1rem 1.1rem;margin:1.4rem 0;color:#20302c;line-height:1.9}
.tpl-d4 .note b{display:block;color:#8a5a12;font-size:.86rem;letter-spacing:.06em;margin-bottom:.4rem}
.tpl-d4 .note ul{margin:.2rem 0 0;padding-inline-start:1.1rem}

/* question bank */
.tpl-d4 .faq details{background:#fffdf8;border:1px solid #e4d9c2;border-radius:12px;padding:.85rem 1rem;margin:.7rem 0}
.tpl-d4 .faq summary{cursor:pointer;font-weight:600;color:#0d3d34;line-height:1.8}
.tpl-d4 .faq .ans{margin-top:.6rem;color:#20302c;line-height:1.9}

/* quiz */
.tpl-d4 .quiz{background:#04201c;color:#f7f1e3;border-radius:16px;padding:clamp(1.1rem,3vw,1.8rem);margin:1.4rem 0}
.tpl-d4 .quiz h3{color:#f7f1e3;margin-top:0}
.tpl-d4 .quiz .q{margin:1.1rem 0;padding-top:1rem;border-top:1px solid rgba(247,241,227,.14)}
.tpl-d4 .quiz .qt{display:block;font-weight:600;margin-bottom:.6rem;color:#f7f1e3;line-height:1.8}
.tpl-d4 .quiz .opt{display:flex;gap:.55rem;align-items:flex-start;padding:.45rem .6rem;border-radius:8px;color:#d7e5df;cursor:pointer}
.tpl-d4 .quiz .opt:hover{background:rgba(247,241,227,.06)}
.tpl-d4 .quiz .why{color:#f0c979;font-size:.92rem;margin:.5rem 0 0}
.tpl-d4 .quiz button{background:#c8892a;color:#1b1206;border:0;border-radius:10px;padding:.6rem 1.2rem;font:inherit;font-weight:700;cursor:pointer}
.tpl-d4 .quiz button.ghost{background:transparent;color:#f0c979;border:1px solid rgba(240,201,121,.4)}
.tpl-d4 .quiz .quiz-result{color:#f7f1e3;margin-top:.7rem}

/* quiz contrast: the page CSS paints .opt white, so force the dark card's colours */
.tpl-d4 .quiz{background:#04201c;border-color:#0f4b41;color:#f7f1e3}
.tpl-d4 .quiz h3{background:none;color:#f7f1e3}
.tpl-d4 .quiz .q{border-color:rgba(247,241,227,.14)}
.tpl-d4 .quiz .opt{background:rgba(247,241,227,.07);border:1px solid rgba(247,241,227,.18);color:#f7f1e3}
.tpl-d4 .quiz .opt span,.tpl-d4 .quiz .opt b{color:#f7f1e3}
.tpl-d4 .quiz .opt:hover{background:rgba(247,241,227,.14);border-color:#f0c979}
.tpl-d4 .quiz .opt.right{background:#0f4b41;border-color:#7fd0c2}
.tpl-d4 .quiz .opt.wrong{background:#3a1a16;border-color:#e78a72}
.tpl-d4 .quiz .why{color:#f0c979}
.tpl-d4 .quiz .quiz-result{color:#f7f1e3}
.tpl-d4 .quiz .qt{color:#f7f1e3}

/* pdf and navigation */
.tpl-d4 .pdf-row{display:flex;flex-wrap:wrap;gap:.7rem;margin:1.6rem 0}
.tpl-d4 .pdf-link{display:inline-block;background:#c8892a;color:#1b1206;text-decoration:none;font-weight:700;
 border-radius:10px;padding:.7rem 1.1rem;font-size:.95rem}
.tpl-d4 .pdf-link + .pdf-link{background:transparent;color:#0d3d34;border:1px solid #c9bfa6}
.tpl-d4 .lesson-nav{display:flex;justify-content:space-between;gap:1rem;margin:2rem 0 0;padding-top:1.4rem;border-top:1px solid #e4d9c2}
.tpl-d4 .lesson-nav a{color:#0d6b5f;font-weight:600;text-decoration:none}

/* motion: decoration only, never required to read */
@keyframes d4-drift{0%{transform:translateY(0)}50%{transform:translateY(-6px)}100%{transform:translateY(0)}}
@keyframes d4-breathe{0%,100%{opacity:.55}50%{opacity:.95}}
@keyframes d4-mote{0%{transform:translate3d(0,0,0);opacity:.2}50%{opacity:.85}100%{transform:translate3d(6px,-14px,0);opacity:.2}}
.tpl-d4 .d4-orn .m{animation:d4-mote 7s ease-in-out infinite}
.tpl-d4 .d4-orn .m:nth-child(2n){animation-duration:9s;animation-delay:-2s}
.tpl-d4 .d4-orn .m:nth-child(3n){animation-duration:11s;animation-delay:-4s}
.tpl-d4 .d4-orn .glow{animation:d4-breathe 8s ease-in-out infinite}
@supports (animation-timeline: view()){
 .tpl-d4 h2,.tpl-d4 .prose,.tpl-d4 .note,.tpl-d4 .faq,.tpl-d4 .quiz,.tpl-d4 .pdf-row{
  animation:d4-in linear both;animation-timeline:view();animation-range:entry 8% entry 55%}
 @keyframes d4-in{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
}
@media(prefers-reduced-motion:reduce){
 .tpl-d4 *,.tpl-d4 *::before,.tpl-d4 *::after{animation:none!important;transition:none!important}
}
@media(max-width:820px){
 .tpl-d4 .d4-hero{border-radius:16px;padding:1.4rem 1.1rem}
 .tpl-d4 h2{margin-top:2.2rem}
 .tpl-d4 .pdf-row{flex-direction:column}
 .tpl-d4 .pdf-link{text-align:center}
 .tpl-d4 .lesson-nav{flex-direction:column;align-items:flex-start}
}
"""

ORN = ('<svg class="d4-orn" viewBox="0 0 900 420" preserveAspectRatio="xMidYMid slice" aria-hidden="true" focusable="false">'
       '<defs><radialGradient id="d4g" cx=".5" cy=".5" r=".5">'
       '<stop offset="0" stop-color="#f0c979" stop-opacity=".30"/>'
       '<stop offset="1" stop-color="#f0c979" stop-opacity="0"/></radialGradient></defs>'
       '<circle class="glow" cx="700" cy="90" r="230" fill="url(#d4g)"/>'
       '<path d="M120 330 C 300 250 600 250 780 330" fill="none" stroke="#f0c979" stroke-opacity=".18" stroke-width="1.5"/>'
       '<path d="M150 360 C 320 290 580 290 750 360" fill="none" stroke="#f0c979" stroke-opacity=".12" stroke-width="1.5"/>'
       '<path d="M180 390 C 340 330 560 330 720 390" fill="none" stroke="#f0c979" stroke-opacity=".08" stroke-width="1.5"/>'
       + "".join('<circle class="m" cx="%d" cy="%d" r="%s" fill="#f0c979" fill-opacity=".5"/>' % (x, y, r)
                 for x, y, r in [(640,70,2.5),(760,140,2),(600,150,3),(820,90,2),(690,200,2.5),
                                 (740,40,1.8),(860,180,2.2),(560,60,2),(300,120,2),(180,200,1.8),
                                 (420,90,2.4),(90,140,2)]) +
       '</svg>')


def find_article(html):
    m = re.search(r'<article class="item">.*?</article>', html, re.S)
    return m


def transform(html, relprefix):
    """Insert the d4 wrapper. Content nodes are copied, never rewritten."""
    if 'tpl-d4' in html:
        return html, "already"
    art = find_article(html)
    if not art:
        return None, "no article.item"
    block = art.group(0)

    # hero: the tag row + h1 + item-sub, wrapped as-is
    m = re.search(r'(\s*<p>(?:(?!</p>).)*class="tag".*?</p>\s*<h1>.*?</h1>\s*<p class="item-sub">.*?</p>)',
                  block, re.S)
    if not m:
        return None, "hero parts not found"
    hero_inner = m.group(1)
    hero = '<div class="d4-hero">' + ORN + hero_inner + '</div>'
    newblock = block[:m.start(1)] + hero + block[m.end(1):]

    # number every section heading; the number is decorative and aria-hidden
    n = [0]

    def num(mm):
        n[0] += 1
        return mm.group(1) + '<span class="d4-n" aria-hidden="true">%02d</span>' % n[0]
    newblock = re.sub(r'(<h2[^>]*>)', num, newblock)

    out = html[:art.start()] + newblock + html[art.end():]
    # stylesheet link next to the existing one, and the flag on <html>
    out = out.replace('<link rel="stylesheet" href="%sassets/style.css">' % relprefix,
                      '<link rel="stylesheet" href="%sassets/style.css">\n'
                      '<link rel="stylesheet" href="%sassets/tpl-d4.css?v=2">' % (relprefix, relprefix), 1)
    out = out.replace('<html lang="ar" dir="rtl">', '<html lang="ar" dir="rtl" class="tpl-d4">', 1)
    if 'tpl-d4.css' not in out or 'class="tpl-d4"' not in out:
        return None, "head or html tag not found"
    return out, "ok"


def text_tokens(html):
    m = find_article(html)
    s = m.group(0) if m else html
    s = re.sub(r'<script.*?</script>', ' ', s, flags=re.S)
    s = re.sub(r'<style.*?</style>', ' ', s, flags=re.S)
    s = re.sub(r'<[^>]+>', '\n', s)
    s = s.replace('&nbsp;', ' ').replace('&amp;', '&').replace('&lt;', '<').replace('&gt;', '>')
    return [t.strip() for t in s.split('\n') if t.strip()]


def hrefs(html):
    m = find_article(html)
    s = m.group(0) if m else html
    return re.findall(r'(?:href|src)="([^"]+)"', s)


def check(old, new):
    """Every original text token must still be present, in order."""
    a, b = text_tokens(old), text_tokens(new)
    i = 0
    for t in b:
        if i < len(a) and t == a[i]:
            i += 1
    missing = a[i:]
    ha, hb = hrefs(old), hrefs(new)
    lost_links = [h for h in ha if h not in hb]
    return missing, lost_links


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--batch", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    root = os.path.abspath(a.site)
    here = os.path.dirname(os.path.abspath(__file__))
    listing = os.path.join(here, "batches", a.batch + ".txt")
    if not os.path.exists(listing):
        listing = os.path.join(here, a.batch + ".txt")
    paths = [l.strip() for l in open(listing, encoding="utf-8") if l.strip() and not l.startswith("#")]
    man_path = os.path.join(root, "_design", "prev", a.batch + ".json")

    if a.apply:
        os.makedirs(os.path.join(root, "assets"), exist_ok=True)
        open(os.path.join(root, "assets", "tpl-d4.css"), "w", encoding="utf-8").write(CSS)
        os.makedirs(os.path.join(root, "_design", "prev"), exist_ok=True)
        manifest, bad = [], []
        for p in paths:
            full = os.path.join(root, p)
            html = open(full, encoding="utf-8").read()
            depth = p.count("/")
            prefix = "../" * depth
            new, why = transform(html, prefix)
            if new is None:
                bad.append((p, why))
                continue
            if why == "already":
                continue
            missing, lost = check(html, new)
            if missing or lost:
                bad.append((p, "content diff: %d tokens, %d links" % (len(missing), len(lost))))
                continue
            prev = os.path.join(root, "_design", "prev", p)
            os.makedirs(os.path.dirname(prev), exist_ok=True)
            shutil.copy2(full, prev)
            open(full, "w", encoding="utf-8").write(new)
            manifest.append({"page": p, "backup": "_design/prev/" + p})
        json.dump({"batch": a.batch, "count": len(manifest), "pages": manifest},
                  open(man_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("restyled:", len(manifest))
        for p, why in bad:
            print("SKIP", p, "->", why)
        if bad:
            sys.exit(2)
    elif a.revert:
        man = json.load(open(man_path, encoding="utf-8"))
        for it in man["pages"]:
            shutil.copy2(os.path.join(root, it["backup"]), os.path.join(root, it["page"]))
        print("reverted:", len(man["pages"]))
    elif a.check:
        man = json.load(open(man_path, encoding="utf-8"))
        fails = 0
        for it in man["pages"]:
            old = open(os.path.join(root, it["backup"]), encoding="utf-8").read()
            new = open(os.path.join(root, it["page"]), encoding="utf-8").read()
            missing, lost = check(old, new)
            if missing or lost:
                fails += 1
                print("FAIL", it["page"], len(missing), len(lost))
        print("checked:", len(man["pages"]), "fails:", fails)
        if fails:
            sys.exit(2)


# re-emit every page through with_ads() so the ad units cannot be dropped by a rebuild
_orig_page_fn = transform


def transform(*a, **k):
    return with_ads(_orig_page_fn(*a, **k))


if __name__ == "__main__":
    main()
