# -*- coding: utf-8 -*-
"""Generator: reads a page's own prose numbers and renders one honest SVG figure.
No invented data: every number drawn comes from a sentence on the page, and the
sentence is quoted in the figcaption. Pages with no usable numbers are skipped."""
import re, os, sys, json, html, glob

D='٠١٢٣٤٥٦٧٨٩'
INK='#22333d'; MUT='#5c7a6e'; DK='#0f6b4f'; LT='#d7e6dd'; RED='#b3261e'
TR=str.maketrans('٠١٢٣٤٥٦٧٨٩٫٬','0123456789.,')
MULT={'مليون':1e6,'مليار':1e9,'ألف':1e3,'آلاف':1e3,'ألاف':1e3}
UNITS=['كيلومتر','كم','متر','ميل','كيلوجرام','كجم','جرام','ملغ','بيكريل','كيلووات','واط','جول','لتر','جالون','بوصة','قدم','طن','درجة','مئوية','فهرنهايت','كلفن','ثانية','دقيقة','ساعة','ساعات','يوم','سنة','ضعف','مرة','بالمية','٪','%']
UNIT_RE=r'(' + '|'.join(sorted(map(re.escape,UNITS),key=len,reverse=True)) + r')'
NUM=r'([٠-٩][٠-٩٫٬]*)'
def val(digits, word=None):
    if digits is None: return None
    s=digits.translate(TR).replace('٬','').replace(',','')
    try: v=float(s)
    except: return None
    if word: v*=MULT.get(word,1)
    return v

def esc(t):
    return t.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')

def T(x,y,s,size=13,fill=INK,anchor='start',weight='400'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" font-weight="{weight}">{s}</text>'
def R(x,y,w,h,fill,rx=4,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}"{extra}/>'
def L(x1,y1,x2,y2,stroke='#e9eef2',w=1,dash=None):
    d=f' stroke-dasharray="{dash}"' if dash else ''
    return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{w}"{d}/>'
_RNG=re.compile(r'[٠-٩٫]+[–-][٠-٩٫]+')
def figure(slug,inner,h,title,desc,caption,w=760):
    inner=_RNG.sub(lambda m:'\u2066'+m.group(0)+'\u2069',inner)
    svg=(f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" direction="rtl" aria-labelledby="{slug}T {slug}D" '
         f'style="max-width:100%;display:block;font-family:system-ui,sans-serif">'
         f'<title id="{slug}T">{title}</title><desc id="{slug}D">{desc}</desc>'
         f'<rect width="{w}" height="{h}" fill="#ffffff"/>{inner}</svg>')
    return ('<figure class="a09-fig" style="margin:22px 0;padding:16px;border:1px solid #e6e0d2;border-radius:12px;background:#fbf9f4">'
            +svg+f'<figcaption style="margin-top:12px;font-size:.9em;color:#5c5c5c">{caption}</figcaption></figure>')

def norm(txt):
    txt=re.sub(r'(?<=\d)\.(?=\d)','٫',txt)
    return txt.translate(str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩'))

def prose(t):
    b=re.sub(r'<script.*?</script>|<style.*?</style>|<nav.*?</nav>|<header.*?</header>|<footer.*?</footer>|<aside.*?</aside>','',t,flags=re.S)
    b=re.sub(r'<h1.*?</h1>','',b,flags=re.S)
    txt=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',b)))
    return txt

JUNK=('اشترك في','كل مقالات','القناة على يوتيوب','المدونة','اقرأ كذلك','آخر تحقق','شارك المقال','فيسبوك','واتساب','تليجرام','فهرس','من نحن','الخصوصية')
def sentences(txt):
    out=[]
    for s in re.split(r'(?<=[.؟!])\s',txt):
        s=s.strip()
        if any(j in s for j in JUNK): continue
        if 20<len(s)<400: out.append(s)
    return out

def short(s,n=34):
    s=s.strip()
    return s if len(s)<=n else s[:n-1]+'…'

# ---------- candidate extraction ----------
def find_ranges(sents):
    out=[]
    rx=re.compile(NUM+r'\s*[–-]\s*'+NUM+r'\s*'+UNIT_RE)
    for s in sents:
        for m in rx.finditer(s):
            a,b=val(m.group(1)),val(m.group(2))
            if a is None or b is None or b<=a: continue
            out.append(dict(lo=a,hi=b,unit=m.group(3),sent=s))
    return out

def find_pairs(sents):
    out=[]
    rx=re.compile(NUM+r'\s*(مليون|مليار|ألف|آلاف)?\s*'+UNIT_RE+r'\s*[،,]?\s*(?:يعني|أي|مقابل|بينما)\s*'+NUM+r'\s*(مليون|مليار|ألف|آلاف)?\s*'+UNIT_RE)
    for s in sents:
        for m in rx.finditer(s):
            a=val(m.group(1),m.group(2)); b=val(m.group(4),m.group(5))
            if a is None or b is None: continue
            out.append(dict(a=a,b=b,ua=m.group(3),ub=m.group(6),sent=s,
                            ta=m.group(1)+' '+(m.group(2) or '')+' '+m.group(3),
                            tb=m.group(4)+' '+(m.group(5) or '')+' '+m.group(6)))
    return out

def find_thresholds(sents):
    out=[]
    rx=re.compile(r'(أقل من|أكتر من|أكثر من|الحد الأقصى|الحد الأدنى|حدود|الحد)\s*'+NUM+r'\s*(مليون|مليار|ألف|آلاف)?\s*'+UNIT_RE)
    for s in sents:
        for m in rx.finditer(s):
            v=val(m.group(2),m.group(3))
            if v is None: continue
            out.append(dict(kind=m.group(1),v=v,unit=m.group(4),sent=s))
    return out

def find_ladder(sents):
    out=[]
    rx=re.compile(NUM+r'\s*(مليون|مليار|ألف|آلاف)?\s*(ضعف|مرة)')
    for s in sents:
        for m in rx.finditer(s):
            v=val(m.group(1),m.group(2))
            if v and v>=2: out.append(dict(v=v,sent=s))
    return out

def find_years(sents):
    out=[]
    for s in sents:
        for m in re.finditer(r'\b(١[٨٩][٠-٩]{2}|٢٠[٠-٩]{2})\b',s):
            y=int(m.group(1).translate(TR))
            if 1700<=y<=2100: out.append(dict(y=y,sent=s))
    return out

def find_pcts(sents):
    out=[]
    rx=re.compile(r'([^،.:؛]{0,44}?)\s*'+NUM+r'\s*[٪%]')
    for s in sents:
        for m in rx.finditer(s):
            v=val(m.group(2))
            if not v or not (0<v<=100): continue
            w=m.group(1).strip(' ،-«»"').split()
            out.append(dict(v=v,sent=s,lab=' '.join(w[-4:])))
    return out

# ---------- renderers ----------
def rng_bars(slug,items,title,desc,cap):
    n=len(items); h=88+n*46+40
    vmax=max(i['hi'] for i in items)
    x0,x1=70,430; k=(x1-x0)/vmax
    s=T(700,34,title,15.5,INK,'start','700')
    for t in range(0,int(vmax)+1,max(1,int(vmax/4))):
        x=x0+t*k; s+=L(x,58,x,58+n*46); s+=T(x,50,str(t).translate(str.maketrans('0123456789',D)),12,MUT,'middle')
    y=68
    for it in items:
        s+=T(700,y+19,short(it['lab'],40),13,INK)
        s+=R(x0,y,it['hi']*k,24,LT,4)+R(x0,y,it['lo']*k,24,DK,4)
        s+=T(x0+it['hi']*k+8,y+19,it['lo_txt']+'–'+it['hi_txt']+' '+it['unit'],12,MUT,'end')
        y+=46
    return figure(slug,s,h,title,desc,cap)

def pair_bars(slug,items,title,desc,cap):
    n=len(items); h=96+n*52+40
    vmax=max(max(i['a'],i['b']) for i in items)
    x0,x1=70,430; k=(x1-x0)/vmax
    s=T(700,34,title,15.5,INK,'start','700')
    y=64
    for it in items:
        s+=T(700,y+18,it['la'],12.5,INK)
        s+=R(x0,y,it['a']*k,18,DK,3)+T(x0+it['a']*k+8,y+15,it['ta'],11.5,MUT,'end')
        s+=T(700,y+42,it['lb'],12.5,INK)
        s+=R(x0,y+26,it['b']*k,18,LT,3)+T(x0+it['b']*k+8,y+41,it['tb'],11.5,MUT,'end')
        y+=52
    return figure(slug,s,h,title,desc,cap)

def threshold_gauge(slug,items,title,desc,cap):
    h=150+len(items)*62+20
    vmax=max(i['v'] for i in items)*1.6
    x0,x1=70,700; k=(x1-x0)/vmax
    s=T(700,34,title,15.5,INK,'start','700')
    y=74
    for it in items:
        s+=T(700,y-6,short(it['sent'],58),12,MUT)
        s+=R(x0,y,it['v']*k,26,LT,4)
        s+=L(x0+it['v']*k,y-4,x0+it['v']*k,y+30,RED,2,'5 4')
        s+=T(700,y+50,it['kind']+' '+it['v_txt']+' '+it['unit'],12.5,RED,'start','700')
        y+=62
    return figure(slug,s,h,title,desc,cap)

def donut(slug,items,title,desc,cap):
    import math
    cx,cy,r,sw=210,170,86,34
    C=2*math.pi*r; s=T(700,34,title,15.5,INK,'start','700')
    cols=[DK,'#c9d6cf','#e8c98a','#9fb8ad']; off=0
    for i,it in enumerate(items):
        frac=it['v']/100.0
        s+=(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{cols[i%4]}" stroke-width="{sw}" '
            f'stroke-dasharray="{frac*C} {C}" stroke-dashoffset="{-off*C}" transform="rotate(-90 {cx} {cy})"/>')
        off+=frac
    for i,it in enumerate(items):
        yy=110+i*40
        s+=R(650,yy-14,16,16,cols[i%4],3)
        s+=T(636,yy,str(round(it['v'])).translate(str.maketrans('0123456789',D))+'٪ — '+short(it.get('lab',''),26),12.5,INK,'start')
    return figure(slug,s,270,title,desc,cap)

def timeline(slug,items,title,desc,cap):
    n=len(items); h=170
    years=[i['y'] for i in items]; ymin,ymax=min(years),max(years)
    if ymax==ymin: ymax=ymin+1
    x0,x1=70,700
    s=T(700,34,title,15.5,INK,'start','700')
    s+=L(x0,100,x1,100,'#c9d6cf',3)
    for i,it in enumerate(items):
        x=x0+(x1-x0)*(it['y']-ymin)/(ymax-ymin)
        s+=f'<circle cx="{x}" cy="{100}" r="8" fill="{DK}"/>'
        up = (i%2==0)
        s+=T(x,84 if up else 84,str(it['y']).translate(str.maketrans('0123456789',D)),12.5,INK,'middle','700')
        s+=T(x,140 if up else 122,short(it['sent'],22),11,MUT,'middle')
        s+=L(x,100,x,118 if up else 112,'#c9d6cf',1)
    return figure(slug,s,h,title,desc,cap)

def ladder(slug,items,title,desc,cap):
    n=len(items); h=90+n*44+30
    s=T(700,34,title,15.5,INK,'start','700')
    y=64
    for it in items:
        s+=R(70,y,630,36,'#f2f6f3',8)
        s+=T(688,y+24,short(it['sent'],70),12.5,INK)
        y+=44
    return figure(slug,s,h,title,desc,cap)

def find_numbers(sents):
    out=[]; seen=set()
    rx=re.compile(r'(?:^|\s)([^\s]{0,40}?)\s*'+NUM+r'\s*(مليون|مليار|ألف|آلاف)?\s*'+UNIT_RE)
    for s in sents:
        for m in rx.finditer(s):
            v=val(m.group(2),m.group(3))
            if v is None: continue
            key=(round(v,3),m.group(4))
            if key in seen: continue
            seen.add(key)
            ph=m.group(1).strip(' ،,:؛-«»"').split('،')[-1].strip()
            words=ph.split()
            ph=' '.join(words[-6:]) if words else ''
            if len(re.findall(r'[\u0600-\u06FF]',ph))<2: ph=''
            out.append(dict(v=v,unit=m.group(4),phrase=ph,sent=s,
                            txt=m.group(2)+((' '+m.group(3)) if m.group(3) else '')+' '+m.group(4)))
    return out

def panel(slug,items,title,desc,cap):
    n=len(items); rows=(n+1)//2; h=80+rows*104+16
    s=T(700,34,title,15.5,INK,'start','700')
    for i,it in enumerate(items):
        col=i%2; row=i//2
        x=700-col*330; y=60+row*104
        s+=R(x-300,y,300,92,'#f2f6f3',10)
        s+=T(x-16,y+40,it['txt'],22,DK,'start','700')
        if len(it['phrase'].split())>=2:
            s+=T(x-16,y+66,short(it['phrase'],44),11.5,MUT)
    return figure(slug,s,h,title,desc,cap)


# ---------- lesson map (from the page's own headings) ----------
BOILER={'ملخص الدرس','مذكرة المراجعة','مذكرة ليلة الامتحان','الوحدات والدروس','فهرس','المصادر','شارك المقال','اقرأ كذلك','التعليقات','ذات صلة'}
def find_headings(t):
    out=[]
    for m in re.finditer(r'<h([123])[^>]*>(.*?)</h\1>',t,re.S):
        lvl=int(m.group(1))
        txt=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>','',m.group(2)))).strip()
        if not txt or len(txt)<3: continue
        txt=re.sub(r'^\s*[٠-٩0-9]{1,3}\s*[-–.)]?\s*','',txt).strip()
        if txt in BOILER: continue
        txt=re.sub(r'^\s*[٠-٩0-9]{1,3}\s*[-–.)]?\s*','',txt).strip()
        if not txt: continue
        out.append((lvl,txt))
    return out

def lessonmap(slug,heads,title):
    h2=[h for h in heads if h[0]==2]
    nodes=h2 if len(h2)>=3 else h2+[h for h in heads if h[0]==3]
    if len(nodes)<3: return None
    nodes=nodes[:6]
    kids={}
    for i,(lvl,txt) in enumerate(heads):
        if lvl==3:
            # attach to the previous h2
            for j in range(i-1,-1,-1):
                if heads[j][0]==2: kids.setdefault(heads[j][1],[]).append(txt); break
    H=64
    for lvl,txt in nodes:
        H+=48+ (26*min(2,len(kids.get(txt,[]))))
    s=T(700,34,'خريطة الدرس: الأقسام اللي الصفحة دي بتغطيها',15.5,INK,'start','700')
    y=64
    s+=L(672,64,672,y+ (len(nodes)*48)-10,'#c9d6cf',2)
    for i,(lvl,txt) in enumerate(nodes,1):
        s+=f'<circle cx="672" cy="{y+14}" r="13" fill="{DK}"/>'
        s+=T(672,y+19,str(i).translate(str.maketrans('0123456789',D)),13,'#ffffff','middle','700')
        s+=T(648,y+19,short(txt,44),14,INK,'start','700')
        y+=40
        for k in kids.get(txt,[])[:2]:
            s+=L(600,y-4,616,y-4,'#c9d6cf',2)
            s+=T(590,y+2,short(k,40),11.5,MUT,'start')
            y+=26
        y+=8
    return figure(slug,s,H+16,'خريطة أقسام الدرس',
        'عقد مرقّمة بعدد أقسام الصفحة وترتيبها، وكل عقدة عنوانها من عنوان القسم في الصفحة نفسها.',
        'خريطة أقسام الصفحة زي ما هي مكتوبة فيها بالترتيب — العناوين مأخوذة من عناوين الأقسام نفسها، مفيش عنوان مضاف.')


# ---------- lesson rules (the page's own list under its explanation section) ----------
def article_slice(t):
    i=t.find('<h1'); i=0 if i<0 else i
    j=len(t)
    for mk in ['<footer','id="comments"','class="related','class="share']:
        k=t.find(mk,i)
        if k>0: j=min(j,k)
    return t[i:j]

def clean(x):
    x=re.sub(r'<[^>]+>',' ',x)
    return re.sub(r'\s+',' ',html.unescape(x)).strip()

def find_rule_list(t):
    body=article_slice(t)
    best=None
    for m in re.finditer(r'<(ul|ol)[^>]*>(.*?)</\1>',body,re.S):
        items=re.findall(r'<li[^>]*>(.*?)</li>',m.group(2),re.S)
        txts=[clean(i) for i in items]
        txts=[x for x in txts if 18<=len(x)<=150]
        links=sum(1 for i in items if '<a ' in i)
        if len(txts)<3 or links>len(items)/2: continue
        # prefer the list that sits after the first h2 (the explanation section)
        pos=m.start()
        score=len(txts)*100+pos//1000
        if not best or score>best[0]:
            best=(score,txts,pos,m.start())
    return best

def lessonrules(slug,t):
    r=find_rule_list(t)
    if not r: return None
    _,items,pos,_=r
    items=items[:5]
    # Arabic-only: a Latin list inside an RTL frame gets clipped and mangled
    joined=' '.join(items)
    lat=sum(1 for ch in joined if 'a'<=ch.lower()<='z')
    ltr = lat>max(20,len(joined)*0.35)   # Latin items: render LTR inside the RTL card
    # definition: last paragraph before the list inside the article
    body=article_slice(t)
    pre=body[:pos]
    ps=[clean(x) for x in re.findall(r'<p[^>]*>(.*?)</p>',pre,re.S)]
    ps=[x for x in ps if 40<=len(x)<=260]
    DEF=('هو ','هي ','يعني','تعريف','يُعرف','تعرف بأنها','=')
    BAD=('الإجابة الصحيحة','الحل الصحيح','الجواب الصح','الإجابة هي')
    cand=[x for x in ps[-4:] if any(k in x for k in DEF) and not any(b in x for b in BAD)]
    defi=cand[-1] if cand else ''
    H=110+len(items)*46+(70 if defi else 0)
    isq=sum(1 for it in items if it.strip().endswith('؟'))>=max(2,len(items)-1)
    hd='الأسئلة اللي الصفحة بتجاوب عليها' if isq else 'قواعد الدرس زي ما الصفحة بتقولها'
    s=T(700,34,hd,15.5,INK,'start','700')
    y=60
    if defi:
        l1=defi[:78]; rest=defi[78:]
        l2=rest[:78]+('…' if len(rest)>78 else '')
        s+=R(60,y,640,62,'#f2f6f3',10)
        s+=T(688,y+26,l1,12.5,INK)
        if l2.strip(): s+=T(688,y+46,l2,12.5,INK)
        y+=78
    D2='direction="ltr" unicode-bidi="embed"' if ltr else ''
    for i,it in enumerate(items,1):
        s+=f'<circle cx="672" cy="{y+14}" r="13" fill="{DK}"/>'
        s+=T(672,y+19,str(i).translate(str.maketrans('0123456789',D)),13,'#ffffff','middle','700')
        if ltr:
            s+=f'<text x="648" y="{y+19}" font-size="13" fill="{INK}" text-anchor="end" {D2}>{esc(short(it,58))}</text>'
            if len(it)>58:
                s+=f'<text x="648" y="{y+38}" font-size="12" fill="{MUT}" text-anchor="end" {D2}>{esc(short(it[58:],58))}</text>'
        else:
            s+=T(648,y+19,short(it,62),13,INK,'start')
            if len(it)>62:
                s+=T(648,y+38,short(it[62:],62),12,MUT,'start')
        y+=46
    if isq:
        return figure(slug,s,H,'أسئلة الدرس من قسم الشرح',
            'الأسئلة اللي الصفحة بتجاوب عليها، زي ما هي مكتوبة في قائمتها.',
            'الأسئلة مأخوذة حرفيًا من قائمة الصفحة نفسها — مفيش سؤال مضاف ولا صياغة من عندنا.')
    return figure(slug,s,H,'قواعد الدرس من قسم الشرح',
        'بطاقة تعريف مختصرة، وتحتها القواعد المرقّمة زي ما هي مكتوبة في قائمة الصفحة نفسها.',
        'الجملة اللي فوق مأخوذة حرفيًا من قسم الشرح في الصفحة، وتحتها القواعد المرقّمة زي ما هي مكتوبة في قائمتها — مفيش صياغة من عندنا ولا قاعدة مضافة.')

# ---------- choose + build ----------
def build(slug,txt,raw=None):
    sents=sentences(txt)
    pcts=find_pcts(sents)
    if False:  # donut disabled: labels came out as fragments
        return 'donut', donut(slug,pcts,'النسب زي ما هي في الصفحة',
            'دايرة بتوزيع النسب المذكورة في الصفحة: '+' · '.join(str(round(p['v']))+'٪' for p in pcts),
            'كل نسبة هنا مذكورة في نص الصفحة: '+short(pcts[0]['sent'],110))
    rngs=find_ranges(sents)
    if False:  # ranges disabled: scale blew up on mixed magnitudes
        items=[]
        for r in rngs[:6]:
            items.append(dict(lo=r['lo'],hi=r['hi'],unit=r['unit'],
                lo_txt=str(int(r['lo'])).translate(str.maketrans('0123456789',D)),
                hi_txt=str(int(r['hi'])).translate(str.maketrans('0123456789',D)),
                lab=r['sent']))
        return 'ranges', rng_bars(slug,items,'المدى اللي بتذكره الصفحة لكل حالة',
            'أشرطة مدى: الشريط الغامق من البداية لأقل رقم، والفاتح لحد أعلى رقم، لكل حالة ذكرتها الصفحة.',
            'الأرقام من الجمل دي في الصفحة: '+short(rngs[0]['sent'],120))
    th=find_thresholds(sents)
    if False:  # threshold disabled: fired on non-numeric matches
        items=[dict(kind=t['kind'],v=t['v'],unit=t['unit'],sent=t['sent'],
            v_txt=str(int(t['v']) if t['v']>=1 else t['v']).translate(str.maketrans('0123456789',D))) for t in th[:4]]
        return 'threshold', threshold_gauge(slug,items,'الحدود اللي الصفحة بتقولها',
            'لكل حد: شريط للقيمة وخط أحمر متقطع عند الرقم اللي الصفحة بتذكره.',
            'الحدود من الجمل دي في الصفحة: '+short(th[0]['sent'],120))
    pairs=find_pairs(sents)
    if False:  # pairs disabled: same quantity in two units is not a comparison
        items=[dict(a=p['a'],b=p['b'],ta=short(p['ta'],18),tb=short(p['tb'],18),
            la='الرقم الأول',lb='الرقم التاني') for p in pairs[:4]]
        return 'pairs', pair_bars(slug,items,'رقمين من نفس الجملة — الفرق بينهم',
            'لكل جملة فيها رقمين: شريطين، واحد لكل رقم، بنفس مقياس الرسم.',
            'الرقمين من الجملة دي في الصفحة: '+short(pairs[0]['sent'],130))
    yrs=[]; _seen=[]  # timeline disabled: years are too noisy in prose
    for y in find_years(sents):
        if any(abs(y['y']-z)<=2 for z in _seen): continue
        _seen.append(y['y']); yrs.append(y)
    ysent=len(set(y['sent'] for y in yrs))

    nums=[n for n in find_numbers(sents) if n['phrase']]
    if len(nums)>=3:
        return 'panel', panel(slug,nums[:6],'الأرقام اللي الصفحة بتبني عليها',
            'بطاقات: كل بطاقة فيها رقم من نص الصفحة، والوحدة، وأول كلمات الجملة اللي جابت الرقم.',
            'كل رقم هنا مذكور في نص الصفحة بنفس وحدته. أول جملة اتاخد منها: '+short(nums[0]['sent'],110))
    if raw:
        lr=lessonrules(slug,raw)
        if lr: return 'lessonrules', lr
    if False:  # lessonmap disabled
        heads=find_headings(raw)
        if len(heads)>=3:
            lm=lessonmap(slug,heads,txt)
            if lm: return 'lessonmap', lm
    return None,None

def inbody(t):
    if 'a09-fig' in t: return True          # our own figure, already inserted
    for m in re.findall(r'<figure.*?</figure>',t,re.S):
        if '<svg' in m or '<img' in m: return True
    return False

MARKERS=['<h2>المصادر</h2>','<div class="srcs"','<footer','</main>','</article>']
def run(d,apply=False,limit=None):
    rep=[]
    pages=[p for p in sorted(glob.glob(os.path.join(d,'**','*.html'),recursive=True))
           if not re.match(r'^(index|index-all|all|archive|about|contact|privacy|disclaimer|terms|404|videos)\.html$',os.path.basename(p))]
    for p in pages:
        t=open(p,encoding='utf-8').read()
        slug=os.path.basename(p)[:-5]
        if inbody(t): rep.append((slug,'skip','already has an in-body figure')); continue
        txt=norm(prose(t))
        if len(txt.split())<120: rep.append((slug,'skip','too little text (redirect or stub)')); continue
        has_num=bool(re.search(r'[٠-٩]',txt))
        kind,fig=build(slug,txt,t)
        if fig and kind=='panel' and not has_num:
            kind,fig=None,None
        if not fig: rep.append((slug,'skip','numbers found but no unambiguous pattern')); continue
        if apply:
            for m in MARKERS:
                i=t.find(m)
                if i>0: break
            if i<=0: rep.append((slug,'skip','no insertion marker')); continue
            open(p,'w',encoding='utf-8').write(t[:i]+fig+'\n'+t[i:])
        rep.append((slug,kind,'written'))
        if limit and len([r for r in rep if r[1] not in ('skip',)])>=limit: break
    return rep

if __name__=='__main__':
    d=sys.argv[1]; apply='--apply' in sys.argv
    rep=run(d,apply)
    from collections import Counter
    c=Counter(r[1] for r in rep)
    print(json.dumps(dict(total=len(rep),by_kind=dict(c)),ensure_ascii=False))
    for r in rep: print('\t'.join(r))
