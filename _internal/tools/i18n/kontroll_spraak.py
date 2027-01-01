#!/usr/bin/env python3
"""Kontroll av språksidene: alle språk x alle sider (runde rSpraak). Uavhengig av byggeskriptet: tekstene leses ved å
kjøre js/i18n.js i Node (som validate.js), HTML-en med html.parser.

    python -X utf8 _internal/tools/i18n/kontroll_spraak.py [--rot <mappe>] [--vis-rest] [--lenker <fil med URL-er>]

Sjekker: lang og dir, title og beskrivelse, canonical, hreflang-par (begge veier), data-i18n = i18n.js, rå nøkler,
engelsk rest (tekst og attributter lik den engelske siden), interne lenker og ankre, butikklenker per land, strukturerte
data, forbudte ord, sitemap, llms.txt, videresendingene og hostingfilene. Exit 1 ved feil.
"""
import html
import json
import pathlib
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

args = sys.argv[1:]
ROT = pathlib.Path(args[args.index('--rot') + 1] if '--rot' in args else pathlib.Path(__file__).resolve().parents[3])
VIS_REST = '--vis-rest' in args
LENKEFIL = args[args.index('--lenker') + 1] if '--lenker' in args else None
DOMENE = 'https://fodmapp.com'
SIDER = ['index.html', 'manual.html', 'about.html', 'delete.html', 'privacypolicy.html', 'termsandconditions.html']
VOID = {'area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'source', 'track', 'wbr', 'path', 'circle', 'rect', 'line'}

# Lik engelsk med vilje: navn og ord som er like på språket. Hver linje er en vurdering, ikke et unntak for hele språket.
LIK_OK_ALLE = {
    # merkenavn, firma, adresse, personer og enheter i anmeldelsene
    'FODMAPP', 'FODMAP', 'FODMAPP logo', 'Instagram', 'FODMAPP Plus', '⭐ FODMAPP Plus', 'App Store', 'Google Play', 'iOS', 'Android',
    'iOS & Android', 'AI', 'AI · 24/7', 'OpenStreetMap', 'OpenStreetMap / Overpass', 'Open Food Facts', '© 2026 FODMAPP · Telemark Software Solutions AS',
    'Telemark Software Solutions AS', 'post@fodmapp.com', 'www.fodmapp.com', 'www.datatilsynet.no', 'Østli 15, 3718 Skien', 'Gemini', 'Claude',
    'Anthropic', 'Google', 'Google Firebase', 'Google Maps', 'Google (Google Cloud Vertex AI)', 'RevenueCat', 'Resend', 'Christoffer S.', 'Gouled Y.',
    'Karnekj', 'uskeivys', 'Meddern', 'chrbo86', 'Sannegilsen', 'Terje7755', 'Samsung Galaxy S24', 'Motorola moto e13',
    # språknavnene (velgeren og marqueen viser hvert språk på eget språk)
    'Norsk', 'Lietuvių', 'English',
    # ord som er like på språket (vurdert ett og ett; alle har en oversettelse i i18n.js som tilfeldigvis er lik)
    'FAQ', '✦ FAQ', 'Pause', 'Video', 'Menu', 'Tips', '✦ Tips', 'Demo', '▶ Demo', 'Logging', '📝 Logging', 'Filters', '🎛️ Filters', 'Contact', '✉ Contact',
    'Barcode', 'Scan', 'Animation', 'Download', 'Feedback', '17. Force majeure', '17. Contact', 'Manual', 'Legal', 'Pages', 'Name', 'EU', 'Marketing.',
    'Version 2.1', 'Version 2.2', 'Version 2.3', 'Version 2.4', 'Website:', 'Email:', 'Email', 'd) Images', 'AI Chat', '💬 AI Chat', 'E-mail', 'Broccoli',
    'Vibration', 'Home',   # manualen 28. des 2026: Vibration (da, de, fr, sv), Home er fanens navn i appen (it, nl)
}

# Språk -> (App Store-land, Google Play-land). Egen tabell, uavhengig av byggeskriptet.
BUTIKKLAND = {'en': ('us', ''), 'nb': ('no', 'NO'), 'da': ('dk', 'DK'), 'sv': ('se', 'SE'), 'fi': ('fi', 'FI'), 'de': ('de', 'DE'), 'fr': ('fr', 'FR'), 'es': ('es', 'ES'),
              'it': ('it', 'IT'), 'pt': ('pt', 'PT'), 'nl': ('nl', 'NL'), 'pl': ('pl', 'PL'), 'ru': ('ru', 'RU'), 'tr': ('tr', 'TR'), 'ja': ('jp', 'JP'), 'ko': ('kr', 'KR'),
              'zh-Hans': ('cn', 'CN'), 'zh-Hant': ('tw', 'TW'), 'hi': ('in', 'IN'), 'id': ('id', 'ID'), 'lt': ('lt', 'LT'), 'th': ('th', 'TH'), 'ar': ('sa', 'SA')}

DATO = re.compile(r'\d{1,2} [A-Za-z]+ \d{4} ?·?')   # f.eks. id: «20 November 2026» er likt i engelsk

feil = []
rest = {}


def F(s):
    feil.append(s)


def last_t():
    js = r"""
const fs=require('fs');const src=fs.readFileSync(process.argv[1],'utf8');
const {T,LANGS}=new Function('localStorage','document',src.replace(/^const /gm,'var ')+'\nreturn {T,LANGS}')(
 {getItem:()=>null,setItem(){}},{documentElement:{},querySelectorAll:()=>[],getElementById:()=>null,createElement:()=>({})});
process.stdout.write(JSON.stringify({T,LANGS}));"""
    r = subprocess.run(['node', '-e', js, str(ROT / 'js' / 'i18n.js')], capture_output=True, encoding='utf-8')
    if r.returncode:
        raise SystemExit(r.stderr)
    d = json.loads(r.stdout)
    return d['T'], d['LANGS']


T, LANGS = last_t()
KODER = [l['code'] for l in LANGS]
SPRAAKNAVN = {l['name'] for l in LANGS}
NOKLER = {k for b in T.values() for k in b}


def mappe(k):
    return '' if k == 'en' else 'no/' if k == 'nb' else k.lower() + '/'


def fil(k, s):
    return mappe(k) + s


def url(k, s):
    return f"{DOMENE}/{mappe(k)}{'' if s == 'index.html' else s}"


class Side(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack, self.i18n, self.tekster, self.attrs, self.lenker, self.ider = [], [], [], [], [], set()
        self.meta, self.canon, self.alt, self.html_attrs, self.tittel, self.ld = {}, [], [], {}, '', []
        self.i_stil = 0
        self.i_tittel = False
        self.i_ld = False
        self.i_noscript = 0
        self.h1 = 0

    def handle_starttag(self, tag, a):
        d = dict(a)
        if tag == 'html':
            self.html_attrs = d
        if tag == 'title':
            self.i_tittel = True
        if tag in ('script', 'style'):
            self.i_stil += 1
            self.i_ld = d.get('type') == 'application/ld+json'
            if d.get('src'):
                self.lenker.append(d['src'])
        if tag == 'noscript':
            self.i_noscript += 1
        if tag == 'h1':
            self.h1 += 1
        if d.get('id'):
            self.ider.add(d['id'])
        if d.get('name') and tag == 'a':
            self.ider.add(d['name'])
        if tag == 'meta':
            n = d.get('name') or d.get('property')
            if n:
                self.meta[n] = d.get('content', '')
        if tag == 'link':
            if d.get('rel') == 'canonical':
                self.canon.append(d.get('href'))
            if d.get('rel') == 'alternate' and d.get('hreflang'):
                self.alt.append((d['hreflang'], d.get('href')))
            if d.get('rel') in ('icon', 'stylesheet') and d.get('href'):
                self.lenker.append(d['href'])
        for n in ('href', 'src', 'data-src', 'poster'):
            if d.get(n) and tag != 'link' and tag != 'script':
                self.lenker.append(d[n])
        if d.get('srcset'):
            self.lenker += [x.strip().split(' ')[0] for x in d['srcset'].split(',')]
        # rInsta: et element merket lang="en" er engelsk med vilje (overskriften som står på Instagram-bildet)
        for n in ('alt', 'title', 'aria-label', 'placeholder'):
            if d.get(n) and d.get('lang') != 'en':
                self.attrs.append((n, d[n]))
        if tag not in VOID:
            e = {'tag': tag, 'k': d.get('data-i18n'), 'tekst': []}
            self.stack.append(e)
            if d.get('data-i18n'):
                self.i18n.append(e)

    def handle_startendtag(self, tag, a):
        self.handle_starttag(tag, a)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == 'title':
            self.i_tittel = False
        if tag in ('script', 'style'):
            self.i_stil -= 1
            self.i_ld = False
        if tag == 'noscript':
            self.i_noscript -= 1
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]['tag'] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self.i_tittel:
            self.tittel += data
        if self.i_ld:
            self.ld.append(data)
        if self.i_stil or self.i_noscript:
            return
        for e in self.stack:
            if e['k']:
                e['tekst'].append(data)
        s = data.strip()
        if s:
            self.tekster.append(re.sub(r'\s+', ' ', s))


def les(rel):
    p = ROT / rel
    if not p.exists():
        F(f'{rel}: finnes ikke')
        return None
    return p.read_bytes().decode('utf-8')


def parse(rel):
    s = les(rel)
    if s is None:
        return None
    a = Side()
    a.feed(s)
    a.raa = s
    return a


def ren(v):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', v))).strip()


SIDEDATA = {}
for k in KODER:
    for s in SIDER:
        SIDEDATA[(k, s)] = parse(fil(k, s))
if feil:
    print('\n'.join(feil[:30]))
    print(f'FEIL: {len(feil)} sider mangler')
    sys.exit(1)

tell = dict(sider=0, tekster=0, lenker=0, hreflang=0, i18n=0)
FORVENTET_ALT = sorted([(k, None) for k in KODER] + [('x-default', None)])


def lenke_mal(rel_side, href):
    """Oversetter en lenke til fil + anker slik GitHub Pages ville funnet den. None = ekstern, tom eller spesiell."""
    if not href or href.startswith(('http://', 'https://', 'mailto:', 'tel:', 'data:', 'javascript:', '//')):
        return None
    h, _, anker = href.partition('#')
    h = h.partition('?')[0]
    base = pathlib.PurePosixPath(rel_side).parent
    if h == '':
        return rel_side, anker
    if h.startswith('/'):
        rel = h.lstrip('/')
    else:
        d = []
        for b in (base / h).parts:
            if b == '..':
                if not d:
                    return ('UTENFOR:' + href, '')
                d.pop()
            elif b != '.':
                d.append(b)
        rel = '/'.join(d)
    if rel == '' or (ROT / rel).is_dir():
        rel = (rel + '/index.html').lstrip('/')
    elif not (ROT / rel).exists() and (ROT / (rel + '.html')).exists():
        rel += '.html'
    return rel, anker


for (k, s), a in SIDEDATA.items():
    rel = fil(k, s)
    tell['sider'] += 1
    # lang, dir
    if a.html_attrs.get('lang') != k:
        F(f'{rel}: lang={a.html_attrs.get("lang")}')
    if a.html_attrs.get('dir') != ('rtl' if k == 'ar' else 'ltr'):
        F(f'{rel}: dir={a.html_attrs.get("dir")}')
    # tittel, meta
    en = SIDEDATA[('en', s)]
    if not a.tittel.strip():
        F(f'{rel}: tom tittel')
    if not a.meta.get('description'):
        F(f'{rel}: mangler beskrivelse')
    if k != 'en' and a.tittel == en.tittel:
        F(f'{rel}: tittelen er engelsk')
    if k != 'en' and a.meta.get('description') == en.meta.get('description'):
        F(f'{rel}: beskrivelsen er engelsk')
    if k != 'en' and 'keywords' in a.meta:
        F(f'{rel}: engelske keywords')
    for n in ('og:title', 'og:description', 'twitter:title', 'twitter:description'):
        if k != 'en' and n in a.meta and a.meta[n] == en.meta.get(n):
            F(f'{rel}: {n} er engelsk')
    if a.h1 < 1:
        F(f'{rel}: ingen h1')
    # canonical
    if a.canon != [url(k, s)]:
        F(f'{rel}: canonical {a.canon}')
    if 'og:url' in a.meta and k != 'en' and a.meta['og:url'] != url(k, s):
        F(f'{rel}: og:url {a.meta["og:url"]}')
    # hreflang
    alt = dict(a.alt)
    if len(a.alt) != len(KODER) + 1 or len(alt) != len(KODER) + 1:
        F(f'{rel}: {len(a.alt)} hreflang')
    if alt.get('x-default') != url('en', s):
        F(f'{rel}: x-default {alt.get("x-default")}')
    for m in KODER:
        tell['hreflang'] += 1
        if alt.get(m) != url(m, s):
            F(f'{rel}: hreflang {m} = {alt.get(m)}')
        # Paret: søsteren må peke tilbake hit.
        if dict(SIDEDATA[(m, s)].alt).get(k) != url(k, s):
            F(f'{fil(m, s)}: peker ikke tilbake til {k}')
    # data-i18n = i18n.js, nøyaktig tekst
    for e in a.i18n:
        tell['i18n'] += 1
        v = T[k].get(e['k'])
        got = re.sub(r'\s+', ' ', ''.join(e['tekst'])).strip()
        if v:
            if got != ren(v):
                F(f'{rel}: {e["k"]} avviker fra i18n.js: «{got[:60]}» / «{ren(v)[:60]}»')
        elif k != 'en':
            F(f'{rel}: {e["k"]} mangler i i18n.js')
    # rå nøkler, plassholdere
    for t in a.tekster + [v for _, v in a.attrs]:
        tell['tekster'] += 1
        if t in NOKLER or re.fullmatch(r'(undefined|null|NaN)', t) or '{{' in t:
            F(f'{rel}: rå tekst «{t[:50]}»')
    # engelsk rest
    if k != 'en':
        ent = set(en.tekster) | {v for _, v in en.attrs}
        for t in a.tekster + [v for _, v in a.attrs]:
            if t in ent and re.search(r'[A-Za-z]{2}', t) and t not in LIK_OK_ALLE and t not in SPRAAKNAVN and not DATO.fullmatch(t):
                rest.setdefault(t, set()).add(f'{k}/{s}')
    # forbudte ord (ikke i juridiske sider, der Monash heller ikke skal stå)
    tekst = ' '.join(a.tekster) + ' ' + a.tittel + ' ' + a.meta.get('description', '')
    if re.search(r'monash', tekst, re.I):
        F(f'{rel}: Monash')
    if k == 'nb' and ('lav-FODMAP' in tekst or 'Lav-FODMAP' in tekst):
        F(f'{rel}: lav-FODMAP')
    if 'i18n.js' in a.raa.replace('data-i18n', '') and 'js/i18n.js' in ' '.join(a.lenker):
        F(f'{rel}: laster fortsatt i18n.js')
    # lenker
    for h in a.lenker:
        m = lenke_mal(rel, h)
        if m is None or h.endswith('videos/demo-ny.mp4'):   # valgfri video: bryteren vises bare hvis fila finnes
            continue
        tell['lenker'] += 1
        mal, anker = m
        if mal.startswith('UTENFOR:') or not (ROT / mal).exists():
            F(f'{rel}: død lenke {h}')
        elif anker and mal.endswith('.html'):
            mk = next(((x, y) for (x, y) in SIDEDATA if fil(x, y) == mal), None)
            if mk and anker not in SIDEDATA[mk].ider:
                F(f'{rel}: anker {h} finnes ikke')
    # lenker mellom språk: språkvelgeren skal ha alle språk, med riktig sti for denne siden
    for m in KODER:
        if not re.search(rf'<a class="lang-option[^"]*" href="[^"]*" hreflang="{m}" lang="{m}" data-kode="{m}">', a.raa):
            F(f'{rel}: språkvelgeren mangler {m}')
    if not re.search(rf'<a class="lang-option active" [^>]*data-kode="{k}">', a.raa):
        F(f'{rel}: velgeren viser ikke {k} som aktiv')
    for href, m in re.findall(r'<a class="lang-option[^"]*" href="([^"]*)" hreflang="[^"]*" lang="[^"]*" data-kode="([^"]*)">', a.raa):
        mal = lenke_mal(rel, href)
        if not mal or mal[0] != fil(m, s):
            F(f'{rel}: velgeren peker {m} til {href} ({mal})')
    # butikklenker
    apple = re.findall(r'href="(https://apps\.apple\.com/[^"]+)"', a.raa)
    play = [html.unescape(x) for x in re.findall(r'href="(https://play\.google\.com/[^"]+)"', a.raa)]
    cc, gl = BUTIKKLAND[k]
    for x in apple:
        if not x.startswith(f'https://apps.apple.com/{cc}/') or 'id6761849984' not in x:
            F(f'{rel}: App Store-lenken peker til feil land: {x}')
    for x in play:
        if (gl and f'&gl={gl}' not in x) or 'id=com.telemarksoftwaresolutions.fodmapp' not in x:
            F(f'{rel}: Play-lenken peker til feil land: {x}')
    if s in ('index.html', 'manual.html', 'about.html') and (not apple or not play):
        F(f'{rel}: mangler butikklenker')
    # strukturerte data
    if s == 'index.html':
        try:
            ld = json.loads(''.join(a.ld))
        except Exception as e:
            F(f'{rel}: strukturerte data er ugyldige: {e}')
            ld = {}
        if ld.get('@type') != 'SoftwareApplication' or ld.get('name') != 'FODMAPP' or ld.get('url') != url(k, s):
            F(f'{rel}: strukturerte data {ld.get("@type")} {ld.get("url")}')
        for n in ('aggregateRating', 'review', 'offers', 'award'):
            if n in ld:
                F(f'{rel}: strukturerte data har {n}')
        if k != 'en' and ld.get('description') == json.loads(''.join(SIDEDATA[('en', s)].ld)).get('description'):
            F(f'{rel}: strukturerte data er engelske')
    elif a.ld:
        F(f'{rel}: uventede strukturerte data')

for t, h in sorted(rest.items(), key=lambda x: -len(x[1])):
    F(f'engelsk rest ({len(h)} sider, f.eks. {sorted(h)[0]}): «{t[:90]}»')

# Sitemap
sm = les('sitemap.xml') or ''
try:
    ET.fromstring(sm)
except ET.ParseError as e:
    F(f'sitemap: ugyldig XML: {e}')
loc = re.findall(r'<loc>([^<]+)</loc>', sm)
forv = {url(k, s) for k in KODER for s in SIDER}
if set(loc) != forv or len(loc) != len(forv):
    F(f'sitemap: {len(loc)} adresser, ventet {len(forv)}')
if '?lang=' in sm:
    F('sitemap: ?lang= står igjen')
if sm.count('xhtml:link') != len(loc) * (len(KODER) + 1):
    F(f'sitemap: {sm.count("xhtml:link")} xhtml:link')
if 'Sitemap: https://fodmapp.com/sitemap.xml' not in (les('robots.txt') or ''):
    F('robots.txt mangler sitemap')
if not re.search(r'^Allow: /\s*$', les('robots.txt') or '', re.M) or re.search(r'^Disallow: /', les('robots.txt') or '', re.M):
    F('robots.txt stenger noe')

# llms.txt
lm = les('llms.txt') or ''
for u in re.findall(r'https://fodmapp\.com/[^\s)]*', lm):
    m = lenke_mal('x.html', u[len(DOMENE):])
    if m and not (ROT / m[0]).exists():
        F(f'llms.txt: død lenke {u}')
if re.search(r'monash|trigger|rating|review|cure|treat', lm, re.I):
    F('llms.txt: ord som ikke hører hjemme der')

# Videresendinger, 404, hosting
for s in SIDER:
    for d, m in (('en', ''), ('nb', 'no/')):
        x = les(f'{d}/{s}') or ''
        f = '' if s == 'index.html' else s
        if f'href="{DOMENE}/{m}{f}"' not in x or 'noindex' not in x or 'http-equiv="refresh"' not in x:
            F(f'{d}/{s}: videresendingen er feil')
if 'noindex' not in (les('404.html') or ''):
    F('404.html mangler noindex')
if (ROT / '.nojekyll').exists():
    F('.nojekyll finnes: _internal blir synlig')
if (les('CNAME') or '').strip() != 'fodmapp.com':
    F('CNAME er endret')
if '_internal' not in (les('_config.yml') or ''):
    F('_config.yml utelater ikke _internal')
for navn in ('js/i18n.js', 'js/spraak.js'):
    les(navn)
for k in KODER:
    for s_ in SIDER:
        if 'videos/demo.mp4' in (les(fil(k, s_)) or ''):
            F(f'{fil(k, s_)}: peker på den slettede videoen videos/demo.mp4')
        if 'EAT WITHOUT' in (les(fil(k, s_)) or ''):
            F(f'{fil(k, s_)}: det gamle videoslagordet står i kildekoden')
        # Play viste ingen vurdering 3. nov 2026. Vurderingen på forsiden er App Store Norge (web_f210_rev_snitt), sjekket mot iTunes lookup.
        if re.search(r'proof-pill[^\n]*Google Play|5[.,]0[^\n]{0,30}Google Play', les(fil(k, s_)) or ''):
            F(f'{fil(k, s_)}: vurdering oppgitt for Google Play')
for v in sorted((ROT / 'videos').glob('demo*.mp4')) if (ROT / 'videos').is_dir() else []:
    if v.name != 'demo-ny.mp4':
        F(f'videos/{v.name}: den gamle videoen skal ikke publiseres (slettet 3. nov 2026)')
# Automatisk språkvalg er av: ingen side skal lese nettleserspråk eller user-agent (ser ut som cloaking, jf. bygg_spraak.py).
if 'AUTO_SPRAAK = False' in (les('_internal/tools/i18n/bygg_spraak.py') or ''):
    for k in KODER:
        for s in SIDER:
            if re.search(r'navigator\.(languages?|userAgent)', les(fil(k, s)) or ''):
                F(f'{fil(k, s)}: leser nettleserspråk eller user-agent, men AUTO_SPRAAK er av')

# rNett212 (5. nov 2026): vakter for F38, F39, F42 og F43 i code review 2.1.2 (dsl/REVIEW_2-1-2_FUNN.md).
# F43: de gamle reklamebildene («AVOID», «Eat without fear») er slettet og skal ikke tilbake, heller ikke som lenke.
for navn in ('images/screenshot.jpg', 'images/app-mockup.png'):
    if (ROT / navn).exists():
        F(f'{navn}: det gamle reklamebildet skal ikke publiseres (slettet i rNett212)')
    for k in KODER:
        for s_ in SIDER:
            if navn in (les(fil(k, s_)) or ''):
                F(f'{fil(k, s_)}: viser til {navn}')
# F42: et språk uten egen mappe med skjermbilder viser de engelske (ikke de norske), og den engelske forsiden har
# engelsk bildetekst til delingsbildet.
for k in KODER:
    egen = k != 'en' and (ROT / 'images' / 'app' / k).is_dir() and k in [d.name for d in (ROT / 'images' / 'app').iterdir()]
    brukt = set(re.findall(r'images/app/([A-Za-z-]+)/', les(fil(k, 'index.html')) or ''))
    if brukt != ({k} if egen else {'en'}):
        F(f'{fil(k, "index.html")}: skjermbildene kommer fra {sorted(brukt)}, ventet {[k] if egen else ["en"]}')
# Hver forside deler bildet på sitt eget språk (og:image, twitter:image og JSON-LD)
for k_ in KODER:
    f_ = fil(k_, 'index.html')
    og_ = set(re.findall(r'images/og[\w/-]*\.(?:png|jpg)', les(f_) or ''))
    vent_ = 'images/og-fodmapp.png' if k_ == 'nb' else f'images/og/{k_}.jpg'
    if og_ != {vent_} or not (ROT / vent_).exists():
        F(f'{f_}: delingsbildet er {sorted(og_)}, ventet {vent_}')
if re.search(r'og:image:alt" content="[^"]*[æøåÆØÅ]', les('index.html') or ''):
    F('index.html: og:image:alt er norsk på den engelske forsiden')
# F38: forsiden skal ikke kalle appen gratis (prøveperioden er gratis i 14 dager, deretter holder Plus alt åpent).
if 'Free low-FODMAP diet app' in (les('index.html') or ''):
    F('index.html: beskrivelsen sier «Free low-FODMAP diet app»')
# F39: aldersgrensen i personvernerklæringen er 18 år på alle språk (ingen andre tall, og ikke «seksten» med ord på ar).
for k in KODER:
    v = re.sub(r'<[^>]+>', ' ', T[k].get('pp_s13p', ''))
    tall = set(re.findall(r'\d+', v))
    if tall != {'18'} or 'السادسة عشرة' in v:
        F(f'{k} pp_s13p: aldersgrensen i avsnittet om barn er ikke bare 18 år (tall {sorted(tall)})')

# r28 (6. nov 2026): MDR-revisjonen av nettsidetekstene (dsl/r28_data/README.md). De gamle tekstene skal ikke tilbake:
# hashene er sha1[:10] av de gamle verdiene på alle språk (språkuavhengig), pluss de norske og engelske ordene.
R28_GAMLE = {
    'cta_title': '1bf42bafc2 1ca4e58578 1ed49aacff 20a2894081 2592c4fbb9 3de1bd9b78 54b8f57280 5c007f3a89 6433d6d3a5 730ec3c455 77408c201d 79b82f1d97 79cc1ed079 7d0f9fcc75 7d518fc921 7d8b11b3a0 91184ccc48 b026faab12 b632f4813e bd8d31029e d966886071 e36be96418 e66ecd2661',
    'web_f80_ch8h': '034dfb906f 323a58c4ba 410510f14a 5450d7a7e4 5944ff2623 6504c5ee38 65890d8f7d 6e8fb86f7a 6f917e86a4 7d09dc552c 82d28e2b33 884b8be627 8fe5f58347 94b26a2a2d 976152bde2 9b4ff1048c 9d7fe0f017 a27c0a03cc a7de2e4414 d6c3a545ee d8fc72416e d9d4327cb2 ff0586728d',
    'web_f80_ch8p': '0b7e9de0a3 193f0249eb 1e24168db8 2c4d9e84af 32cb6111d1 4477e93616 485d67728b 72e732639d 7cd818f18c 825076f625 932fc9cd5d 98be465462 a197c6c125 a3c671632c b4523fe044 b8e3b2310d bad4e465e3 cc04699275 ce118c4a69 d5847521ba d95d6c57b6 da24bb56f9 fe3f2b9d35',
    'hero_p': '003905ca74 0674b6598e 13c54355b4 1990de362e 1d0de97cf3 29a557c64e 2b6ba53c4f 2c784b3797 36773a038d 3a7bec442c 5142bf64e0 610fb10f33 75e1cf822b 977b9d71c6 9dce5d895e a8a3718877 aeb66ada48 b8217881c6 cd754744a2 d1da496774 e4f5ad3953 e87654908b eaee9f8ef0',
    'chat_sub': '02ceb44e0e 057d41ac5e 064fb0c2e4 14032eeb48 1aa6b55b59 1d905e73f6 2058ec8540 33f879e959 367c96c701 39fca93acb 3bd4fa1eaf 424163fa39 57b100ac33 65f200cda5 66be276422 86afdd6255 8a2b342a50 9820461e6e 9b3b0f16fc b834568c1e d7a1513c83 e2c814fe6b f9578acf57',
    'q1a': '09cb3229c7 10a650616f 1879b02d19 19ee37caec 1bca251506 262efb41bf 3404de1fd3 36b5d403ed 3998f1b476 39cb6f2cc0 455b2473c7 64004cdc37 7d1e9d67d0 858161fd25 8b589668a0 a9ff19741a b457a961ba c3fb06d962 cce8c877d1 ce1a2d1d90 ce6bb02c6c dad90a93f2 f9006be8ca',
    'web_f80_monster_h': '02940c8182 04a59dd833 06282b4996 12c292b28b 1cc5cdee96 1cd25c63f9 24e3b532cb 2ece4a19c4 31b6cee2e0 33c613b6c3 61bed36298 6de3f20c9f 7999772927 81dbad80ca 857c6cb96c a8576963c8 b6f383aa24 d1ca0453d0 d77c78dbfd dc86710266 e7c33d5553 f06a207ee0 f6f63d667a',
    'web_f80_dag_title': '040f2b2e24 195fa684b0 2136a53a12 30f4df9b82 319927c2c5 4ed223e28d 5fe68d5d56 6256a02031 72aab51c5f 7d4d37c40a 7ede08cb79 7f3d7ca434 92e427c8bf 9900ead7ea 9d7737efa8 b4560aa649 c2fae5982e ca969e2679 dd89890da0 e12d6abc53 f441506254 f8de421fb2 fe7777115b',
    'man210_gaar_p': '0206f8e5cd 0e03cddb97 1c86c1aec3 1db5ff2f14 31759f31c9 329143d136 364ac01b74 370e58373a 505657a859 64f93fc69c 69c388273b 72bcd1e045 7fc2e418da 811e19ce3d 85cd4100ba 93888c680e 942dcdd46c 965b427eed 994a24c9d8 a556a784cb a6de67006b aa5db5fba4 ab9f72db9d ae7d0c0255 aedf9757d5 af5d317437 b07bc413dc b1a8bc89fd b9162d6913 c19848a174 c63d597203 c6c72b33be ca9ce82b46 dc4cee7475 ddef601cd5 de4946b348 e4686b7f6b eba2696487 ed27f946cf edec9dd24c ef8485a590 f4d9e9d818 f99431c03c fbaa09bdc4 fbe6303718 fe2a5542d9',
    'man210_sporchat_p': '043f8d85c0 173ac491c5 1b4f2b39c6 1c02b2c80d 3ea51cbb11 400fcb63e6 4876c975eb 5714c25c8f 5a2704bfe1 67ed932acd 6f27688e0b 784860508e 8323d40203 89e4cf82fc 9350f0108c a2c8bc67c6 a61409349b c9cdf6df86 e33ede3642 e62d408a8c ee4cb271cb f30a713885 fb72c1d4a7',
    'ch6h': '06ee03d8f7 08461ba291 0ba2b84594 1877da0f16 1ea8f34b77 28807cf75e 2c32352f2f 373227dd19 62264bfa58 6f55b0cc45 83732c54d0 901f183024 9150c0a064 988e355d94 a0d25b96ef aa127f2e01 adea2a9d77 b5be968b07 b83cb62c46 bc31ed4c28 de6fa39525 e07c972979 e5e237cc8e',
    'ch6p': '13904a6166 2da5dd850c 2eb8a470a5 376834032e 3d4e58dc9f 4053e6c9f7 4457a4c102 4a526d6f0d 4d45872484 577106ff79 5847651cb7 5a035fcfbb 6f1093b0ce 7a809d694b 7be3ce802c 86e433db69 9225f85b15 943724c283 98e78cc3a8 b007de72d6 b2615dbaa9 ebb21b7924 fd61bc995c',
    'ab_hist_p1': '0e790c0b17 15a924fb31 1a69ce41e0 1bfb1e34c1 2069f97266 2bc1085ad5 2c16fdd075 3ef3e9e700 5138772253 55fe1f2237 5691c8ad4b 5cc9124f9f 619dc45e31 62585884e5 7635b2fec8 7ef9638c56 900d4305c9 9dbf331133 b3323c5b5c b5defbf795 d90330222c d93db708ce e7076ced72',
    'f3p': '0268cb82e6 1da88c5040 360038c516 3bb922c2cf 3e6b9d19ba 4541216d0d 477b272e86 48257cbc89 5ec2d93658 84c5b177b5 8ea210dac0 8f12913dc1 a298ff2124 a42ac2c626 a95260aeee b16c47dfe9 b947e0ebd5 bb85b35048 c10cef345f c195bcad7d cdd4f7b0ed e35e4a0a26 fdf140ef0a',
    'bc3p': '04d373792d 09a70bc641 0abc4cdade 0fa7939878 2f2cb674a6 3b26a06341 3d96e5a28f 44ad1b42d7 53ec12a5a1 60dc5b6389 613f9642c0 67cc8e3d25 71ed65923e 738b74631f 75af0c7492 76b08b8ca0 907569c57c 9956564fab d04f042a7e d1be9435c0 d200a0e51a d5e443a60a e9008a74c5',
    'man_bc_sub': '1fa658e7e1 33f1ce2b89 44d32095ff 5a3c219eed 5ae8a02e3f 5cb1357ab8 650d3cd0b1 7e886f2f1e 83edb405ab 89a6ed0924 8ff30c1676 9e6f4f25d2 a4bb2083ec b5ba25dd83 bba2a5824d c9cc2d8dd7 d1395a7399 dad357aaac deafa0c927 e01e79b93e f067ab9161 f32fe2a3a6 f6f9853fd3',
    'ch3p': '14d196f448 14facb3779 18785d9fec 22666ab07d 343e16e5e9 3b1cfa231b 3dd22c7ee8 45df08d055 4c68ac42eb 7622574b52 795b205c5b 98d008e1c6 9b5cc99a53 a2b23f38ec a87f306a12 af55892972 c45f420bf2 c71a1a55a6 c8edf15035 d82d265830 e2c8615d48 e3aa9da335 f39fc8e813',
    's4h': '016c97f1ae 0727dfda7a 1d518169e8 1ed81ac5a0 266aec41f4 49afc216aa 6c1302294c 7083cf4e95 79041e3e42 7a61daa5f9 855547b389 9c0de0d2b7 aeb2f356a5 bbf6f9b26e c46a7ba7dc c7bd27392f cd72742e88 ce244ca183 d2336f4a1c e2b4eb0052 e72630a545 ebe8532976 fa4b05b8d7',
    'man_h1': '7a1b20a8f2',
}
import hashlib as _r28h
for k in KODER:
    for n, hs in R28_GAMLE.items():
        v = T[k].get(n)
        if v is not None and _r28h.sha1(v.encode('utf-8')).hexdigest()[:10] in hs.split():
            F(f'{k} {n}: den gamle teksten fra før r28 (MDR) er tilbake')
    for n in ['stat_ai', 'cam_tag', 'cam_title', 'c1h', 'c1p', 'c2h', 'c3h', 'c3p', 'c4h', 'c5h', 'c5p', 'c6h', 'c6p', 'chat_tag', 'chat_title', 'a1h', 'a1p', 'a2h', 'a2p', 'a3h', 'a3p', 'a4h', 'a4p', 'a6h', 'a6p', 'web_f210_rev_q3']:
        if n in T[k]:
            F(f'{k} {n}: nøkkelen ble fjernet i r28 og skal ikke tilbake')
R28_ORD = ['Slutt å leve rundt magen', 'Kjenner deg fra start', 'pinlige øyeblikk', 'Beste appen for ibs', 'tilpasset deg',
           'Stop living around your gut', 'Knows you from the start', 'embarrassing moments', 'best app for IBS',
           'IBS sufferers', 'people with IBS', 'tailored to you', 'Stress management', 'web_f210_rev_q3', 'Bruksanvisning',
           'pattern overview', 'Tallene sier ikke noe om årsak', "The counts don't show causes", 'any product', 'any country']
for k in KODER:
    for s_ in SIDER:
        h = les(fil(k, s_)) or ''
        for o in R28_ORD:
            if o.lower() in h.lower():
                F(f'{fil(k, s_)}: «{o}» (gammel tekst fra før r28, MDR)')

# rInsta (29. nov 2026): Instagram-ikonet i bunnteksten på alle sider og karusellen på forsiden (dsl/rInsta_data i
# fodmapp-kode). Siden laster aldri noe fra Instagram/Meta (ingen skript, iframe eller bilder derfra), bildene ligger i
# images/instagram/, og hvert kort lenker til innlegget med samme kode som bildet.
INSTA_PROFIL = 'https://www.instagram.com/fodmapp.ai/'
for k in KODER:
    for s_ in SIDER:
        h = les(fil(k, s_)) or ''
        if re.search(r'(?:src|srcset|data-src|poster)="[^"]*(?:instagram\.com|cdninstagram\.com|fbcdn\.net|facebook\.(?:com|net))', h) \
                or re.search(r'<iframe\b[^>]*instagram', h, re.I):
            F(f'{fil(k, s_)}: laster noe fra Instagram/Meta')
        fs = h.split('<div class="footer-sosial">')
        if len(fs) != 2 or not fs[1].startswith(f'<a href="{INSTA_PROFIL}" target="_blank" rel="noopener"'):
            F(f'{fil(k, s_)}: Instagram-ikonet i bunnteksten mangler')
    h = les(fil(k, 'index.html')) or ''
    kort = re.findall(r'<li class="insta-kort"><a href="https://www\.instagram\.com/p/([\w-]+)/" target="_blank" '
                      r'rel="noopener"><img src="(?:\.\./)?images/instagram/([\w-]+)\.webp"', h)
    if not 4 <= len(kort) <= 24 or any(a_ != b_ for a_, b_ in kort):
        F(f'{fil(k, "index.html")}: Instagram-karusellen har {len(kort)} kort, eller et kort lenker til et annet innlegg enn bildet')
    for _, b_ in kort:
        if not (ROT / 'images' / 'instagram' / f'{b_}.webp').exists():
            F(f'images/instagram/{b_}.webp mangler')
    if h.count('id="instagram"') != 1 or 'js/insta.js' not in h:
        F(f'{fil(k, "index.html")}: Instagram-seksjonen eller insta.js mangler')

# Gamle lenker (fra fodmapp-kode, appen, butikkene, e-postene, annonsene)
if LENKEFIL:
    for u in pathlib.Path(LENKEFIL).read_text(encoding='utf-8').split():
        u0 = re.sub(r'^https?://(www\.)?fodmapp\.com', '', u)
        m = lenke_mal('x.html', u0 or '/')
        if m and not (ROT / m[0]).exists():
            F(f'gammel lenke død: {u}')

if VIS_REST:
    for t, h in sorted(rest.items(), key=lambda x: -len(x[1])):
        print(len(h), sorted(h)[:3], t[:120])
print(f'{len(KODER)} språk x {len(SIDER)} sider = {tell["sider"]} sider; {tell["i18n"]} data-i18n, {tell["hreflang"]} hreflang-par, '
      f'{tell["lenker"]} interne lenker, {tell["tekster"]} tekster')
if feil:
    for f in feil[:int(args[args.index("--maks")+1]) if "--maks" in args else 80]:
        print('FEIL', f)
    print(f'FEIL: {len(feil)}')
    sys.exit(1)
print('OK')
