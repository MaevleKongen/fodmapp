"""Bygger /guide/ (fire guider + oversikt x 23 språk), sitemap-guider.xml og lenkene fra bunnteksten.

Tekstene er godkjent fra før: `laer.json` (Lær om FODMAP, uttrekk fra dsl/r217_data/laer/i18n/alle_laer.json) og
js/i18n.js. Bare nye_tekster.json er ny tekst. Guidene bor utenfor språkmappene, fordi bygg_spraak.py sletter
ukjente filer der. Nye guider: legg til i GUIDER.
Bruk: python -X utf8 _internal/tools/seo/bygg_guider.py [--sjekk]
      python -X utf8 _internal/tools/seo/bygg_guider.py --hent-laer <alle_laer.json>
"""
import datetime, html, json, pathlib, re, sys, urllib.parse
HER = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HER.parent / 'i18n'))
import bygg_spraak as b  # noqa: E402

LAERKODE = {'zh-Hans': 'zh', 'zh-Hant': 'zh_Hant'}
APPLE_PT = None      # leverandør-ID fra App Store Connect > Analytics > Campaigns. Uten den teller ikke Apple ct=.
PUBLISERT = '2026-12-30'

# h/d/blokker: 'Lnnn' = laer.json, 'web:<nøkkel>' = i18n.js, 'ny:<nøkkel>' = nye_tekster.json
GUIDER = [
    dict(slug='restaurant-menu-scanner', h='ny:meny', d='web:cam3p', bilde='meny', blokker=[
        ('p', 'web:cam3p'),
        ('kort', 'L194', ['L195', 'web:t1p']),
        ('kort', 'L197', ['L198']),
        ('bilde',),
        ('kort', 'L154', ['L041', 'L350', 'L169']),
        ('kort', 'L200', ['L201']),
    ]),
    dict(slug='onion-garlic-substitutes', h='L154', d='L169+L041', blokker=[
        ('p', 'L041'),
        ('kort', 'L349', ['L350', 'L167']),
        ('kort', 'L155', ['L156']),
        ('kort', 'L379', ['L380']),
        ('kort', 'L179', ['L180']),
        ('kort', 'L194', ['L195', 'L198']),
    ]),
    dict(slug='read-ingredient-list', h='L175', d='L174+L180', bilde='strekkode', blokker=[
        ('p', 'L174'),
        ('kort', 'L179', ['L180']),
        ('liste', 'L381', [('L365', 'L366'), ('L367', 'L368'), ('L369', 'L370'), ('L371', 'L372'),
                           ('L373', 'L374'), ('L375', 'L376'), ('L377', 'L378'), ('L379', 'L380')]),
        ('bilde',),
        ('kort', 'L409', ['L183']),
    ]),
    dict(slug='what-is-fodmap', h='L023', d='L046+L047', blokker=[
        ('p', 'L046'),
        ('liste', 'L025', [('L251', 'L252'), ('L253', 'L254'), ('L255', 'L256'), ('L257', 'L258'), (None, 'L261')]),
        ('kort', 'L050', ['L052', 'L055']),
        ('kort', 'L034', ['L035']),
        ('kort', 'L037', ['L038']),
        ('kort', 'L206', ['L207']),
    ]),
    # Fredriks ja 1. jan 2027 til å nevne Monash, andre apper og prisen, BARE på denne siden. Fakta fra App Store per land:
    # sjekk mot dsl/seo/verktoy/apper_per_land.py før teksten endres.
    dict(slug='best-fodmap-app', h='sam:h', d='sam:inn', dato='2027-01-01', blokker=[('p', 'sam:inn'), ('sammenligning',)]),
]
SAMMENLIGNING = json.loads((HER / 'sammenligning.json').read_text(encoding='utf8'))
FORBUDT = re.compile(r'monash|\btrigger|eliminer|eliminat|reintrod|gjeninnf|trygg for deg|konfidens|safe for you', re.I)

STIL = '''*{box-sizing:border-box;margin:0;padding:0}
body{font:400 1.06rem/1.7 "DM Sans",system-ui,sans-serif;color:#1C1C1C;background:#FBF8F3;-webkit-font-smoothing:antialiased}
h1,h2{font-family:"Playfair Display",Georgia,serif;font-weight:600;line-height:1.18;color:#1F4230;text-wrap:balance}
a{color:#2D5A3D}img{max-width:100%}
.v{max-width:1080px;margin:0 auto;padding:0 1.25rem}
.topp{background:rgba(251,248,243,.94);border-bottom:1px solid #E5E1DA;position:sticky;top:0;z-index:5}
.topp .v{display:flex;justify-content:space-between;align-items:center;gap:1rem;min-height:68px}
.logo{display:flex;align-items:center;gap:.6rem;font-weight:700;font-size:1.2rem;text-decoration:none;color:#2D5A3D}
.logo img{border-radius:10px;box-shadow:0 2px 8px rgba(28,28,28,.1)}
.topp nav a{text-decoration:none;font-weight:600;font-size:.95rem;padding:.6rem 0;display:inline-block}
.hel{background:linear-gradient(160deg,#E8F2EB 0,#FBF8F3 62%);padding:3rem 0 2.4rem}
.hel h1{font-size:clamp(1.85rem,5.2vw,3rem);max-width:20ch}
.hel p{font-size:1.14rem;max-width:62ch;margin-top:1.1rem;color:#38424c}
.sti{font-size:.9rem;margin-bottom:1rem;color:#5F6B7A}.sti a{color:#2D5A3D;display:inline-block;padding:.35rem 0}
.merker{display:flex;flex-wrap:wrap;gap:.8rem;align-items:center;margin-top:1.5rem}
.merker a{display:block;line-height:0}.merker .a img{height:46px;width:auto}.merker .g img{height:68px;width:auto;margin:-11px}
main{padding:1.2rem 0 3rem}
.rute{display:grid;gap:1.3rem;grid-template-columns:minmax(0,1fr)}
@media(min-width:880px){.rute.to{grid-template-columns:minmax(0,1fr) 330px;gap:2.6rem;align-items:start}.rute.to .tlf{position:sticky;top:96px}}
.kort{background:linear-gradient(180deg,#fff,#fffdf9);border:1px solid #ECE6DB;border-radius:1.25rem;padding:1.5rem 1.6rem;box-shadow:0 1px 0 #fff inset,0 10px 30px rgba(31,66,48,.08)}
.kort h2,.vid h2{font-size:1.42rem;margin-bottom:.55rem}.kort p+p{margin-top:.7rem}
.kort h2::first-letter{text-transform:uppercase}
.kort dl{display:grid;gap:.1rem}.kort dl div{padding:.75rem 0;border-top:1px solid #EFEAE0}.kort dl div:first-child{border-top:0}
.kort dt{font-weight:700;color:#2D5A3D}.kort dt::first-letter{text-transform:uppercase}
.stabel{display:grid;gap:1.2rem}
.tlf{width:min(290px,82vw);margin:0 auto;background:#17211b;border-radius:2.5rem;padding:9px;box-shadow:0 26px 60px rgba(31,66,48,.28)}
.tlf div{border-radius:2rem;overflow:hidden;background:#fff;height:560px;display:flex;flex-direction:column}
.tlf .kropp{flex:1;height:auto;border-radius:0;overflow:auto;display:block;scrollbar-width:none}.tlf .kropp::-webkit-scrollbar{display:none}.tlf img{display:block;width:100%;height:auto}
.cta{margin-top:2.2rem;background:linear-gradient(150deg,#2D5A3D,#1F4230);color:#fff;border-radius:1.5rem;padding:2rem 1.7rem;box-shadow:0 20px 50px rgba(31,66,48,.28)}
.cta h2{color:#fff;font-size:1.6rem}.cta p{margin-top:.6rem;color:#DDEBE1;max-width:62ch}
.vid{margin-top:2.6rem}.vid ul{list-style:none;display:grid;gap:.8rem;grid-template-columns:repeat(auto-fit,minmax(240px,1fr))}
.vid a{display:block;height:100%;padding:1.1rem 1.2rem;background:#fff;border:1px solid #ECE6DB;border-radius:1rem;text-decoration:none;font-weight:600;box-shadow:0 6px 18px rgba(31,66,48,.06)}
.vid a:hover{border-color:#4D7C5B}a:focus-visible,.tab:focus-visible{outline:3px solid #C8855C;outline-offset:3px;border-radius:6px}
.tab{overflow-x:auto}.tab table{width:100%;border-collapse:collapse;font-size:.98rem;min-width:640px;line-height:1.5}.tab th,.tab td{text-align:start;padding:.75rem .7rem;border-top:1px solid #EFEAE0;vertical-align:top}.tab thead th{border-top:0;color:#5F6B7A;font-size:.88rem}.tab tbody th{color:#2D5A3D}
.svar{list-style:none}.svar li{display:flex;flex-wrap:wrap;gap:.2rem 1rem;justify-content:space-between;padding:.7rem 0;border-top:1px solid #EFEAE0}.svar li:first-child{border-top:0}.svar b{color:#2D5A3D}
footer{background:#1F4230;color:#C9D8CE;padding:2.2rem 0;font-size:.94rem}footer a{color:#fff;display:inline-block;padding:.4rem 0;margin-inline-end:1.1rem}
.spraak{margin:.8rem 0}.spraak a{color:#C9D8CE;font-size:.9rem}'''


def finn(ref, kode, t, laer, ny):
    if '+' in ref:
        sk = '' if kode in ('zh-Hans', 'zh-Hant', 'ja') else ' '
        return sk.join(finn(r, kode, t, laer, ny) for r in ref.split('+'))
    if ref.startswith('web:'):
        # Noen engelske menytekster står bare i rot-HTML-en
        return b.ren_tekst(t[kode].get(ref[4:]) or {'nav_manual': 'Manual', 'ft_priv': 'Privacy Policy'}[ref[4:]])
    if ref.startswith('sam:'):
        return SAMMENLIGNING[kode][ref[4:]]
    if ref.startswith('ny:'):
        return ny[ref[3:]][kode]
    return laer[kode][ref]


def beskriv(s, n=165):
    """Hele setninger når det gir minst 90 tegn, ellers kutt ved ordgrense (CJK er dobbelt så brede)."""
    k = b.kort(s, n)
    if len(k) >= 90 or len(s) <= n:
        return k
    return s[:n - 1].rsplit(' ', 1)[0].rstrip(',;:–- ') + '…'


def bane(kode, slug=''):
    return '/guide/' + b.sti(kode) + (slug + '/' if slug else '')


def merker(kode, kampanje):
    apple, play = b.butikk_urler(kode)
    if kampanje == 'best-fodmap-app':  # knappene må gå til samme butikk som prisene på siden (appen er ikke i App Store i Kina)
        apple = apple.replace('/pt/', '/br/').replace('/cn/', '/sg/')
        play = play.replace('hl=pt-PT&gl=PT', 'hl=pt-BR&gl=BR').replace('gl=CN', 'gl=SG')
    k = f'{kampanje}_{kode.lower()}'
    play += '&referrer=' + urllib.parse.quote(f'utm_source=fodmapp.com&utm_medium=guide&utm_campaign={k}', safe='')
    if APPLE_PT:
        apple += f'?pt={APPLE_PT}&ct={k}&mt=8'
    am, pm = b.MERKE.get(kode, ('en-us', 'en')) if isinstance(b.MERKE, dict) else ('en-us', 'en')
    return (f'<div class="merker"><a class="a" href="{b.attr(apple)}" rel="noopener"><img src="{b.APPLE_MERKE.format(am)}" alt="App Store" width="138" height="46"></a>'
            f'<a class="g" href="{b.attr(play)}" rel="noopener"><img src="{b.PLAY_MERKE.format(pm)}" alt="Google Play" width="176" height="68"></a></div>')


def sammenligning(kode):
    d, e = SAMMENLIGNING[kode], html.escape
    P = lambda a: ''.join(f'<p>{e(x)}</p>' for x in a)
    K = lambda h, i: f'<section class="kort"><h2>{e(h)}</h2>{i}</section>'
    svar = ''.join(f'<li><span>{e(x)}</span><b>{e(y)}</b></li>' for x, y in d['kort'][1])
    tab = ('<section class="kort tab" tabindex="0"><table><thead><tr>' + ''.join(f'<th scope="col">{e(x)}</th>' for x in d['kol'])
           + '</tr></thead><tbody>' + ''.join(f'<tr><th scope="row">{e(r[0])}</th>' + ''.join(f'<td>{e(x)}</td>' for x in r[1:]) + '</tr>' for r in d['rad'])
           + '</tbody></table></section>')
    sp = ''.join(f'<div><dt>{e(x)}</dt><dd>{e(y)}</dd></div>' for x, y in d['sp'][1])
    return [K(d['kort'][0], f'<ul class="svar">{svar}</ul>'), K(d['om'][0], P(d['om'][1])), tab, *[K(n, P(p)) for n, p in d['app']],
            K(d['sp'][0], f'<dl>{sp}</dl>'), f'<p>{e(d["slutt"])}</p>']


def telefon(kode, navn, alt):
    m = f'/images/app/{b.app_bilde_mappe(kode)}'
    m = m if (b.ROT / m.lstrip('/')).is_dir() else f'/images/app/{kode}'
    from PIL import Image
    ut = []
    for del_ in ('topp', 'kropp', 'bunn'):
        f = f'{m}/{navn}_{del_}.webp'
        if not (b.ROT / f.lstrip('/')).exists():
            continue
        w, h = Image.open(b.ROT / f.lstrip('/')).size
        i = f'<img src="{f}" width="{w}" height="{h}" loading="lazy" alt="{b.attr(alt) if del_ == "kropp" else ""}">'
        ut.append(f'<div class="kropp" tabindex="0" role="region" aria-label="{b.attr(alt)}">{i}</div>' if del_ == 'kropp' else i)
    return f'<figure class="tlf"><div>{"".join(ut)}</div></figure>' if ut else ''


def side(kode, g, langs, t, laer, ny):
    F = lambda r: finn(r, kode, t, laer, ny)
    e = html.escape
    slug = g['slug'] if g else ''
    laert = laer[kode]['L431']
    h = F(g['h']) if g else laert
    d = beskriv(F(g['d'])) if g else beskriv(F('L046+L047'))
    url = b.DOMENE + bane(kode, slug)
    rtl = 'rtl' if kode == 'ar' else 'ltr'
    alt = [f'<link rel="alternate" hreflang="x-default" href="{b.DOMENE}{bane("en", slug)}">'] + [
        f'<link rel="alternate" hreflang="{l["code"]}" href="{b.DOMENE}{bane(l["code"], slug)}">' for l in langs]
    hjem = '/' + b.sti(kode)
    smuler = [('FODMAPP', b.DOMENE + hjem), (laert, b.DOMENE + bane(kode))] + ([(h, url)] if g else [])
    ld = [{'@context': 'https://schema.org', '@type': 'BreadcrumbList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i + 1, 'name': n, 'item': u} for i, (n, u) in enumerate(smuler)]}]
    org = {'@type': 'Organization', 'name': 'Telemark Software Solutions AS', 'url': b.DOMENE + '/'}
    if g:
        ld.append({'@context': 'https://schema.org', '@type': 'Article', 'headline': h, 'description': d, 'inLanguage': kode,
                   'mainEntityOfPage': url, 'image': f'{b.DOMENE}/{b.og_bilde(kode)}', 'datePublished': g.get('dato', PUBLISERT),
                   'dateModified': g.get('endret', g.get('dato', PUBLISERT)), 'author': org, 'publisher': org})
    ldt = json.dumps(ld, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    kropp, tlf, ingress = [], '', d
    for bl in (g['blokker'] if g else []):
        if bl[0] == 'p':
            ingress = F(bl[1])
        elif bl[0] == 'kort':
            kropp.append(f'<section class="kort"><h2>{e(F(bl[1]))}</h2>' + ''.join(f'<p>{e(F(x))}</p>' for x in bl[2]) + '</section>')
        elif bl[0] == 'liste':
            kropp.append(f'<section class="kort"><h2>{e(F(bl[1]))}</h2><dl>' + ''.join(
                '<div>' + (f'<dt>{e(F(x))}</dt>' if x else '') + f'<dd>{e(F(y))}</dd></div>' for x, y in bl[2]) + '</dl></section>')
        elif bl[0] == 'sammenligning':
            kropp += sammenligning(kode)
        elif bl[0] == 'bilde':
            tlf = telefon(kode, g['bilde'], h)
    andre = [x for x in GUIDER if x is not g]
    videre = (f'<nav class="vid" aria-label="{b.attr(laert)}">' + (f'<h2>{e(laert)}</h2>' if g else '') + '<ul>' + ''.join(
        f'<li><a href="{bane(kode, x["slug"])}">{e(F(x["h"]))}</a></li>' for x in andre) + '</ul></nav>')
    cta = (f'<section class="cta"><h2>{e(F("web:cam3h") if slug != "read-ingredient-list" else F("L409"))}</h2>' + ('' if slug == 'best-fodmap-app' else f'<p>{e(F("web:cam_sub"))}</p>')
           + f'<p>{e(F("web:man210_plus_p"))}</p>{merker(kode, slug or "guide")}</section>')
    man = F('web:nav_manual')
    return f'''<!DOCTYPE html>
<html lang="{kode}" dir="{rtl}">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light only"><meta name="theme-color" content="#FBF8F3">
<title>{e(h)} | FODMAPP</title>
<meta name="description" content="{b.attr(d)}">
<link rel="canonical" href="{url}">
{chr(10).join(alt)}
<meta property="og:type" content="{'article' if g else 'website'}"><meta property="og:title" content="{b.attr(h)}"><meta property="og:description" content="{b.attr(d)}">
<meta property="og:url" content="{url}"><meta property="og:image" content="{b.DOMENE}/{b.og_bilde(kode)}"><meta name="twitter:card" content="summary_large_image">
<link rel="icon" type="image/png" sizes="64x64" href="/images/logo-64.png"><link rel="apple-touch-icon" href="/images/logo-180.png">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600&family=DM+Sans:wght@400;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/guide/guide.css">
<script type="application/ld+json">{ldt}</script>
</head>
<body>
<header class="topp"><div class="v"><a class="logo" href="{hjem}"><img src="/images/logo-128.webp" width="40" height="40" alt="">FODMAPP</a><nav><a href="{hjem}manual.html">{e(man)}</a></nav></div></header>
<div class="hel"><div class="v">{f'<p class="sti"><a href="{bane(kode)}">{e(laert)}</a></p>' if g else ''}<h1>{e(h)}</h1><p>{e(ingress)}</p>{merker(kode, slug or 'guide')}</div></div>
<main class="v">{f'<div class="rute{" to" if tlf else ""}"><div class="stabel">{"".join(kropp)}</div>{tlf}</div>{cta}{videre}' if g else videre + cta}</main>
<footer><div class="v"><a href="{hjem}">FODMAPP</a><a href="{hjem}manual.html">{e(man)}</a><a href="{hjem}privacypolicy.html">{e(F("web:ft_priv"))}</a>
<div class="spraak">{''.join(f'<a href="{bane(l["code"], slug)}" hreflang="{l["code"]}" lang="{l["code"]}">{l["name"]}</a>' for l in langs)}</div>
<p>© 2026 FODMAPP · Telemark Software Solutions AS</p></div></footer>
</body>
</html>
'''


def alle_filer():
    langs, t = b.les_i18n()
    laer = json.loads((HER / 'laer.json').read_text(encoding='utf8'))
    ny = json.loads((HER / 'nye_tekster.json').read_text(encoding='utf8'))
    filer = {'guide/guide.css': STIL + '\n'}
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    for g in [None] + GUIDER:
        slug = g['slug'] if g else ''
        for l in langs:
            k = l['code']
            s = side(k, g, langs, t, laer, ny)
            m = FORBUDT.search(b.ren_tekst(s))
            if m and slug != 'best-fodmap-app':
                raise SystemExit(f'{k} {slug}: forbudt ord «{m.group(0)}»')
            filer[bane(k, slug).lstrip('/') + 'index.html'] = s
            sm.append(f'<url><loc>{b.DOMENE}{bane(k, slug)}</loc><lastmod>{(g or {}).get("endret", (g or {}).get("dato", PUBLISERT))}</lastmod>' + ''.join(
                f'<xhtml:link rel="alternate" hreflang="{a["code"]}" href="{b.DOMENE}{bane(a["code"], slug)}"/>' for a in langs)
                + f'<xhtml:link rel="alternate" hreflang="x-default" href="{b.DOMENE}{bane("en", slug)}"/></url>')
    filer['sitemap-guider.xml'] = '\n'.join(sm + ['</urlset>']) + '\n'
    filer['robots.txt'] = f'User-agent: *\nAllow: /\n\nSitemap: {b.DOMENE}/sitemap.xml\nSitemap: {b.DOMENE}/sitemap-guider.xml\n'
    return filer


def main():
    if '--hent-laer' in sys.argv:
        a = json.loads(pathlib.Path(sys.argv[sys.argv.index('--hent-laer') + 1]).read_text(encoding='utf8'))
        ref = {'L431', 'L046', 'L047'}
        for g in GUIDER:
            ref |= set(re.findall(r'L\d{3}', repr(g)))
        langs, _ = b.les_i18n()
        ut = {l['code']: {r: a[LAERKODE.get(l['code'], l['code'])][r] for r in sorted(ref)} for l in langs}
        (HER / 'laer.json').write_text(json.dumps(ut, ensure_ascii=False, indent=1), encoding='utf8', newline='\n')
        print(f'laer.json: {len(ref)} tekster x {len(ut)} språk')
        return
    filer = alle_filer()
    ute = [n for n, s in filer.items() if not (b.ROT / n).exists() or (b.ROT / n).read_text(encoding='utf8') != s]
    if '--sjekk' in sys.argv:
        print(f'{"UTDATERT: " + str(ute[:5]) if ute else "OK"}: {len(filer)} filer')
        sys.exit(bool(ute))
    for n in ute:
        p = b.ROT / n
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(filer[n], encoding='utf8', newline='\n')
    print(f'{len(filer)} filer, {len(ute)} skrevet')


if __name__ == '__main__':
    main()
