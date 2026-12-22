#!/usr/bin/env python3
"""Generates every page of the site (index, about, personal, work/*, leadership/*).

All page text lives in this file. Edit it, then run:  python3 tools/build_site.py
This overwrites the generated .html files, so make content changes here, not in the HTML.
"""
import os, re, html, json, shutil

OUT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # the site folder
SCR = os.path.dirname(os.path.abspath(__file__))

SITE = 'https://brianyue.me'          # the live domain (Cloudflare)
EMAIL = 'brian.yue@duke.edu'
LINKEDIN = 'https://www.linkedin.com/in/brianyihanyue/'
DOI = 'https://doi.org/10.2514/6.2026-4344'
# Google Search Console ownership check: paste only the content="..." value of the tag Search Console gives
# (Settings, Ownership verification, HTML tag). Public by design; it goes on the home page only.
GOOGLE_SITE_VERIFICATION = ''
RESUME = 'Brian-Yue-Resume.pdf'      # the name the résumé downloads under: a copy of resume.pdf, made on every build (see the end of this file)

# The site logo: bold Geist BY with an orange square stop on a white tile (tools/make_brand.py makes the
# favicons and assets/brand/ from the same outline). Colors come from CSS so it follows light/dark mode.
BRAND_MARK = ('<svg class="mark" viewBox="0 0 512 512" aria-hidden="true" focusable="false">'
              '<rect class="m-bg" x="8" y="8" width="496" height="496" rx="106"/>'
              '<path class="m-fg" d="M79.9 346V166H150Q183.5 166 201.2 177.7Q218.9 189.5 218.9 214.9Q218.9 226.1 214.4 234.3Q209.8 242.6 201.1 247.4Q192.3 252.2 179.8 253.1L179.7 252.8Q202.5 254.2 214.5 265.7Q226.5 277.2 226.5 296.4Q226.5 321.5 208.9 333.7Q191.2 346 158.6 346ZM118.5 314.7H156.7Q170.6 314.7 179.1 309Q187.6 303.3 187.6 291.8Q187.6 280.3 179.2 274.4Q170.8 268.5 156.7 268.5H118.5ZM118.5 240.5H148.8Q163.1 240.5 171.5 235Q180 229.5 180 218.9Q180 207.8 171.8 202.6Q163.6 197.3 148.8 197.3H118.5ZM291.3 346V276.1L228.7 166H271.3L310.7 238.6L349.8 166H392.4L330 276.1V346Z"/>'
              '<rect class="m-dot" x="405.1" y="319" width="27" height="27"/></svg>')

# Doherty threshold: browsers that support it fetch a page as soon as you hover or press its link, so the next page is
# usually there before the click finishes (same-site pages only; PDFs and new-tab links are left alone)
SPECULATION = ('<script type="speculationrules">{"prefetch":[{"where":{"and":[{"href_matches":"/*"},{"not":{"href_matches":"/*.pdf"}},'
               '{"not":{"selector_matches":"[target=_blank]"}}]},"eagerness":"moderate"}]}</script>')
HEAD_SCRIPT = ("document.documentElement.classList.add('js');"
  "try{var th=localStorage.getItem('by-theme');if(th==='light'||th==='dark')document.documentElement.setAttribute('data-theme',th);}catch(e){}"
  "try{var q=location.search;if(/[?&]present=0/.test(q))sessionStorage.removeItem('by-present');"
  "else if(/[?&]present/.test(q))sessionStorage.setItem('by-present','1');"
  "if(sessionStorage.getItem('by-present')==='1'){document.documentElement.classList.add('present');document.documentElement.setAttribute('data-theme','light');}}catch(e){}"
  "window.addEventListener('error',function(e){var t=e.target;if(t&&t.tagName==='IMG'&&t.hasAttribute('data-logo')){t.remove();return;}if(!t||t.tagName!=='IMG'||!t.hasAttribute('data-dropin'))return;"
  "if(t.hasAttribute('data-optional')){var f=t.closest('figure');if(f){f.hidden=true;var r=f.closest('.figs');if(r&&!r.querySelector('figure:not([hidden])'))r.hidden=true;}return;}"
  "var b=t.closest('.frame,.media,.portrait');if(b){b.classList.add('is-missing');b.setAttribute('data-file',t.getAttribute('data-dropin'));}"
  "var a=t.closest('a[data-lightbox]');if(a){a.removeAttribute('href');a.removeAttribute('data-lightbox');}},true);")

# ---------------------------------------------------------------- page order
EXPER = ['shear-balance', 'ttbw']
PROJ = ['forward-closure', 'ge-bracket', 'happy-meal', 'playseat']
LEAD = ['issdc', 'teaching', 'coaching']
ORDER = [('work', s) for s in EXPER + PROJ] + [('leadership', s) for s in LEAD]
GROUP_OF = {}
for _name, _lst in (('Work', EXPER + PROJ), ('Leadership', LEAD)):
    for _i, _s in enumerate(_lst):
        GROUP_OF[_s] = (_name, _i + 1, len(_lst))

# ---------------------------------------------------------------- helpers
def esc(s): return html.escape(s, quote=True)

def fig(src, alt, num, cap, w=None, h=None, mode='contain', group='g', ar=None, dropin=False, optional=False, pos=None):
    if optional and not os.path.exists(os.path.join(OUT, src)):   # a slot for a photo not uploaded yet: leave it out until it is
        return ''
    ar = ar or (w / h)
    cls = 'frame' + (' contain' if mode in ('contain', 'pad') else '') + (' pad' if mode == 'pad' else '')
    size = f' width="{w}" height="{h}"' if (w and h and not dropin) else ''
    extra = f' data-dropin="{src}"' if dropin else ''
    extra += ' data-optional' if optional else ''
    style = f' style="object-position: {pos}"' if pos else ''
    return (f'<figure style="--ar: {ar:.3f}"><div class="{cls}"><a href="{{{{P}}}}{src}" data-lightbox="{group}">'
            f'<img src="{{{{P}}}}{src}"{size} loading="lazy"{extra}{style} alt="{esc(alt)}"></a></div>'
            f'<figcaption><b>{num}</b>{cap}</figcaption></figure>')

def row(*figs, reveal=True):
    if not any(figs):   # every figure was an optional one whose photo isn't uploaded yet
        return ''
    return f'<div class="row"{" data-reveal" if reveal else ""}>' + ''.join(figs) + '</div>'

def lead(src, alt, num, cap, w, h, mode='contain', group='g', pos=None):
    cls = 'frame' + (' contain' if mode in ('contain', 'pad') else '') + (' pad' if mode == 'pad' else '')
    style = f' style="object-position: {pos}"' if pos else ''
    return (f'<figure class="p-lead" data-reveal><div class="{cls}"><a href="{{{{P}}}}{src}" data-lightbox="{group}">'
            f'<img src="{{{{P}}}}{src}" width="{w}" height="{h}" fetchpriority="high"{style} alt="{esc(alt)}"></a></div>'
            f'<figcaption><b>{num}</b>{cap}</figcaption></figure>')

# ---------------------------------------------------------------- 3D models and video
# Media files come from tools/build_media.py, which writes media/<slug>.glb|.mp4 + .webp poster
# and records size, length and shape in tools/media.json.
try:
    MEDIA = json.load(open(os.path.join(SCR, 'media.json'), encoding='utf-8'))
except FileNotFoundError:
    MEDIA = {}

_I = {  # 20px stroke icons for the viewer buttons
  'rotate': '<path d="M20 12a8 8 0 1 1-2.34-5.66"/><path d="M20 4v4h-4"/>',
  'in': '<path d="M12 5v14M5 12h14"/>',
  'out': '<path d="M5 12h14"/>',
  'reset': '<path d="M4 10.5 12 4l8 6.5V20h-5.5v-5h-5v5H4z"/>',
  'full': '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
  'play': '<path d="M8 5.5v13l11-6.5z" fill="currentColor" stroke="none"/>',
  'pause': '<path d="M8 5v14M16 5v14"/>',
}
def _icon(k): return f'<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{_I[k]}</svg>'
def _btn(act, label, pressed=None):
    p = f' aria-pressed="{pressed}"' if pressed is not None else ''
    return f'<button type="button" data-act="{act}" aria-label="{label}" title="{label}"{p}>{_icon(act)}</button>'
def _mb(b): return f'{b / 1048576:.1f} MB' if b >= 1048576 else f'{max(1, round(b / 1024))} KB'
def _dur(s): s = int(round(s)); return f'{s // 60}:{s % 60:02d}'

def model3d(slug, alt, num, cap, ar=16/9, orbit=None, hotspots=(), lead=False, label='Interactive 3D', max_w=None, views=None):
    """A rotatable 3D model. hotspots: (position "x y z" in model units, normal "x y z", text) callouts.
    views: [(key, button label, slug, orbit or None, hotspots), ...] puts a switch in the corner that swaps between
    models in the same coordinates (e.g. the outside and a cut-away); the first is shown first, and each has its own labels."""
    views = views or [(None, None, slug, orbit, hotspots)]
    slug, orbit = views[0][2], views[0][3]
    m = MEDIA.get(f'{slug}.glb', {})
    orbit = orbit or m.get('orbit', '-35deg 65deg auto')
    hs, n = '', 0
    for vi, (key, _, _, _, vhot) in enumerate(views):
        for p, nrm, t in vhot:
            n += 1
            tag = (f' data-view="{key}"' + (' hidden' if vi else '')) if key else ''
            tag += ' data-dense' if len(vhot) > 4 else ''   # many labels: on phones they show when their dot is tapped
            hs += f'<button type="button" class="hs" slot="hotspot-{n}" data-position="{p}" data-normal="{nrm}" data-visibility-attribute="visible"{tag}><span>{t}</span></button>'
    total = sum(MEDIA.get(f'{v[2]}.glb', {}).get('bytes', 0) for v in views)
    size = f' · {_mb(total)}' if total else ''
    switch = ''
    if len(views) > 1:
        switch = ('<div class="views" role="group" aria-label="Choose a view">' + ''.join(
            f'<button type="button" data-view="{k}" data-src="{{{{P}}}}media/{s}.glb" data-orbit="{o or MEDIA.get(f"{s}.glb", {}).get("orbit", "auto auto auto")}" '
            f'aria-pressed="{"true" if i == 0 else "false"}">{lab}</button>' for i, (k, lab, s, o, _) in enumerate(views)) + '</div>')
    style = f'--ar: {ar:.3f}' + (f'; max-width: {max_w}px' if max_w else '')
    return (f'<figure class="m3d{" p-lead" if lead else ""}" data-reveal style="{style}"><div class="stage">'
            f'<model-viewer src="{{{{P}}}}media/{slug}.glb" poster="{{{{P}}}}media/{slug}.webp" alt="{esc(alt)}" camera-orbit="{orbit}" '
            f'camera-controls touch-action="pan-y" disable-zoom interaction-prompt="none" auto-rotate auto-rotate-delay="1200" '
            f'rotation-per-second="14deg" shadow-intensity="1" shadow-softness="0.8" environment-image="{{{{P}}}}assets/studio.hdr" exposure="1" '
            f'loading="lazy">{hs}<div class="bar" slot="progress-bar"></div></model-viewer>'
            f'<img class="fallback" src="{{{{P}}}}media/{slug}.webp" alt="{esc(alt)}" loading="lazy">'
            f'<span class="hud hud-tl">{label}{size}</span><span class="hud hud-bl" aria-hidden="true">Drag to rotate</span>{switch}'
            f'<div class="ctl" role="toolbar" aria-label="3D view controls">'
            + _btn('rotate', 'Auto-rotate', 'true') + _btn('in', 'Zoom in') + _btn('out', 'Zoom out')
            + _btn('reset', 'Reset view') + _btn('full', 'Full screen') +
            f'</div></div><figcaption><b>{num}</b>{cap}</figcaption></figure>')

def video(slug, alt, num, cap, loop=False, yt=None, lead=False, label=None, ar=None, max_w=None, poster=None):
    """loop=True: silent clip that plays while on screen (with a pause button).
    Otherwise a player: poster + play button, loads nothing until clicked.
    yt='VIDEO_ID' plays a YouTube video instead (no YouTube code loads until clicked).
    poster='images/x.webp' overrides the poster (e.g. a sharper one than YouTube's thumbnail)."""
    m = MEDIA.get(f'{slug}.mp4', {}) if slug else {}
    ar = ar or (m['w'] / m['h'] if m.get('w') else 16 / 9)
    style = f'--ar: {ar:.3f}' + (f'; max-width: {max_w}px' if max_w else '')
    poster = f'{{{{P}}}}{poster}' if poster else (f'{{{{P}}}}media/{slug}.webp' if slug else f'https://i.ytimg.com/vi/{yt}/hqdefault.jpg')
    if loop:
        label = label or 'Footage'
        inner = (f'<video src="{{{{P}}}}media/{slug}.mp4" poster="{poster}" muted loop playsinline preload="none" aria-label="{esc(alt)}" data-loop></video>'
                 f'<span class="hud hud-tl">{label}</span>'
                 f'<div class="ctl">' + _btn('pause', 'Pause video') + _btn('full', 'Full screen') + '</div>')
        cls, cur = 'vid loop', ''
    else:
        meta = ' · ' + _dur(m['dur']) if m.get('dur') else ''
        label = label or 'Video'
        src = f' data-yt="{esc(yt)}"' if yt else ''
        media_el = '' if yt else f'<video src="{{{{P}}}}media/{slug}.mp4" poster="{poster}" playsinline preload="none" aria-label="{esc(alt)}"></video>'
        inner = (media_el + f'<button type="button" class="start"{src} aria-label="Play video: {esc(alt)}">'
                 + (f'<img src="{poster}" alt="" loading="lazy">' if yt else '')
                 + f'<span class="ring">{_icon("play")}</span><span class="hud hud-bl">Play{meta}</span></button>'
                 f'<span class="hud hud-tl">{label}</span>')
        cls, cur = 'vid', ''
    return (f'<figure class="{cls}{" p-lead" if lead else ""}" data-reveal style="{style}"><div class="stage"{cur}>{inner}</div>'
            f'<figcaption><b>{num}</b>{cap}</figcaption></figure>')

def media(card, hover=True):
    """Card / next-project thumbnail. Roles show the organization logo at rest and the work on hover."""
    t = card['thumb']
    go = '<span class="go">View <span class="arrow">→</span></span>' if hover else ''
    if t['kind'] == 'type':
        inner = f'<div class="media type" aria-hidden="true"><span class="cap">{t["cap"]}</span> <span class="big">{t["big"]}</span>'
    else:
        cls = 'media' + {'cover': '', 'contain': ' contain', 'fit': ' fit'}[t['mode']] + (' tint' if t.get('tint') else '')
        mstyle = f' style="--tint: {t["tint"]}"' if t.get('tint') else ''
        style = f' style="object-position: {t["pos"]}"' if t.get('pos') else ''
        inner = f'<div class="{cls}"{mstyle}><img src="{{{{P}}}}{t["src"]}" loading="lazy"{style} alt="{esc(t["alt"])}">'
    org = card.get('org')
    if org and hover:
        lw = (f' style="--logo-w: {org["logo_w"]}' + (f'; --logo-h: {org["logo_h"]}' if org.get('logo_h') else '') + '"') if org.get('logo_w') else ''
        logo = f'<img class="logo" data-logo src="{{{{P}}}}{org["logo"]}"{lw} alt="{esc(org["name"])}">' if org.get('logo') else ''
        word_cls = 'word sm' if org.get('small') else 'word'
        inner += (f'<div class="org reveal" aria-hidden="true" style="--org-bg: {org["bg"]}; --org-fg: {org.get("fg", "#fff")}">'
                  f'{logo} <span class="{word_cls}">{org["word"]}</span> <span class="sub">{org["sub"]}</span></div>')
    return inner + go + '</div>'

def tags(lst): return '<ul class="tags">' + ''.join(f'<li>{esc(x)}</li>' for x in lst) + '</ul>'

# ---------------------------------------------------------------- personal data (personal/categories.js + gallery.js)
def _js_array(path, name):
    txt = open(os.path.join(OUT, path), encoding='utf-8').read()
    m = re.search(r'window\.' + name + r'\s*=\s*(\[.*\])\s*;', txt, re.S)
    return json.loads(m.group(1)) if m else []

def _slug(t):
    return re.sub(r'^-|-$', '', re.sub(r'[^a-z0-9]+', '-', str(t or 'personal').lower()))

# line icons for gallery tiles without photos, drawn like the site's diagrams
ICONS = {
    'volleyball': '<circle cx="50" cy="50" r="38"/><path d="M50 12c-6 14-6 30 0 38M50 50c-9 6-25 10-38 6M50 50c9 6 17 18 18 32"/><path d="M27 20c10 4 18 14 23 30M88 46c-12 6-26 6-38 4M24 80c4-12 14-24 26-30"/>',
    'basketball': '<circle cx="50" cy="50" r="38"/><path d="M12 50h76M50 12v76"/><path d="M23 23c10 9 15 18 15 27s-5 18-15 27M77 23c-10 9-15 18-15 27s5 18 15 27"/>',
    'music': '<path d="M36 60 H86 a5 5 0 0 1 0 10 H30"/><path d="M30 70 l-6 -3 v6 z"/><path d="M46 60 V70 M80 60 V70"/><path d="M36 60 H24 a11 11 0 0 1 0 -22 H52"/><path d="M52 36.5 C63 36 71 31 78 21 V55 C71 45 63 40 52 39.5"/><path d="M60 39.5 V60"/>',
    'photography': '<rect x="14" y="30" width="72" height="48" rx="6"/><path d="M36 30l5-9h18l5 9"/><circle cx="50" cy="54" r="14"/><circle cx="50" cy="54" r="6"/>',
}

def _icons():
    return ICONS

def personal_data():
    items = [i for i in _js_array('personal/gallery.js', 'PERSONAL_GALLERY') if i.get('src')]
    cats = [dict(c, key=_slug(c.get('key') or c.get('title'))) for c in _js_array('personal/categories.js', 'PERSONAL_CATEGORIES')]
    for it in items:
        k = _slug(it.get('category'))
        if not any(c['key'] == k for c in cats):
            cats.append({'key': k, 'title': it.get('category') or 'Personal', 'blurb': ''})
    for c in cats:
        c['items'] = [it for it in items if _slug(it.get('category')) == c['key']]
        c['live'] = bool(c['items']) or bool(c.get('blurb'))
    return items, cats

ITEMS, CATS = personal_data()
HAS_PERSONAL = any(c['live'] for c in CATS)

def _count(c):
    n = len(c['items'])
    return (f'{n} photo' + ('' if n == 1 else 's')) if n else 'Coming soon'

def _cover(c):
    if not c['items']:
        return None
    if c.get('cover'):
        for it in c['items']:
            if c['cover'] in (it.get('orig') or ''):
                return it
    return c['items'][0]

def _when(it):
    import datetime
    try:
        return datetime.date.fromisoformat(it['taken']).strftime('%b %Y') if it.get('taken') else ''
    except ValueError:
        return ''

def render_personal(P):
    icons = _icons(); tiles = []; secs = []
    for i, c in enumerate(CATS):
        num = f'{i + 1:02d}'
        cov = _cover(c)
        if cov:
            media = f'<img src="{P}{esc(cov["src"])}" alt="" loading="lazy">'
        elif c['key'] in icons:
            media = f'<svg class="ptile-icon" viewBox="0 0 100 100" aria-hidden="true">{icons[c["key"]]}</svg>'
        else:
            media = ''
        cls = 'ptile' + ('' if c['items'] else ' type')
        meta = (f'<div class="ptile-meta"><div class="ptile-top"><span class="num">{num}</span> <span class="n">{_count(c)}</span></div> '
                f'<span class="t">{esc(c["title"])}</span></div>')
        if c['live']:
            tiles.append(f'<a class="{cls}" href="#{c["key"]}"><div class="ptile-media">{media}</div>{meta}</a>')
        else:
            tiles.append(f'<div class="{cls}"><div class="ptile-media">{media}</div>{meta}</div>')
            continue
        label = f'{num} · {_count(c)}' if c['items'] else num
        blurb = f'<p>{esc(c["blurb"])}</p>' if c.get('blurb') else ''
        link = c.get('link') or {}
        if link.get('href'):
            blurb += f'<a class="pill" href="{P}{esc(link["href"])}">{esc(link.get("text") or "More")} <span class="arrow">→</span></a>'
        if c['items']:
            figs = []
            for it in c['items']:
                size = f' width="{it["width"]}" height="{it["height"]}"' if it.get('width') and it.get('height') else ''
                cap = esc(it.get('caption') or '')
                when = _when(it)
                capt = ''
                if cap or when:
                    capt = f'<figcaption>{cap}' + (f'<span class="when">{when}</span>' if when else '') + '</figcaption>'
                figs.append(f'<figure><div class="frame"><a href="{P}{esc(it.get("full") or it["src"])}" data-lightbox="p-{c["key"]}">'
                            f'<img src="{P}{esc(it["src"])}" loading="lazy" alt="{esc(it.get("alt") or it.get("caption") or "")}"{size}></a></div>{capt}</figure>')
            body = '<div class="masonry">' + ''.join(figs) + '</div>'
        else:
            body = '<p class="pcat-soon">Photos coming soon.</p>'
        secs.append(f'<section class="pcat" id="{c["key"]}" data-reveal><div class="pcat-head"><div><p class="label">{label}</p><h2>{esc(c["title"])}</h2></div>'
                    f'<div class="pcat-blurb">{blurb}</div></div>{body}</section>')
    return ''.join(tiles), ''.join(secs)

def render_teaser(P):
    chips = ''.join((f'<a class="pill" href="{P}personal.html#{c["key"]}">{esc(c["title"])}</a>' if c['live'] else
                     f'<a class="pill soon">{esc(c["title"])}</a>') for c in CATS)
    strip = ''.join(f'<a href="{P}{esc(it.get("full") or it["src"])}" data-lightbox="teaser"><img src="{P}{esc(it["src"])}" '
                    f'alt="{esc(it.get("alt") or it.get("caption") or "")}" loading="lazy"></a>' for it in ITEMS[:4])
    return chips, strip

# ---------------------------------------------------------------- for search engines, link previews and AI tools
# Nothing here is visible on the page. Every fact below is also stated in the visible text; keep them in sync.
WHAT_I_DO = 'I design aerospace hardware, draw it up properly with GD&amp;T, check it with FEA, and then help machine it.'
PERSON_ID = SITE + '/#brian'
PERSON = {"@type": "Person", "@id": PERSON_ID, "name": "Brian Yue", "url": SITE + "/", "image": SITE + "/images/portrait.jpg",
          "email": "mailto:" + EMAIL, "jobTitle": "Mechanical engineering student",
          "description": "Mechanical engineering junior at Duke University, working toward a certificate in aerospace engineering.",
          "affiliation": {"@type": "CollegeOrUniversity", "name": "Duke University", "url": "https://duke.edu"},
          "address": {"@type": "PostalAddress", "addressLocality": "Durham", "addressRegion": "NC", "addressCountry": "US"},
          "knowsLanguage": ["English", "Mandarin Chinese"],
          "knowsAbout": ["Mechanical design", "GD&T", "Finite element analysis", "Tolerance analysis", "Aerospace structures", "Machining"],
          "sameAs": [LINKEDIN]}
PERSON_REF = {"@type": "Person", "@id": PERSON_ID, "name": "Brian Yue", "url": SITE + "/"}

def plain(t):
    """Page text without tags or entities, for the machine-readable copies."""
    return html.unescape(re.sub(r'<[^>]+>', '', t)).strip()

def ld(*nodes):
    """A schema.org block (JSON-LD) for the page head."""
    body = json.dumps({"@context": "https://schema.org", "@graph": list(nodes)}, ensure_ascii=False).replace('</', '<\\/')
    return f'<script type="application/ld+json">{body}</script>\n'

def crumbs(*steps):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": n + 1, "name": name, "item": url} for n, (name, url) in enumerate(steps)]}

def project_schema(kind, slug):
    d = P_[slug]
    url = f'{SITE}/{kind}/{slug}'
    sec = ('Work', SITE + '/#work') if kind == 'work' else ('Leadership', SITE + '/#leadership')
    art = {"@type": "Article", "@id": url + '#article', "headline": plain(d['title']), "description": plain(d.get('desc') or d['lede']),
           "url": url, "mainEntityOfPage": url, "author": {"@id": PERSON_ID}, "keywords": [plain(t) for t in d['tags']]}
    if d.get('thumb', {}).get('src'):
        art['image'] = f'{SITE}/{d["thumb"]["src"]}'
    nodes = [crumbs(('Brian Yue', SITE + '/'), sec, (plain(d['card_title']), url)), art, PERSON_REF]
    if slug == 'ttbw':   # the published paper itself
        art['about'] = {"@id": DOI}
        nodes.append({"@type": "ScholarlyArticle", "@id": DOI, "name": plain(d['title']), "author": {"@id": PERSON_ID}, "datePublished": "2026-06",
                      "identifier": {"@type": "PropertyValue", "propertyID": "DOI", "value": DOI.split('doi.org/')[1]}, "url": DOI, "sameAs": DOI,
                      "publisher": {"@type": "Organization", "name": "American Institute of Aeronautics and Astronautics"}})
    return ld(*nodes)


# ---------------------------------------------------------------- shell
def page(title, desc, P, active, main, progress=False, path=None, schema='', share=None):
    def cur(k): return ' aria-current="page"' if active == k else ''
    # 3D models are meshopt-compressed (tools/compress_models.py); the viewer loads this small decoder from our own server
    # The viewer library (~250 KB) loads only when a model comes within ~700px of the screen; until then the
    # pre-rendered poster shows, exactly as it does while a model loads.
    MV = ('<script>self.ModelViewerElement = { meshoptDecoderLocation: "' + P + 'assets/vendor/meshopt_decoder.js" };\n'
          '(function () { var done = false, els = document.querySelectorAll("model-viewer");\n'
          '  function load() { if (done) return; done = true; var s = document.createElement("script"); s.type = "module";'
          ' s.src = "' + P + 'assets/vendor/model-viewer.min.js"; document.head.appendChild(s); }\n'
          '  if (!("IntersectionObserver" in window)) return load();\n'
          '  var io = new IntersectionObserver(function (es) { if (es.some(function (e) { return e.isIntersecting; })) { io.disconnect(); load(); } }, { rootMargin: "700px 0px" });\n'
          '  els.forEach(function (m) { io.observe(m); }); })();</script>\n') if '<model-viewer' in main else ''
    home = '' if active == 'home' else P + 'index.html'
    nav = (f'<a href="{home}#work"{cur("work")}>Work</a>'
           f'<a href="{home}#leadership"{cur("leadership")}>Leadership</a>'
           f'<a href="{P}about.html"{cur("about")}>About</a>'
           f'<a href="{P}personal.html" data-nav="personal"{cur("personal")}{"" if HAS_PERSONAL else " hidden"}>Personal</a>'
           f'<a href="{P}{RESUME}" target="_blank" rel="noopener">Résumé <span class="ext" aria-hidden="true">↗</span></a>')
    menu_links = (f'<a href="{P}index.html"{cur("home")}>Home <span>00</span></a>'
                  f'<a href="{home}#work"{cur("work")}>Work <span>01</span></a>'
                  f'<a href="{home}#leadership"{cur("leadership")}>Leadership <span>02</span></a>'
                  f'<a href="{P}about.html"{cur("about")}>About <span>03</span></a>'
                  f'<a href="{P}personal.html" data-nav="personal"{cur("personal")}{"" if HAS_PERSONAL else " hidden"}>Personal <span>04</span></a>'
                  f'<a href="{P}{RESUME}" target="_blank" rel="noopener">Résumé <span>PDF</span></a>')
    google_verify = f'\n<meta name="google-site-verification" content="{GOOGLE_SITE_VERIFICATION}">' if GOOGLE_SITE_VERIFICATION and path == '' else ''
    canon = '' if path is None else f'\n<link rel="canonical" href="{SITE}/{path}">\n<meta property="og:url" content="{SITE}/{path}">'
    out = f'''<!doctype html>
<html lang="en" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="author" content="Brian Yue">{google_verify}
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#0b0c0d">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Brian Yue">
<meta property="og:image" content="{SITE}/{share or 'images/og-card.png'}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(title)}">
<meta name="twitter:card" content="summary_large_image">{canon}
{schema}<link rel="icon" href="{P}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{P}favicon.ico" sizes="48x48">
<link rel="apple-touch-icon" href="{P}apple-touch-icon.png">
<link rel="preload" href="{P}assets/fonts/geist-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{P}assets/fonts/geist-mono-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{P}assets/site.css">
<script>{HEAD_SCRIPT}</script>
{SPECULATION}
</head>
<body data-base="{P}">
<a class="skip" href="#main">Skip to content</a>
{'<div class="progress" aria-hidden="true"></div>' if progress else ''}
<header class="site-header">
  <div class="wrap bar">
    <a class="brand" href="{P}index.html" aria-label="Brian Yue, home">{BRAND_MARK}<span class="wm">Brian Yue</span></a>
    <nav class="navpill" aria-label="Primary">{nav}</nav>
    <div class="bar-right">
      <button class="pill theme-btn" type="button" aria-label="Switch to light theme" title="Switch to light theme"><svg class="i-sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M4.6 4.6 6 6M18 18l1.4 1.4M2.5 12h2M19.5 12h2M4.6 19.4 6 18M18 6l1.4-1.4"/></svg><svg class="i-moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z"/></svg></button>
      <button class="pill menu-btn" type="button" aria-expanded="false" aria-controls="menu"><span>Menu</span></button>
    </div>
  </div>
</header>
<div class="menu" id="menu" inert>
  <nav aria-label="Menu">{menu_links}</nav>
  <a class="label menu-mail" href="mailto:{EMAIL}">{EMAIL}</a>
</div>

<main id="main">
{main}
</main>

<footer class="site-footer" id="contact">
  <div class="wrap">
    <p class="label" data-reveal>Contact</p>
    <a class="contact-big" href="mailto:{EMAIL}" data-reveal>{EMAIL}</a>
    <div class="actions" data-reveal>
      <button class="pill" type="button" data-copy="{EMAIL}">Copy email <span class="hint"></span></button>
      <a class="pill" href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn <span class="arrow">↗</span></a>
      <a class="pill" href="{P}{RESUME}" target="_blank" rel="noopener">Résumé <span class="arrow">↗</span></a>
    </div>
    <div class="foot-bar">
      <span>© 2026 Brian Yue</span>
      <span data-clock>Durham, NC</span>
      <a href="#main">Back to top ↑</a>
    </div>
  </div>
</footer>

<dialog class="lb" id="lightbox" aria-label="Image viewer">
  <div class="lb-inner"><img alt=""><p class="lb-cap"></p></div>
  <button class="lb-btn" type="button" data-close>Close</button>
  <button class="lb-btn lb-nav lb-prev" type="button" data-step="-1" aria-label="Previous image">‹</button>
  <button class="lb-btn lb-nav lb-next" type="button" data-step="1" aria-label="Next image">›</button>
</dialog>
<script src="{P}assets/site.js"></script>
{MV}</body>
</html>
'''
    return out.replace('<div class="figs"></div>', '').replace('{{P}}', P)

# ---------------------------------------------------------------- the TTBW diagram (reused from the single-page build)
DIAGRAM = open(os.path.join(SCR, 'partials', 'ttbw-diagram.html'), encoding='utf-8').read().strip()

# ---------------------------------------------------------------- projects & leadership
P_ = {}

P_['shear-balance'] = dict(
  kind='work', num='01', cat='Instrument design', year='2026',
  title='Floating-element shear-force balance',
  desc='A floating-element shear-force balance for a subsonic wind tunnel: load path design, a GD&T drawing package, FEA, and a ~$159 carriage-and-rail redesign.',
  card_title='Floating-element shear-force balance',
  lede='Rerouted the load path onto about $159 of catalog parts after test data from a comparable instrument showed friction eroding ~40% of measured shear.',
  tags=['Onshape', 'GD&T', 'FEA', 'Instrumentation'],
  thumb=dict(kind='img', src='images/card-shear-balance.webp', mode='fit', alt='CAD render of the shear-force balance'),
  meta=[('Role', 'Designer, end to end'), ('When', 'June – August 2026'), ('Where', 'Turbulent Shear Flow Lab, NC State'), ('Advisor', 'Dr. Venkat Narayanaswamy')],
  lead=model3d('shear-balance', 'Interactive 3D model of the shear-force balance: a grey tunnel insert plate holding an aluminum frame and a light-blue floating plate, with a small rail, carriage and load cell on the rear face.',
               'Fig. 1', 'The full assembly in 3D. Drag to rotate. The rear face carries the rail, carriage and load cell; turn it over for the flush, flow-facing floating plate. The outer plate is the lab\'s existing tunnel insert, shown for context.',
               lead=True, hotspots=[('0.165 0.051 0.0345', '0 0 -1', 'Rail + carriage'), ('0.040 0.048 0.0425', '0 0 -1', 'Load cell'),
                                    ('0.262 0.024 0.0520', '0 0 -1', 'Floating plate'), ('0.230 0.051 0.0712', '0 0 1', 'Flow surface')]),
glance=[('Constraint', 'Held rigid in 5 degrees of freedom, free to slide in 1'), ('Sensing', 'Uniaxial load cell, single load path'), ('Fits', 'RC4 running and LC2 locational fits (ASME B4.1)'),
          ('Position tolerance', '⌀0.010 in true position (ASME Y14.5)'), ('Material', '6061 aluminum; 16 µin Ra finish on flow surfaces'), ('Comparable instrument', 'Friction eroded ~40% of measured shear'),
          ('Carriage + rail', 'About $159 of off-the-shelf parts'), ('Deliverables', '5-sheet drawing set, BOM')],
  sections=[
    ('challenge', 'The problem', '''<div class="prose"><p>Skin friction is a wall shear stress, and measuring it directly means letting a small element of the wall float free in one direction while holding it still in the other five. Every parallel path that load can take is measurement error. The instrument also had to fit inside a cavity that already existed in the lab's subsonic tunnel wall, so the envelope, the mounting, and the flow-facing surface were fixed before I drew anything.</p></div>'''),
    ('contribution', 'What was mine', '''<p class="contrib">I designed the balance, ran the analysis, and produced the drawing package and the bill of materials. The tunnel hardware, the cavity and the load cell were not mine: I designed into them. The male-female interface I started from was a grad student's design, and the idea of trying a carriage came from him; I chose the carriage and rail and designed them in.</p>'''),
    ('process', 'Getting rid of friction', '''<div class="prose"><p>The hard part is that the plate has to be locked down in five directions and still slide almost freely in the sixth. Anything that holds it in place is also something it can rub against, and any rubbing shows up in the data as shear that isn't really there.</p>
<p>I started from a male-female interface adapted from a grad student's comparable instrument in the lab. Before anything was cut, he told me his test data showed friction in that interface eroding roughly 40% of the measured shear force, and he suggested I try a carriage instead. I took his suggestion, scrapped the interface, found a ball-bearing carriage and rail that fit the cavity, and rerouted the load path onto them, redesigning the mobile plate so the carriage alone supports it. The carriage and rail came to about $159 in catalog parts.</p>
<p>I also made the plate height adjustable. Setting it lower leaves a recess where a viscoelastic layer of varying thickness can be cured in place.</p></div>
<div class="figs">''' + row(fig('images/balance-section-flow.webp', 'Section view along the flow axis showing the floating plate suspended inside the frame.', 'Fig. 2', 'Section along the flow axis. The mobile plate (light blue) floats and passes shear to the load cell only.', 1500, 178, group='balance')) +
      row(fig('images/balance-section-transverse.webp', 'Section view across the flow axis showing the carriage on its rail beneath the plate.', 'Fig. 3', 'Section along the transverse axis. The carriage and rail fix five degrees of freedom and leave the flow axis free.', 1068, 380, group='balance')) + '</div>'),
    ('outcome', 'The drawings', '''<div class="prose"><p>I modeled the assembly in Onshape, checked it under test loads with SolidWorks FEA, and delivered a five-sheet manufacturing drawing package and a bill of materials with vendor part numbers and unit costs.</p>
<p>I gave the mating surfaces ASME B4.1 fit classes, put a ⌀.010 true-position tolerance on the M4 pattern that holds the non-contact gap around the mobile plate, and called out a 16 Ra finish on the flow-facing surfaces, because roughness there would change the quantity being measured. I chose those numbers by weighing what a university machine shop can hold against what the instrument needs.</p>
<p>I kept custom fabrication to a minimum. Only two of the five parts start from raw stock, and the other three are catalog or existing lab parts with features added.</p></div>
<div class="figs" data-reveal>
  <div class="sheets-head"><span class="label">Drawing package</span><span class="label">5 sheets · August 2026 · click to enlarge · <a class="link" href="{{P}}drawings/shear-balance-drawing-package.pdf" target="_blank" rel="noopener">PDF ↗</a></span></div>
  <div class="sheets">
    <a href="{{P}}images/dwg-1-panel-frame-2600.webp" data-lightbox="sheets" data-caption="Sheet 1 of 5 · Panel frame · 6061 Al, from stock. Click the drawing to zoom."><div class="frame"><img src="{{P}}images/dwg-1-panel-frame.webp" width="1000" height="773" loading="lazy" alt="Drawing sheet 1: panel frame"></div><span class="s-t">1 · Panel frame</span><span class="s-d">6061 Al, from stock</span></a>
    <a href="{{P}}images/dwg-2-panel-2600.webp" data-lightbox="sheets" data-caption="Sheet 2 of 5 · Panel · 6061 Al, from stock. Click the drawing to zoom."><div class="frame"><img src="{{P}}images/dwg-2-panel.webp" width="1000" height="773" loading="lazy" alt="Drawing sheet 2: panel"></div><span class="s-t">2 · Panel</span><span class="s-d">6061 Al, from stock</span></a>
    <a href="{{P}}images/dwg-3-l-bracket-2600.webp" data-lightbox="sheets" data-caption="Sheet 3 of 5 · L-bracket · Modified catalog part. Click the drawing to zoom."><div class="frame"><img src="{{P}}images/dwg-3-l-bracket.webp" width="1000" height="773" loading="lazy" alt="Drawing sheet 3: L-bracket"></div><span class="s-t">3 · L-bracket</span><span class="s-d">Modified catalog part</span></a>
    <a href="{{P}}images/dwg-4-sidewall-mounting-plate-2600.webp" data-lightbox="sheets" data-caption="Sheet 4 of 5 · Mounting plate · Modified lab hardware. Click the drawing to zoom."><div class="frame"><img src="{{P}}images/dwg-4-sidewall-mounting-plate.webp" width="1000" height="773" loading="lazy" alt="Drawing sheet 4: sidewall mounting plate"></div><span class="s-t">4 · Mounting plate</span><span class="s-d">Modified lab hardware</span></a>
    <a href="{{P}}images/dwg-5-carriage-rail-2600.webp" data-lightbox="sheets" data-caption="Sheet 5 of 5 · Carriage rail · Modified catalog part. Click the drawing to zoom."><div class="frame"><img src="{{P}}images/dwg-5-carriage-rail.webp" width="1000" height="773" loading="lazy" alt="Drawing sheet 5: carriage rail"></div><span class="s-t">5 · Carriage rail</span><span class="s-d">Modified catalog part</span></a>
  </div>
</div>'''),
    ('reflection', 'What I took away', '''<div class="prose"><p>I came out of this a lot more comfortable with GD&amp;T. Before, I mostly knew the symbols. For a full drawing package I had to pick fit classes out of ASME B4.1, set up datums and position tolerances to Y14.5, and be able to explain why every callout was there.</p>
<p>It also showed me how much the drawings matter. Nobody at the machine shop was going to call me and ask what I meant, so anything I left off the page just wasn't going to end up on the part.</p>
<p>Honestly, the most useful thing that happened on this project wasn't something I did. The grad student's friction data showed up before anything was cut, so switching interfaces cost me a redesign instead of a rebuild. Next time I'll go looking for data on similar hardware before I commit to a load path.</p></div>'''),
    ('skills', 'Skills', tags(['Onshape', 'SolidWorks Simulation', 'GD&T (ASME Y14.5)', 'Fits (ASME B4.1)', 'Tolerance analysis', 'Load path design', 'DFM', 'BOM'])),
  ])

P_['forward-closure'] = dict(
  kind='work', num='02', cat='Flight hardware', year='2025–',
  title='Unified forward closure', card_title='Unified forward closure',
  lede='Three solid rocket motor closures merged into one flight part.',
  tags=['SolidWorks FEA', 'Lathe', 'Mill', 'Seals'],
  thumb=dict(kind='img', src='images/closure-machined.webp', mode='cover', pos='50% 60%', alt='Partially machined forward closure'),
  meta=[('Role', 'Drove the redesign'), ('When', 'August 2025 – present'), ('Team', 'Duke Aero, Solid Propulsion (member since August 2024)'), ('Status', 'Flown')],
  lead=lead('images/closure-machined.webp', 'A partially machined aluminum forward closure on a shop bench, with two eye bolts threaded into its face and radial ports around its side.',
            'Fig. 1', 'Forward closure, partially machined.', 1600, 1200, mode='cover', group='closure', pos='50% 58%'),
  glance=[('Consolidation', '3 closures → 1'), ('Part count', '−67%'), ('Machining setups', 'Two fewer'), ('Ports', 'Hydrostatic + hot fire merged, sealed for flight'),
          ('Min. factor of safety', 'About 11 (preliminary design)'), ('Processes', 'Lathe, drill press, mill')],
  sections=[
    ('challenge', 'Three closures for one motor', '''<div class="prose"><p>We were machining three separate forward closures for one solid rocket motor: one for the hydrostatic proof test, one for static hot fire, and one for flight. That meant three parts and three machining setups for every motor, and two of those closures were done after one use.</p></div>'''),
    ('contribution', 'What was mine', '''<p class="contrib">I drove the redesign, modeled the closure, ran the analysis, and evaluated the fasteners and seals. I shared the machining with teammates. The thermal and mechanical loads came from our team lead by way of OpenRocket, and teammates produced the final drawings.</p>'''),
    ('process', 'Merging the ports', '''<div class="prose"><p>Going from three closures to one cut the part count by 67% and got rid of two machining setups.</p>
<p>Most of the work was figuring out what each version really needed. The ports were the tricky part. The test closures need fill and instrumentation ports, and for flight you'd rather have no holes at all. I merged the hydrostatic and hot fire ports into one port that gets sealed for flight, so the same part works for all three without weakening the flight version.</p>
<p>I modeled it in Onshape, ran SolidWorks Simulation on a preliminary design to check factor of safety under flight loads, and ran a trade study comparing fastener patterns and seal configurations against the combustion chamber's specified thermal and mechanical loads and our assembly constraints, weighing manufacturability throughout. Duke Aero ultimately scrapped the sealing solution that came out of that study, so it isn't part of what flew, but the evaluation behind it was my work.</p></div>
<div class="figs">''' + model3d('closure', 'Interactive 3D model of the aluminum forward closure: a thick disc with a central bore, holes in its face, and radial ports around its side.', 'Fig. 2', 'The closure that flew, as modeled in Onshape. Drag to rotate, or zoom in on the ports.', max_w=820) + row(fig('images/closure-section.webp', 'Half-section CAD view of the closure showing the bore, seal grooves, and threaded holes.', 'Fig. 3', 'Section view of the final design.', 685, 619, group='closure'),
                       fig('images/closure-port.webp', 'Section through the closure showing an L-shaped internal passage from the face to the side port.', 'Fig. 4', 'Section through the merged hydrostatic / hot fire port.', 696, 450, group='closure')) + '</div>'),
    ('outcome', 'Hot fire and flight', '''<div class="prose"><p>My teammates and I machined the final parts on a lathe, drill press, and mill. The closure went through the April 2026 static hot fire, and the motor flew.</p>
<p>That was the first time something I'd worked on had flown. I'd watched the launches of the Mars rovers and Artemis II in earnest, and seeing something I worked on actually fly and come back down made all of that feel a lot closer than I'd thought.</p></div>
<div class="figs"><div class="row" data-reveal style="max-width: 420px">''' + fig('images/closure-hotfire.webp', 'A solid rocket motor firing vertically on a test stand in a green field, its purple and orange plume rising into the sky.', 'Fig. 5', 'Static hot fire, April 2026, with the unified closure on the motor.', 1100, 1956, mode='cover', group='closure') + '</div></div>'),
    ('reflection', "What I'd change", '''<div class="prose"><p>The minimum factor of safety came out around 11, which is not a good number. It means the geometry was set by available stock, machinability, and handling rather than by load, and on a weight-critical vehicle that is mass we'd want back. I'd also verify the chamber pressure independently instead of taking it downstream of someone else's model, since every number after it depends on it.</p>
<p class="next-note">Next: researching head-end ignition ahead of a two-stage vehicle next year.</p></div>
<div class="figs">''' + row(fig('images/closure-fos.webp', 'SolidWorks factor-of-safety plot of the closure, mostly red, with a minimum factor of safety of 11.', 'Fig. 6', 'FEA on a preliminary design. Minimum FOS = 11.', 1400, 794, group='closure')) + '</div>'),
    ('skills', 'Skills', tags(['Onshape', 'SolidWorks Simulation (FEA)', 'Fastener & seal trade study', 'Pressure vessel design', 'Lathe', 'Mill', 'Drill press', 'DFM'])),
  ])

# The 53 references in AIAA 2026-4344, counted from the published reference list.
# Types: journal articles; conference papers ("Proceedings of ..."); NASA/CR and NASA TM
# reports plus workshop presentations; one set of MIT lecture notes (2002).
SRC_YEARS = {2002: 1, 2012: 2, 2013: 0, 2014: 0, 2015: 3, 2016: 1, 2017: 0, 2018: 2, 2019: 2,
             2020: 4, 2021: 4, 2022: 7, 2023: 8, 2024: 12, 2025: 7}
SRC_TYPES = [('Conference papers', 28), ('Journal articles', 18), ('Reports &amp; presentations', 6), ('Lecture notes', 1)]
assert sum(SRC_YEARS.values()) == 53 and sum(n for _, n in SRC_TYPES) == 53

def srcchart(num):
    ymax, tmax = 12, max(n for _, n in SRC_TYPES)
    years = list(SRC_YEARS)
    major = {2002, 2012, 2016, 2020, 2024}
    cols, xs = [], []
    for i, (y, n) in enumerate(SRC_YEARS.items()):
        tip = f'{y} · {n} source{"" if n == 1 else "s"}'
        edge = ' start' if i == 0 else (' end' if i >= len(years) - 2 else '')
        peak = f'<b class="sc-v">{n}</b>' if n == ymax else ''
        cols.append(f'<div class="sc-col{edge}" tabindex="0" style="--v:{n}" data-tip="{tip}" aria-label="{tip}"><i></i>{peak}</div>')
        xs.append(f'<span class="{"" if y in major else "minor"}">{y}</span>')
        if y == 2002:
            cols.append('<div class="sc-gap" aria-hidden="true"></div>')
            xs.append('<span class="sc-gap" aria-hidden="true"></span>')
    ticks = ''.join(f'<span class="sc-tick" style="--t:{t}"><em>{t}</em></span>' for t in (0, 4, 8, 12))
    rows = ''.join(f'<div class="sc-row"><span class="sc-k">{k}</span><span class="sc-track"><i style="--v:{n}"></i><b>{n}</b></span></div>' for k, n in SRC_TYPES)
    t_year = ''.join(f'<tr><th scope="row">{y}</th><td>{n}</td></tr>' for y, n in SRC_YEARS.items() if n)
    t_type = ''.join(f'<tr><th scope="row">{k}</th><td>{n}</td></tr>' for k, n in SRC_TYPES)
    return f'''<div class="figs" data-reveal><figure class="srcchart" style="--ymax:{ymax};--tmax:{tmax}">
  <div class="sc-grid">
    <div class="sc"><p class="sc-h" aria-hidden="true">By publication year</p>
      <div class="sc-plot" aria-hidden="true">{ticks}<div class="sc-cols">{''.join(cols)}</div></div>
      <div class="sc-x" aria-hidden="true">{''.join(xs)}</div></div>
    <div class="sc"><p class="sc-h" aria-hidden="true">By type</p>
      <div class="sc-rows" aria-hidden="true">{rows}</div></div>
  </div>
  <table class="sr-only"><caption>Sources by publication year</caption><thead><tr><th scope="col">Year</th><th scope="col">Sources</th></tr></thead><tbody>{t_year}</tbody></table>
  <table class="sr-only"><caption>Sources by type</caption><thead><tr><th scope="col">Type</th><th scope="col">Sources</th></tr></thead><tbody>{t_type}</tbody></table>
  <figcaption><b>{num}</b>All 53 sources in the review, counted from the paper's reference list. Most were published in 2020 or later.</figcaption>
</figure></div>'''

P_['ttbw'] = dict(
  kind='work', num='03', cat='Research · publication', year='2025–26',
  title='An Overview of Transonic Truss-Braced Wing Technology', card_title='Transonic truss-braced wing review',
  lede='Sole-author AIAA paper synthesizing 53 sources on what stands between the configuration and service.',
  tags=['AIAA 2026-4344', 'Aerostructures', 'Certification'],
  thumb=dict(kind='img', src='images/aiaa-foyer.webp', mode='cover', pos='65% 50%', alt='Brian Yue at the AIAA AVIATION Forum'),
  meta=[('Role', 'Sole author, presenter'), ('When', 'April 2025 – June 2026'), ('Advisor', 'Dr. Earl H. Dowell'), ('Venue', 'AIAA AVIATION Forum 2026')],
  lead='<figure class="p-lead" data-reveal>' + DIAGRAM + '<figcaption><b>Fig. 1</b>Why the strut matters. Schematic drawn for this page, not to scale; the moment curves come from a simple beam model, not from the paper.</figcaption></figure>',
  glance=[('Paper', f'<a href="{DOI}" target="_blank" rel="noopener">AIAA 2026-4344</a>'), ('Venue', 'AIAA AVIATION Forum, San Diego, June 8–12, 2026'),
          ('Sources', '53, from NASA, Boeing, academia, and international groups'), ('Slides', '<a href="{{P}}docs/aiaa-2026-4344-slides.pdf" target="_blank" rel="noopener">26-slide talk deck (PDF)</a>'), ('Funding', 'Bellman Gift Travel Grant, $1,747')],
  sections=[
    ('challenge', 'The question', '''<div class="prose"><p>A transonic truss-braced wing uses an external strut to carry part of the bending load, which lets the wing be much thinner and longer than a cantilever wing of the same weight. The aerodynamic case is strong, but it is fundamentally an aerostructural problem: the benefit of the ultra-high aspect ratio only pays off if the fuel savings survive the structural penalties that come with it.</p>
<p>I wanted to know what still stands between the configuration and service. A thorough summary of NASA-led work already existed; no review had pulled in the research from outside it.</p></div>'''),
    ('contribution', 'What was mine', '''<p class="contrib">Sole author. I reviewed and synthesized the literature, wrote the paper, and presented it at the 2026 AIAA AVIATION Forum in San Diego, with travel funded by a departmental grant. Dr. Dowell advised.</p>
<div class="figs">''' + row(fig('images/aiaa-sign.webp', 'Brian Yue in a navy suit and conference badge, standing in front of the AIAA AVIATION 2026 expo-hours sign.', 'Fig. 2', 'At AIAA AVIATION 2026 in San Diego, June 8–12.', 960, 1280, mode='cover', group='ttbw'),
                       fig('images/aiaa-foyer.webp', 'Brian Yue leaning on large blue AIAA letters in the conference foyer.', 'Fig. 3', 'Between sessions in the conference foyer.', 1280, 960, mode='cover', group='ttbw'),
                       fig('images/aiaa-logo.webp', 'Brian Yue standing beside a large AIAA logo display.', 'Fig. 4', 'The forum where I presented AIAA 2026-4344.', 1280, 960, mode='cover', group='ttbw', pos='60% 50%')) + '</div>'),
    ('process', 'Reading 53 sources', '''<div class="prose"><p>I worked through 53 sources from NASA, Boeing, and academic and international groups and organized them by discipline: aerodynamics, low-speed aerodynamics, structures and fatigue, aeroelasticity, sizing and MDO, aeroacoustics, icing, simulation, and systems integration. For each, I tracked what has been demonstrated and what is still open.</p></div>
<div class="figs">''' + row(fig('images/ttbw-paper.webp', 'Title and abstract of the paper An Overview of Transonic Truss-Braced Wing Technology by Brian Y. Yue.', 'Fig. 5', 'First page of AIAA 2026-4344.', 1100, 1025, group='ttbw'),
                       fig('images/ttbw-slide-title.webp', 'Title slide: An Overview of Transonic Truss-Braced Wing Technology, Brian Yue, AIAA AVIATION, 9 June 2026.', 'Fig. 6', 'Title slide from my talk. <a class="link" href="{{P}}docs/aiaa-2026-4344-slides.pdf" target="_blank" rel="noopener">Full 26-slide deck (PDF) ↗</a>', 1920, 1080, mode='cover', group='ttbw')) + '</div>' + srcchart('Fig. 7')),
    ('outcome', "What's still in the way", '''<div class="prose"><p><strong>Certification.</strong> The configuration is novel enough that the usual means of compliance don't transfer. Comparative analysis can't be relied on for icing because there is no operational history to compare against, and current icing simulation tools aren't validated for TTBW certification.</p>
<p>On noise, the baseline configuration clears FAA Stage 4 by about 23 EPNdB cumulative, but its sideline margin under Stage 5 is only 2.9 EPNdB, thin enough to be flagged as a certification risk even if modeling bias may explain part of it.</p>
<p><strong>Systems integration.</strong> The thin, high-aspect-ratio wing that makes the configuration efficient leaves little room for fuel, so proposals move tanks into the fuselage and struts, at some cost in L/D. Engine placement, the wing-fuselage junction, and control-surface layout get pulled along with it.</p></div>
<div class="figs">''' + row(fig('images/ttbw-noise-margins.webp', 'Chart of cumulative noise margin against certification year, with FAA Stage 3, 4, and 5 limits and TTBW predictions near minus 20 EPNdB.', 'Fig. 8', 'Cumulative noise margins vs. FAA limits. Figure by June et al. (2022), not my work; reproduced with citation in my review as Fig. 15.', 753, 324, group='ttbw'),
                       fig('images/ttbw-control-layouts.webp', 'Five candidate wing planforms with different arrangements of Krueger flaps, spoilers, flaps, ailerons, and flaperons; planform 4 is marked final.', 'Fig. 9', 'Control-surface layouts studied for the TTBW. Figure by Harrison et al. (2020), not my work; reproduced with citation as Fig. 16.', 851, 509, group='ttbw')) + '</div>'),
    ('reflection', 'The Q&amp;A', '''<div class="prose"><p>I rehearsed the talk more than a hundred times over three months and prepared answers for every question I could think of. Then a room of engineers who had spent their careers on this configuration asked about details I had never considered, used terms I had never heard, and questioned specifics of studies I had overlooked. I couldn't answer a single question.</p><p>After the session I tracked down the people who had asked, including two authors I had cited, and asked them to explain what they meant and how they had approached their studies. I'm still in touch with some of them. Walking up to them afterward was more uncomfortable than the Q&amp;A itself, and it was worth more than all hundred rehearsals.</p>
<p>At the forum I also sat in on technical panels and plenaries, met engineers on the expo floor, and joined the Rising Leaders speed-mentoring session.</p><p>The topic I keep coming back to is certification. With something this new, part of the engineering is figuring out how you'd even prove it's safe.</p></div>'''),
    ('skills', 'Skills', tags(['Literature synthesis', 'Technical writing', 'Aerodynamics', 'Aeroelasticity', 'MDO', 'Aeroacoustics', 'Conference presentation'])),
  ])

P_['happy-meal'] = dict(
  kind='work', num='03', cat='Product design · injection molding', year='2025',
  title='Celebration of Imagination: a Happy Meal train', card_title='Modular Happy Meal train',
  lede='A modular, injection-moldable toy train: kids swap the snap-fit heads to build it however they like, at $0.31 a unit.',
  tags=['Onshape', 'Modular design', 'DFM'],
  thumb=dict(kind='img', src='images/card-toy.webp', mode='cover', alt='Three 3D-printed train heads on a workbench'),
  meta=[('Role', 'Design engineer, most of the CAD'), ('When', 'Spring 2025'), ('Team', '3 people'), ('Shown at', 'Duke 2025 Toy Fair')],
  lead=lead('images/toy-heads.webp', 'Three 3D-printed train heads, orange, green, and purple, lined up on a workbench.',
            'Fig. 1', 'The three swappable train heads: standard, subway, and bullet.', 1600, 1200, mode='cover', group='toy', pos='50% 62%'),
  glance=[('Brief', 'Injection-moldable, mass-producible Happy Meal toy'), ('Production material', 'PETG (prototypes in PLA)'), ('Unit cost', '$0.31 in PETG'),
          ('Critical fit', 'Shaft collar bore ⌀10.11 ±0.01 mm on a ⌀10.16 mm axle'), ('Mate tolerance', '5.00 ±0.05 mm, head to chassis'), ('Safety', 'Passes the 1.25-inch choke-tube test')],
  sections=[
    ('challenge', 'The brief', '''<div class="prose"><p>Design a McDonald's Happy Meal toy that is attractive and cheap, can be injection molded, and can be mass-produced. The memo to the client weighed practicality, sustainability, safety, cost, ease of use, and looks, and the toy had to be safe for children aged 4 to 8, which means nothing small enough to choke on, even after a child takes it apart.</p></div>'''),
    ('contribution', 'Who did what', '''<p class="contrib">Three-person team with Saina Srivastava and Mariangle Mendez, all three of us working as engineers. I modeled most of the toy in Onshape. We brainstormed, scored concepts, and 3D-printed prototypes together, and co-wrote the technical memo. For the Duke 2025 Toy Fair, I made the toy's video.</p>'''),
    ('process', 'From jet to train', '''<div class="prose"><p>Brainstorming started wide; an early favorite was a carrier jet with Toy Story soldiers. We narrowed the field with a weighted Pugh matrix that favored price above everything else, and the plain train won.</p></div>
<div class="figs" data-reveal><div class="glance" style="margin:0"><dl>
  <div><dt>Weights</dt><dd>Price 0.40 · Fun 0.30 · Safety 0.15 · Durability 0.15</dd></div>
  <div><dt>Train</dt><dd><strong>+0.55</strong>, selected</dd></div>
  <div><dt>Train with carriage</dt><dd>−0.10</dd></div>
  <div><dt>Plane</dt><dd>−0.55</dd></div>
</dl></div></div>
<div class="prose" style="margin-top:28px"><p>We split the train into a head, a chassis, and wheels. The head slides onto the chassis along a horizontal male/female mate, so it can't pop off upward during play but a child can swap it with little force. Shaft collars press onto the axles so the wheels can never come off. Every part extrudes along one axis to keep it injection-moldable, and the head and chassis are solid so they survive drops.</p>
<p>Our first prints didn't fit. The 3D printers hold about 0.1 mm, looser than the fits we had designed, so the head and chassis mated badly. We opened up the tolerances in the CAD for the printed prototypes, and because we had started CAD early, there was time to reprint.</p></div>
<div class="figs">''' + row(fig('images/toy-sketch-1.webp', 'Hand sketch of early concepts.', 'Fig. 2', 'Early concept sketch.', 900, 1193, group='toy'),
                       fig('images/toy-sketch-2.webp', 'Hand sketch of the train with rough dimensions in centimeters.', 'Fig. 3', 'Sizing sketch, 5 × 4 × 2.5 cm.', 900, 1193, group='toy'),
                       fig('images/toy-exploded.webp', 'Onshape exploded view of the train: top, head, mate, chassis, axle, wheel, and shaft collar.', 'Fig. 4', 'My exploded assembly in Onshape.', 889, 604, group='toy')) + model3d('toy-head', 'Interactive 3D model of the standard train head: a boiler with a smokestack and a cab, on a flat base that slides onto the chassis.', 'Fig. 5', 'The standard head in 3D, modeled in Onshape. Drag to rotate. The flat base is its half of the mate: every head slides onto the same chassis, so kids can swap and rebuild the train however they like.', max_w=820) + '''</div>'''),
    ('outcome', 'Choke tests and cost', '''<div class="prose"><p>Every detachable piece passed the choke-tube test in every orientation. The train is modular: three heads (standard, subway, and bullet) share one mate, so kids can swap them onto the chassis and rebuild the train however they like, and they work as collectibles. We only built three, but any new head drawn on the same mate would fit, so there's really no limit to how many designs there could be. In production PETG, the toy comes to $0.31 a unit, with one 100-ton press per head design running 100,000 units a week. We presented it at the Duke 2025 Toy Fair.</p>
<p>We put the tightest tolerance where safety needed it. The shaft collar bore is ⌀10.11 ±0.01 mm on a ⌀10.16 mm axle, a press fit that keeps the wheels on for good. The head mate is looser, at ±0.05 mm, since kids are supposed to pull the heads off.</p></div>
<div class="figs">''' + row(fig('images/toy-choke.webp', 'The train head and chassis resting on top of a choke test tube, too large to fall in.', 'Fig. 6', 'Passing the choke-tube test.', 1000, 1333, group='toy'),
                       fig('images/toy-final.webp', 'Orange 3D-printed train head mounted on a green chassis.', 'Fig. 7', 'Final head on its chassis, before wheels.', 1000, 1333, group='toy'),
                       fig('images/toy-section.webp', 'Cross-section of the train head CAD model showing it is solid.', 'Fig. 8', 'Section through the head: solid, for drop strength.', 1200, 934, group='toy')) +
      row(fig('images/toy-drawing-head.webp', 'Dimensioned drawing of a train head with 5.00 ±0.05 mm mate callouts.', 'Fig. 9', 'Toleranced drawing of one train head.', 1600, 689, group='toy'))
      + row(fig('images/toy-poster-1.webp', 'Toy Fair poster panels: an annotated photo of the orange train head on a green chassis, future plans for carriages and more heads, and a Celebration of Imagination title panel.', 'Fig. 10', 'Our Toy Fair poster, outside…', 936, 442, group='toy'),
            fig('images/toy-poster-2.webp', 'Toy Fair poster panels: train facts with photos of the heads, a safety panel showing the head too wide for the choke tube, and customer reviews.', 'Fig. 11', '…and inside. Designed by Saina Srivastava and Mariangle Mendez. Click to read it.', 936, 442, group='toy')) + '''</div>'''),
    ('reflection', 'Looking back', '''<div class="prose"><p>Starting early saved us. We had most of the CAD done before spring break, so when the first prints didn't fit we still had time to fix the tolerances and reprint instead of settling. I also liked how much that one mate did for us: it keeps the head on, lets kids swap it, and it's still easy to injection mold.</p></div>'''),
    ('skills', 'Skills', tags(['Onshape', 'Modular design', 'Pugh matrix', 'Tolerance analysis', 'Design for injection molding', '3D printing', 'Cost analysis', 'Technical memo'])),
  ])

P_['playseat'] = dict(
  kind='work', num='04', cat='Assistive device', year='2024',
  title='Accessible PlaySeat', card_title='Accessible PlaySeat',
  lede='A mobile play seat for a three-year-old, where one fit test moved the wheels and every requirement got a pass/fail test.',
  tags=['User testing', 'Fabrication', 'Requirements'],
  thumb=dict(kind='img', src='images/playseat-iso.webp', mode='cover', pos='45% 55%', alt='The finished PlaySeat with its tray'),
  meta=[('Role', 'Seating structure, fabrication'), ('When', 'September – December 2024'), ('Team', 'Team P-Play, 4 people · EGR 101'), ('Advisor', 'Dr. George Delagrammatikas')],
  lead=lead('images/playseat-iso.webp', 'The finished PlaySeat outdoors: a padded seat with a five-point harness on a white base, a clamp-on tray, a large three-spoke side wheel, and a black faux carbon-fiber front wing over the leg padding.',
            'Fig. 1', 'The finished chair, with its clamp-on tray.', 2000, 1500, mode='cover', group='playseat', pos='50% 58%'),
  glance=[('Timeline', '11 weeks, concept to delivery'), ('Verification', 'Fit test with client and caregivers; six pass/fail tests against target values, one by proxy'),
          ('Change from testing', 'Drive wheels moved forward, rear casters added'), ('Weight', '15.72 lb (target 20 lb or less)'),
          ('Materials', 'Polycarbonate base, acrylic spoilers with carbon-fiber vinyl, 3D-printed PLA cane mount'), ('Processes', 'Laser cutting, acrylic bending, manual machining')],
  sections=[
    ('challenge', 'Who it was for', '''<div class="prose"><p>A three-year-old with spinal conditions needed more upper-body support than any wheelchair on the market gave him, and without it he couldn't play with the other kids in his classroom. We had eleven weeks to find out what he and his caregivers actually needed, turn that into requirements we could measure, build to them, and test every one.</p>
<p>The chair had to let him reach the ground to play with toys on the floor, right himself after leaning, move on his own and get over obstacles, keep up with his peers, and be something he actually enjoyed sitting in.</p></div>'''),
    ('contribution', 'What was mine', '''<p class="contrib">I designed and fabricated the seating structure, and shared requirements elicitation and verification testing with my teammates Anna Karius, Ethan Liao, and Julia Morgan.</p>'''),
    ('process', 'From sketch to fit test', '''<div class="prose"><p>We brainstormed about twenty concepts, cut them down to six, and scored those in a weighted Pugh matrix where mobility counted the most. Solution 8 won with 4.65, against 3.7 for the next best: a race-car seat whose bottom snaps in, with an adjustable headrest, a folding cane, and a lap tray.</p></div>
<div class="figs">''' + row(fig('images/playseat-sketch-8.webp', 'Hand sketch of Solution 8: a race-car style seat with a spoiler, an adjustable headrest, a foldable cane, and a seat that snaps in.', 'Fig. 2', 'Solution 8, the one we picked.', 672, 667, group='playseat'),
                       fig('images/playseat-sketch-12.webp', 'Hand sketch of Solution 12: an upright chair with two support straps, a removable leather seat, and large wheels.', 'Fig. 3', 'Solution 12, the runner-up.', 600, 554, group='playseat'))
      + row(fig('images/playseat-pugh.webp', 'Pugh matrix scoring six solutions on mobility, weight, durability, adjustability, aesthetics, and ease of cleaning; Solution 8 scores highest at 4.65.', 'Fig. 4', 'Our Pugh matrix. Mobility carried the most weight, at 0.3.', 1800, 808, group='playseat')) + '''</div>
<div class="prose" style="margin-top:28px"><p>Prototype #1 was cardboard, and #2 was the first real chair. Between them they showed us a weak wheel connection, a spoiler that was too long, wheels that were too small, a seat base that was hard to get out, exposed metal, and missing casters.</p></div>
<div class="figs">''' + row(fig('images/playseat-proto-1.webp', 'Cardboard mock-up of the seat with a tall back, cardboard side wheels, and a flat base.', 'Fig. 5', 'Prototype #1, in cardboard.', 550, 935, mode='cover', group='playseat'),
                       fig('images/playseat-proto-2.webp', 'The second prototype: a white booster highchair with a patterned seat cover, a tray, and a large side wheel, on a lab bench.', 'Fig. 6', 'Prototype #2, the first real chair.', 799, 935, mode='cover', group='playseat')) + '''</div>
<div class="prose" style="margin-top:28px"><p>We started from a booster highchair with a removable base and built around it: a five-point harness and foam padding for support, side wheels he can push himself, front casters so it turns in place, a cane attachment so caregivers can push him, and a clamp-on tray. He loves Formula 1, so we also gave it a faux carbon-fiber spoiler and front wing. Not looking like medical equipment became one of our requirements.</p>
<p>A prototype fit test, our first validation against the real user, showed he couldn't reach the push rims. We'd written that requirement down and still gotten it wrong. We moved the drive wheels forward, which fixed the reach but shifted the center of gravity, so we added rear casters to balance it. That's why the final chair has casters front and back.</p></div>
<div class="figs">''' + row(fig('images/playseat-wheel.webp', "Close-up side view of the final chair's large three-spoke wheel, footrest, and small front caster.", 'Fig. 7', 'Three-spoke side wheel he propels himself, and a front caster for turning in place.', 1400, 965, group='playseat'),
                       fig('images/playseat-rear.webp', 'Rear view of the chair: a black faux carbon-fiber spoiler bolted across the seat back, and a grey mount holding a black cane.', 'Fig. 8', 'Rear view: the faux carbon-fiber spoiler and the cane mount.', 1200, 1600, mode='cover', group='playseat')) + '</div>'),
    ('outcome', 'Testing every requirement', '''<div class="prose"><p>We verified the finished chair against every requirement with a target value. All six passed: five directly, and durability by proxy, since two years of service can't be tested in eleven weeks. We delivered the chair to the client at the end of the build.</p></div>
<div class="figs">''' + row(fig('images/playseat-car63.webp', "The finished chair parked next to Duke Motorsports' Formula SAE car, number 63, with a helmeted driver in the car, outside Duke's engineering buildings.", 'Fig. 9', "The finished chair next to Duke Motorsports' car 63. He loves Formula 1, hence the wings and the spoiler.", 1500, 1125, mode='cover', group='playseat')) + '''</div>
<div class="figs" data-reveal><div class="vtable-wrap"><table class="vtable">
  <thead><tr><th scope="col">Criterion</th><th scope="col">Target</th><th scope="col">Test</th><th scope="col">Result</th></tr></thead>
  <tbody>
    <tr><th scope="row">Safety</th><td data-label="Target">No reachable gaps of 0.6 in (15 mm) or more</td><td data-label="Test">Measured every gap he could reach</td><td data-label="Result"><span class="pass">Pass</span> None 0.6 in or larger</td></tr>
    <tr><th scope="row">Support</th><td data-label="Target">Holds his head 80–100° from the ground</td><td data-label="Test">He leaned away from vertical and tried to return upright</td><td data-label="Result"><span class="pass">Pass</span> Stayed upright</td></tr>
    <tr><th scope="row">Mobility</th><td data-label="Target">10 ft or more in 20 s</td><td data-label="Test">Pushed across carpet, tile, concrete, and over toys</td><td data-label="Result"><span class="pass">Pass</span> All surfaces</td></tr>
    <tr><th scope="row">Aesthetics</th><td data-label="Target">A rating of 4 or more from him</td><td data-label="Test">He rated it on a scale he set himself</td><td data-label="Result"><span class="pass">Pass</span> 4, and visibly enjoyed it</td></tr>
    <tr><th scope="row">Durability</th><td data-label="Target">2 or more years of service</td><td data-label="Test">Verified by proxy: drop tests up to 4 ft, the most severe case we could run in 11 weeks</td><td data-label="Result"><span class="pass proxy">Proxy</span> Survived every drop. Service life itself was not tested.</td></tr>
    <tr><th scope="row">Weight</th><td data-label="Target">20 lb or less</td><td data-label="Test">Crane scale</td><td data-label="Result"><span class="pass">Pass</span> 15.72 lb</td></tr>
  </tbody>
</table></div></div>
<div class="figs">''' + row(fig('images/playseat-cane.webp', 'A black cane clamped into a grey 3D-printed mount on the back of the chair.', 'Fig. 10', 'The cane attachment lets a caregiver push the seat…', 1600, 1200, mode='cover', group='playseat'),
                       fig('images/playseat-cane-out.webp', 'The same mount with the cane lifted out, showing its two metal clamps.', 'Fig. 11', '…and lifts out of its printed mount.', 1600, 1200, mode='cover', group='playseat'),
                       fig('images/playseat-poster.webp', 'Team poster titled Creating an Accessible Seating Solution, with sections for motivation, project goals, design blocks, the final design with labeled features, the design criteria and testing table, conclusions, and acknowledgements.', 'Fig. 12', 'Our final poster. Click to read it full size.', 2400, 2400, group='playseat')) + '</div>'),
    ('reflection', 'Looking back', '''<div class="prose"><p>It's the smallest project here, but it taught me the most about requirements. Until we put him in the chair, ours were really just educated guesses. It also taught me to be upfront about what a test shows: a drop test can stand in for two years of use, but it doesn't prove it, so the table says "proxy" instead of "pass."</p>
<p>The next change would be foam inserts that come out more easily, so the seat can be resized as he grows.</p></div>'''),
    ('skills', 'Skills', tags(['Requirements elicitation', 'Requirements decomposition', 'Verification testing', 'User testing', 'Ergonomics', 'Laser cutting', 'Acrylic bending', 'Manual machining', 'Teamwork'])),
  ])

# ME 321 final project (Fall 2026). Source of truth: Brian's project log (not in the repo). Verification is ongoing:
# never say it passes all four cases, never headline the mass reduction, never say built, printed or tested.
GE_LOADS = open(os.path.join(SCR, 'partials', 'ge-bracket-loads.html'), encoding='utf-8').read().strip()

def vt(head, rows, hl=None):
    """A results table; on phones each row becomes its own small card (labels from the header)."""
    th = ''.join(f'<th scope="col">{h}</th>' for h in head)
    body = ''
    for n, r in enumerate(rows):
        cells = f'<th scope="row">{r[0]}</th>' + ''.join(f'<td data-label="{esc(re.sub("<[^>]+>", "", h))}">{c}</td>' for h, c in zip(head[1:], r[1:]))
        body += f'<tr{" class=\"hl\"" if hl == n else ""}>{cells}</tr>'
    return f'<div class="figs" data-reveal><div class="vtable-wrap"><table class="vtable"><thead><tr>{th}</tr></thead><tbody>{body}</tbody></table></div></div>'

FAIL = lambda why: f'<span class="pass fail">Fail</span> {why}'
PEND = lambda why: f'<span class="pass proxy">Pending</span> {why}'
SKIP = lambda why: f'<span class="pass superseded">Superseded</span> {why}'
FINAL = lambda why: f'<span class="pass proxy">Final</span> {why}'

P_['ge-bracket'] = dict(
  kind='work', num='05', cat='Lightweight design · additive manufacturing', year='2026',
  title='Redesigning a jet engine bracket', card_title='Jet engine bracket redesign',
  desc='A Duke ME 321 class project: redesigning the jet engine bracket from GE\'s 2013 design challenge for titanium powder bed fusion, with material selection in Granta EduPack, a corrugated sandwich core in Onshape, and FEA iterations in SolidWorks Simulation.',
  lede="For a class project, I redesigned a jet engine bracket for printed titanium, with a corrugated core inside. I picked the alloy myself and took the design through eleven versions, to 209 g, 65.7% lighter than the solid course model.",
  tags=['Granta EduPack', 'Onshape', 'SolidWorks FEA', 'Titanium PBF'],
  thumb=dict(kind='img', src='media/ge-bracket-cut.webp', mode='cover', pos='50% 55%', alt='Cut-away render of the bracket showing its corrugated core'),
  meta=[('Role', 'Material, CAD and FEA for the corrugated core, and the PLA print'), ('When', 'Fall 2026'), ('Course', 'ME 321, Duke'), ('Status', 'Final design (V12); a few checks still open')],
  lead=model3d('ge-bracket', 'Interactive 3D model of the V12 bracket: a sloped, closed titanium box on a base with four bolt bosses, and one wide lug with a pin bore. A switch shows a cut-away of its inside.',
               'Fig. 1', 'V12, the final version, in 3D. Drag to rotate, and switch to Cut-away to see inside: the cut runs just in front of the lug, through the two 5 mm walls under it, the diagonal webs between them and the 45° corrugation. The orange faces are the cut. On a phone, tap a dot to see its label. Built from my STL; the color is a stand-in for titanium.',
               lead=True, label='Interactive 3D · V12', views=[('outside', 'Outside', 'ge-bracket', None, [('0 0.04346 -0.03017', '0 0.64 0.77', 'One wide lug'), ('0.01143 0.05228 -0.04453', '1 0 0', 'Pin bore'), ('-0.025 0.02431 0', '0 0.97 0.24', '1.6 mm top skin over a closed box'), ('0.05641 0.015 0.02498', '0 1 0', 'Four bolt holes')]),
                                                     ('cut', 'Cut-away', 'ge-bracket-cut', None, [('0 0.04346 -0.03017', '0 0.64 0.77', 'One wide lug'), ('0.01143 0.05228 -0.04453', '1 0 0', 'Pin bore'), ('0.0088 0.0235 -0.022', '0 0 1', '5 mm wall under the lug'), ('-0.0038 0.0146 -0.022', '0 0 1', 'Diagonal webs under the lug'), ('-0.035 0.0195 -0.022', '0 0 1', '45° corrugation'), ('-0.020 0.02595 -0.022', '0 0 1', '1.2 mm back skin'), ('0.030 0.0116 -0.022', '0 0 1', 'Bottom plate')])]),
  glance=[('Part', "The engine bracket from GE's 2013 GrabCAD challenge, which our class used as a design problem; the course model is about 0.716× full size"),
          ('Process', 'Titanium powder bed fusion (PBF)'), ('Material', 'Ti-6Al-4V, printed and HIP\'d (ASTM F2924), chosen in Granta EduPack'),
          ('Pass criterion', 'Von Mises under 688 MPa in every load case (825 MPa yield ÷ 1.2); I started at ÷ 1.5, or 550 MPa'),
          ('Core', '45° triangular corrugation, 1.2 mm walls'), ('Tools', 'Granta EduPack, Onshape, SolidWorks Simulation')],
  sections=[
    ('challenge', 'The bracket', '''<div class="prose"><p>In 2013 GE ran a GrabCAD challenge to lighten one of its jet engine brackets, and almost 700 people entered. The original was machined from titanium bar stock and weighed about 1.8 kg. Its only job is holding up the engine cowling during maintenance, but it stays on the engine for every flight.</p>
<p>Our ME 321 class borrowed that part as a design problem. This is a class project, and it has no connection to GE.</p>
<p>For ME 321 we got a scaled version of the same part (going by its 13.64 mm pin hole, about 0.716 times full size) and the contest's four load cases: 35.6 kN straight up, 37.8 kN outward, 42.3 kN at 42° from vertical, and a 565 N·m twist in the horizontal plane. The contest only asked for stress under yield, with no factor of safety. I held my design to more than that. I took the ASTM F2924 minimum yield for printed, HIP'd Ti-6Al-4V, 825 MPa, started out dividing it by 1.5, the standard aircraft factor, which made 550 MPa the allowable. I later settled on 1.2, an allowable of 688 MPa, which is still stricter than the contest's 1.0.</p></div>
<div class="figs"><figure data-reveal>''' + GE_LOADS + '''<figcaption><b>Fig. 2</b>The four load cases, redrawn in SI units from Figure 2 of GE&#39;s challenge paper (Carter et al., 2014). Cases 1 to 3 look along the pin; case 4 looks down from above. Each one is applied on its own, at the pin center midway between the clevis arms. Not to scale.</figcaption></figure></div>
<div class="figs"><div class="row" data-reveal style="max-width: 620px">''' + fig('images/ge-original-bracket.webp', 'The original GE bracket: a machined titanium block with two clevis lugs rising from a flat base with four bolt holes, on blue fabric.', 'Fig. 3', 'GE&#39;s original bracket, machined from titanium bar stock. Photo from Carter et al. (2014), not my work.', 661, 442, group='ge') + '''</div></div>'''),
    ('contribution', 'What was mine', '''<p class="contrib">I designed and analyzed the corrugated-core version. I chose the material myself in Granta EduPack, modeled the design in Onshape, and ran every FEA study and iteration in SolidWorks Simulation. My teammates took other core concepts, which aren't on this page. It was a class design project, so it was never made in titanium. I printed V10 in PLA, and the whole team tried to load-test it, but we couldn't get a load on it.</p>'''),
    ('material', 'Picking the titanium', '''<div class="prose"><p>The contest already names Ti-6Al-4V, but I wanted to know if it was really the right call, so I started from what the bracket goes through and selected from scratch in Granta EduPack. It sits in the nacelle, which is a fire zone, so it can't be flammable. It also has to:</p>
<ul>
  <li>print by powder bed fusion, since nothing else can make the thin internal corrugation</li>
  <li>take a nut and bolt</li>
  <li>handle fresh and salt water</li>
  <li>work from below −54 °C to above 150 °C</li>
  <li>have a fracture toughness above 20 MPa·√m, for damage tolerance</li>
  <li>have a fatigue strength above 100 MPa at 10⁷ cycles, for engine vibration and pressure and thermal cycles</li>
</ul>
<p>For a fixed shape, the load at first yield goes with yield strength and the mass goes with density, so I ranked what survived by specific strength, σ<sub>y</sub>/ρ. On a log-log chart of yield strength against density, every line of slope 1 is a line of equal σ<sub>y</sub>/ρ. I didn't set a minimum yield, since the goal is to carry as much load as possible per kilogram.</p></div>
<div class="figs">''' + row(fig('images/ge-ashby.webp', 'Granta EduPack chart of yield strength against density on log scales, with materials as bubbles: colored ones passed the screening, grey ones did not, and a straight selection line of slope 1 runs across the chart.', 'Fig. 4', 'My Ashby chart from Granta EduPack: yield strength against density, with a selection line of slope 1. Colored bubbles passed every screen; grey ones failed at least one.', 1420, 835, group='ge')) + '''</div>''' +
      vt(['Rank', 'Material', 'Specific strength'], [
        ('1', 'Ti-6Al-2Sn-2Zr-2Mo, solution treated and aged', '257 kJ/kg'), ('2', 'AISI 440C stainless, tempered at 316 °C', '242 kJ/kg'),
        ('3', 'Ti-13V-11Cr-3Al, solution treated and aged', '240 kJ/kg'), ('4', 'AISI 440B stainless, tempered at 316 °C', '237 kJ/kg'),
        ('5', '<strong>Ti-6Al-4V, aged</strong> (my pick)', '<strong>237 kJ/kg</strong>'), ('6', 'Ti-6Al-2Sn-2Zr-2Mo, annealed', '236 kJ/kg'),
        ('7', 'Ti-3Al-8V-6Cr-4Zr-4Mo (Beta-C)', '235 kJ/kg'), ('8', 'Ti-17', '234 kJ/kg'), ('9', 'Ti-6Al-2Sn-4Zr-6Mo (6-2-4-6)', '233 kJ/kg'),
        ('10', 'Ti-6Al-6V-2Sn, solution treated and aged', '227 kJ/kg')], hl=4) + '''
<div class="prose" style="margin-top:28px"><p>Ti-6Al-4V came fifth, only 8% below first place, and I picked it anyway. The top ten sit within 12% of each other, which is inside the scatter of the database's own property ranges, so the ranking can't really separate them. Printing can. Ti-6Al-4V is the standard titanium for powder bed fusion, with powder, process parameters, a standard (ASTM F2924) and published data behind it. Most of the others are wrought aerospace grades with little PBF development.</p>
<p>Density matters here too. Most of the walls are sized by what the printer can make (1.2 mm), not by stress, so in those places mass just follows density. The 440 stainless steels rank right next to titanium, but at about 7,800 kg/m³ against 4,430 they'd make those walls about 1.75 times heavier, and high-carbon martensitic steels tend to crack in laser PBF. My runner-up was 6-2-4-6, which handles heat better and is starting to be printed, but has far less qualification data.</p>
<p>I wrote a custom SolidWorks material file for the printed, HIP'd grade: E = 113.8 GPa, ν = 0.342, ρ = 4,430 kg/m³, 825 MPa yield and 895 MPa tensile strength.</p></div>'''),
    ('core', 'A corrugated core', '''<div class="prose"><p>My concept is a sandwich: a hollow shell with a 45° triangular corrugation inside, running along the load path from the clevis toward the bolts. The skins carry the bending and the corrugation carries the shear.</p>
<p>Both of its main numbers come from manufacturing. 45° is about as shallow as a printed overhang can go without supports, so that fixed the web angle. With 45° webs the pitch is twice the cavity height, and the core's mass per unit length doesn't depend on the height at all. The walls are 1.2 mm, above the roughly 1 mm practical floor for titanium PBF (and exactly three 0.4 mm lines on an FDM printer).</p>
<p>I built the whole core from one sketch in Onshape. The zigzag is a single symmetric thin extrude, trimmed to the bracket's outline with a Boolean against an unshelled copy of the body, then merged into the shell, so editing that one sketch changes the whole core. Rib features and "up to next" extrudes kept failing inside the hollow solid; the thin extrude and Booleans worked. I refilled the lugs the shell had hollowed, put 3 mm fillets at the lug roots, and cleaned up slivers and tiny voids.</p>
<p>Onshape taught me a few things the hard way. Inserting a feature mid-history renumbers parts, and the Booleans downstream quietly grab the wrong one; my whole corrugation once disappeared into a hidden body. Now I name parts and merge at the end of the feature list. Hidden parts also still export, so I export only the final body and check that SolidWorks shows one solid body.</p></div>
<div class="figs">''' + row(fig('images/ge-section.webp', 'Onshape section view of the bracket: a thin shell with 45 degree triangular webs inside, two solid walls under the lug, and the lug with its pin hole above.', 'Fig. 5', 'My bracket in section, in Onshape: the thin shell, the 45° corrugation inside it, and solid walls under the lug to carry the pin load down into it.', 1090, 640, group='ge'))
      + row(fig('images/ge-corrugation.webp', 'Onshape section straight through the bracket, showing the shell outline with triangular corrugation webs and the two lugs on top.', 'Fig. 6', 'The corrugation on its own, before any solid material went under the lugs.', 1380, 657, group='ge'),
            fig('images/ge-core-fea.webp', 'SolidWorks stress plot of the bracket seen from the side, almost entirely dark blue, with the triangular corrugation visible inside.', 'Fig. 7', 'An early FEA run seen from the side. The corrugation and walls stay blue.', 1647, 837, group='ge')) + '</div>'),
    ('fea', 'Is that stress real?', '''<div class="prose"><p>Each load case is its own linear static study. The four bolt holes and the bottom face of the base are fixed, the way GE&#39;s own evaluation treated the bolts and mounting surfaces, as rigid (Carter et al., 2014). That&#39;s optimistic anywhere the base would lift off its mount, so I also ran V11 and V12 with the base not fully fixed (more on that below). The load goes in as a rigid remote load on both pin bores, placed at the pin center between the lugs. That behaves like the contest's infinitely stiff pin without piling load onto the edges of the holes. The mesh is about 2 mm, curvature-based, with 0.5 mm controls at the hotspots (an ultrafine mesh everywhere crashed SolidWorks).</p>
<p>Most of my scariest early results were setup mistakes. I caught a force applied "per item" on two faces, which doubled the load; a torque about the pin axis, a twist a pin can't carry; the remote load point left at the origin; the wrong titanium alloy (which is why the yield line on my early plots reads 910 MPa); and the moment typed with the horizontal load's number. I also second-guessed the torsion axis once, then went back to Figure 2 of the GE paper, which draws the moment in the top view, and confirmed that it's vertical.</p>
<p>I read every plot twice. First the color scale is capped at the limit, so anything over it shows red, then I set it back to automatic with the maximum labeled to read the true peak. A legend capped at yield once made a whole part look red, so I always check the legend before the colors.</p>
<p>After that, the question is whether a red spot is real. I refine the mesh locally. If the peak keeps climbing at the same spot, it's a singularity; if it settles and a whole region stays red, it's real.</p></div>''' +
      vt(['Spot', 'Evidence', 'Verdict'], [
        ('Bolt-hole rims', 'Peak rose from 4.6 to 11.6 GPa, in a thin ring at the edge of the fixed face (that run still had the doubled load)', 'Singularity from the boundary condition. I fixed the base face too and report stress probed 2–3 mm away.'),
        ('Sharp lug root', 'From 958 MPa to 3.49 GPa, in a thin band along the corner', 'Geometric singularity. Fixed with a 3 mm fillet.'),
        ('Pin bores, early hollow lugs', 'A patch across the whole bore wall, about 800–900 MPa', 'Real: the classic net-section peak in a lug'),
        ('Top skin under the lugs, at 1.2 mm', 'A wide patch, about 1.4–1.6 GPa', 'Real: a thin skin bending over a hollow cavity'),
        ('Edge of the fixed base face (V11, V12)', 'A thin red line along the lug-side edge of the fixed face under horizontal load, with the face around it well below yield. I haven&#39;t run the refinement test on it.', 'Treated as a boundary-condition singularity. A fully fixed face can&#39;t lift, so the peel load lands on one edge line.'),
        ('Concave edge inside the core (V12)', 'A thin line where the diagonal webs meet the pocket floor under the lug, in the vertical and horizontal cases', 'Geometric singularity. It still needs a fillet before the part is made, since it would govern fatigue.'),
        ('Lug-root fillets (V12, horizontal)', 'A small orange patch on a smooth fillet, about 0.7–0.75 GPa', 'Real: the stress that governs V12')]) + '''
<div class="prose" style="margin-top:28px"><p>The rule I go by is that only concave corners and the edges of boundary conditions make singularities. Fillets fix the first kind. For the second, I probe 2–3 mm off the edge and back it up with the refinement. I never use averages, because yield happens at the peak.</p>
<p>To find the trouble spots, I use iso clipping: SolidWorks draws only the material above a cutoff stress and reports how much of the volume that is, so a failing region can't hide inside the part.</p></div>
<div class="figs">''' + row(fig('images/ge-iso-vertical.webp', 'SolidWorks iso clip in the vertical load case: the bracket drawn as a wireframe with almost nothing left above the cutoff.', 'Fig. 8', 'Vertical case. Almost nothing is left above the cutoff.', 1687, 851, group='ge'),
            fig('images/ge-iso-horizontal.webp', 'SolidWorks iso clip in the horizontal load case: a wireframe of the bracket with fixtures at the bolts and a maximum of 3.05 GPa marked near the base.', 'Fig. 9', 'Horizontal case. The 3.05 GPa maximum is a single point near the base.', 1642, 842, group='ge'))
      + row(fig('images/ge-iso-torsion.webp', 'SolidWorks iso clip in the torsion case: a wireframe of the bracket with two small yellow regions on the lug faces next to the holes and a thin sliver along an edge where a maximum of 4.57 GPa is marked.', 'Fig. 10', 'Torsion case. Two lobes on the lug faces next to the holes, and a thin sliver along an edge where the 4.57 GPa maximum sits.', 1641, 841, group='ge')) + '</div>'),
    ('iterations', 'V1 to V12, one problem at a time', '''<div class="prose"><p>My baseline is the solid course model before shelling: 137.83 cm³, or 610.6 g in Ti-6Al-4V. Every version came from reading the last one's stress plots, and each one fixed the problem the last one exposed. There's no V4, because I made the lug and pedestal changes together as V5.</p></div>''' +
      vt(['Version', 'What changed', 'Volume · mass', 'What FEA showed', 'Status'], [
        ('V1', '2 mm shell, hollow lugs, sharp lug roots', 'Not recorded', 'Lug holes about 800–900 MPa in the angled case, lug faces about 500–550 MPa in vertical. Walls and core low everywhere.', FAIL('lugs')),
        ('V2', 'Shell and core thinned to 1.2 mm; lugs filled solid and 2.5 mm thicker; 3 mm root fillets', '51.8 cm³ · 229.6 g', 'Top skin under the lugs about 1.4–1.6 GPa in vertical.', FAIL('skin bending')),
        ('V3', 'A solid pedestal under the lugs', 'About 65 cm³ · 288 g', '589 MPa vertical and 583 MPa horizontal at the lugs. Pedestal only 17–170 MPa. Torsion: a 1.55 GPa peak at the bore rim.', FAIL('lugs in torsion')),
        ('V5', 'Lugs 10 mm thick; the pedestal split into one solid wall under each lug, with corrugation between', '63.8 cm³ · 282.6 g', 'Angled case 350 MPa max. Torsion: 0.9–1.1 GPa lobes on the lug faces near the holes, and a 1.45 GPa peak at the bore rim.', FAIL('lugs in torsion')),
        ('V6', 'A Ø34 mm boss around each pin hole; triangular lightening holes in the pedestal walls', '65.75 cm³ · 291.3 g', 'The torsion lobes on the lug faces are gone. Edge hotspots left to probe.', SKIP('by V7')),
        ('V7', 'The two lugs merged into one wide lug; a shallower base box', '67.47 cm³ · 298.9 g', 'Torsion: lug faces blue. Bearing lobes at the bore ends, about 600–750 MPa.', SKIP('by V8')),
        ('V8', 'Lug widened about 2 mm per side, its inside pocketed', '58.78 cm³ · 260.4 g', 'Not recorded', SKIP('by V9')),
        ('V9', 'Lug shelled uniformly', '55.11 cm³ · 244.1 g', 'Failed the 42° pull.', FAIL('42° pull')),
        ('V10', 'Two 5 mm walls under the lug&#39;s outer faces, top skin to bottom plate, with a cavity between; the old walls removed', '46.95 cm³ · 208.0 g', '42°: 798 MPa max. Torsion: 793 MPa max, in bearing lobes at the bore ends. Vertical and horizontal: tiny regions above 830 MPa at an internal edge and sharp corners.', SKIP('by V11')),
        ('V11', 'Topology studies, one per load case, combined conservatively; the flange strip between the bolt holes cut away and the concave junctions filleted', '45.29 cm³ · 200.7 g', 'With only the bolt holes fixed, the 1.2 mm top skin behind the lug about 1.0–1.2 GPa and the fillet intersections at the lug root about 2 GPa.', SKIP('by V12')),
        ('V12', 'Top skin thickened from 1.2 to 1.6 mm (a 0.4 mm outward offset), sized from t<sub>new</sub> = t<sub>old</sub>·√(σ/688 MPa)', '47.27 cm³ · 209.4 g', 'Base fixed, read from the color scale: lug-root fillets about 0.7–0.75 GPa in horizontal (the governing spot), top skin about 400–500 MPa, about 0.8 GPa bearing at the bore end in torsion. The 42° plot&#39;s 880.5 MPa maximum isn&#39;t located yet.', FINAL('under 1.2 in places'))]) + '''
<div class="prose" style="margin-top:28px"><p><strong>Getting the lugs right (V1, V2).</strong> V1 had a 2 mm shell everywhere, so the lugs came out hollow, with sharp corners where they met the body. The walls and the corrugation stayed blue in all four cases, which told me nearly all the spare mass was in the core and the lugs were the weak link, at about 800–900 MPa around the holes in the angled case. For V2 I filled the lugs solid, made them 2.5 mm thicker, put 3 mm fillets at their roots, and thinned the shell and core to 1.2 mm. That moved the failure into the skin under the lugs, about 1.4–1.6 GPa in the vertical case. Plate bending stress goes with 1/t², so thinning the skin from 2 to 1.2 mm raised it about 2.8 times. I'd also changed two things at once, which made it hard to tell what did what, so from then on I tried to change one thing per version.</p></div>
<div class="figs">''' + row(fig('images/ge-v1.webp', 'SolidWorks stress plot of the first version in the vertical case: two thin hollow lugs in green and cyan above a dark blue base.', 'Fig. 11', 'V1 in the vertical case. The hollow lugs carry the stress; the rest of the bracket is blue.', 1646, 842, group='ge'),
            fig('images/ge-v1-lug.webp', 'Close-up SolidWorks stress plot of one hollow lug, with the inside of the pin bore in orange and the deformation exaggerated.', 'Fig. 12', 'A hollow V1 lug up close, deformation exaggerated 64×. The bore wall is the hot spot.', 1645, 841, group='ge')) + '''</div>
<div class="prose" style="margin-top:28px"><p><strong>Getting the load into the core (V3 to V6).</strong> V3 put a solid pedestal under the lugs, cut from the unshelled copy of the body, and the skin problem went away. The lugs read 589 MPa in vertical and 583 MPa in horizontal, a factor of safety of about 1.4, and torsion took over as the case that governs, with a 1.55 GPa peak at the rim of the bore. The pedestal itself only carried 17 MPa in vertical but 60–170 MPa in horizontal, from the tipping moment, so I lightened it instead of removing it. For V5 I made the lugs 10 mm thick and split the pedestal into one solid wall under each lug, with corrugation between. The angled case dropped to 350 MPa, but torsion still put 0.9–1.1 GPa lobes on the lug faces near the holes. V6 added a Ø34 mm boss around each pin hole and triangular lightening holes in the pedestal walls, which I cut before merging so the corrugation stayed intact. The lobes on the lug faces were gone, and what was left were hotspots on edges.</p></div>
<div class="figs">''' + row(fig('images/ge-v3.webp', 'SolidWorks stress plot of V3 seen from below, with a section plane through the triangular core and a maximum of 582.5 MPa marked at the lug.', 'Fig. 13', 'V3 in the horizontal case, with the solid pedestal under the lugs. The 583 MPa maximum is at the lug, and the pedestal stays mostly blue.', 1140, 747, group='ge'),
            fig('images/ge-smaller-pedestal.webp', 'SolidWorks stress plot of V5 from the side: the two lugs above a dark blue base with a triangular core, and a maximum of 1.454 GPa marked at the lugs.', 'Fig. 14', 'V5 in torsion, with the pedestal split into a wall under each lug. The peak is 1.45 GPa, at the bore rim.', 722, 385, group='ge'))
      + '<div class="row" data-reveal style="max-width: 820px">' + fig('images/ge-v5-iso.webp', 'SolidWorks iso clip of V5 in torsion: a wireframe of the bracket with green lobes on the faces of both lugs around the pin holes.', 'Fig. 15', 'V5 in torsion with an iso clip: the lobes on the lug faces near the holes, the problem V6 and V7 went after.', 1645, 830, group='ge') + '''</div></div>
<div class="prose" style="margin-top:28px"><p><strong>Torsion (V7).</strong> Torsion was the hard case the whole way through. Twisting in the horizontal plane pushes the two lugs sideways in opposite directions, with a force on each of about M/s, where s is the spacing between them. With about 20 mm between lug centers that's about 28 kN per lug, applied about 44 mm up, so each lug bends like a cantilever around its hole. Its bending stress goes as (M/s)·h / (t·d²/6), so the depth of material around the hole, d, is the strongest lever because it's squared, followed by thickness and spacing. That's why the bigger boss in V6 helped. The class model shows only a bar through the bore and nothing in the clevis gap, so in V7 I merged the two lugs into one wide lug and made the base box shallower. The lug faces went blue in torsion. What remained were bearing lobes at the ends of the bore, about 600–750 MPa. I checked them with a hand calculation of the bearing pressure from the twist, p = 6M/(dL²), which gave about 620 MPa, so I trust those lobes as real load.</p>
<p><strong>Taking mass back out (V8 to V10).</strong> With torsion under control, I went after mass. V8 widened the lug about 2 mm per side and pocketed its inside, down to 58.78 cm³ (260.4 g). V9 went further and shelled the lug uniformly, 55.11 cm³ (244.1 g), and it failed the 42° pull: shelling took away the ring of material around the bore, the band at the lug root and the support under the lug. V10 put the support back where the lug needs it. Two 5 mm walls sit under the lug's outer faces and run from the top skin to the bottom plate, with a cavity between them, and I removed the old walls, which didn't line up with the lug. That brought it to 46.95 cm³, 208.0 g in Ti-6Al-4V.</p></div>
<div class="figs"><div class="row" data-reveal style="max-width: 820px">''' + fig('images/ge-v10-section.webp', 'Onshape section view of V10: one wide solid lug on top, two vertical walls beneath it running from the top skin to the bottom plate with a cavity between them, and triangular corrugation webs on either side.', 'Fig. 16', 'V10 in section: the two 5 mm walls under the lug&#39;s outer faces, the cavity between them, and the corrugation on either side.', 1367, 677, group='ge') + '''</div>''' +
      row(fig('images/ge-v10-42.webp', 'SolidWorks stress plot of V10 in the 42 degree case, with a section plane showing the corrugation under the lug; the scale tops out at 798 MPa.', 'Fig. 17', 'V10 in the 42° case. Maximum 798 MPa.', 1642, 841, group='ge'),
          fig('images/ge-v10-42-iso.webp', 'SolidWorks iso clip of V10 in the 42 degree case: a wireframe with almost nothing left above the cutoff.', 'Fig. 18', 'The same case with an iso clip: 0.01% of the volume is above 600 MPa.', 1646, 837, group='ge'))
      + row(fig('images/ge-v10-torsion.webp', 'SolidWorks stress plot of V10 in torsion, with the wide lug in green and the highest stress at the ends of the pin bore; the scale tops out at 793 MPa.', 'Fig. 19', 'V10 in torsion. Maximum 793 MPa, at the ends of the bore.', 1645, 838, group='ge'),
            fig('images/ge-v10-torsion-iso.webp', 'SolidWorks iso clip of V10 in torsion: a wireframe with four small red lobes at the ends of the pin bore.', 'Fig. 20', 'Torsion with an iso clip: only the bearing lobes at the bore ends are left, 0.05% of the volume.', 1648, 846, group='ge')) + '''</div>
<div class="prose" style="margin-top:28px"><p><strong>Where V10 landed.</strong> In the 42° case its maximum was 798 MPa, and in torsion 793 MPa, in the bearing lobes at the ends of the bore. Both are under the 825 MPa yield, so those two cases met the contest's own rule, but at the bore ends that's a factor of safety of only about 1.04. In the vertical case, 0.03% of the volume was above about 830 MPa, along a single internal edge, which is singular. In horizontal it was 0.17%, along the lug-root edge and where the walls meet the plate, sharp concave corners that a fillet should clear. I came back to it for two more versions.</p>
<p><strong>Topology, then a thicker skin (V11, V12).</strong> For V11 I ran topology studies in SolidWorks, one per load case, keeping the bolt holes and the bore and holding a minimum member of about 3 mm. Each study only optimizes stiffness for its own load case, so I combined them conservatively: I kept anything any case needed and removed only what all four marked removable. Only the flange strip between the bolt holes qualified, so I cut back the bolt ears and filleted the concave junctions inside and out, down to 45.29 cm³ (200.7 g). With only the bolt holes fixed, though, the 1.2 mm top skin behind the lug read about 1.0–1.2 GPa, and the fillet intersections at the lug root about 2 GPa. For V12 I thickened the top skin from 1.2 to 1.6 mm, offsetting its face 0.4 mm outward, and sized it from t<sub>new</sub> = t<sub>old</sub>·√(σ/688 MPa), since bending stress goes with 1/t². That cost 1.4 g over V10: 47.27 cm³ and 209.4 g, 65.7% lighter than the solid course model. The 3D model at the top of this page is V12.</p>
<p><strong>Bounding the boundary condition.</strong> A fixed base face is optimistic anywhere the base would lift off its mount. I tried modeling the mount as a rigid wall the part can't pass through (a SolidWorks virtual wall). My first try used self contact, which only stops the part passing through itself and never sees a floor, and I couldn't get the corrected wall to solve reliably. So I bounded the answer with two runs. Under horizontal load, V12's top skin read about 400–500 MPa with the base fixed and about 0.75–0.9 GPa without it, and the lug-root corners reached about 1.4 GPa. The margin depends on the base bearing on its mount, and gussets on the lug's front and back faces, or a rib under it, are the efficient fix.</p></div>
<div class="figs">''' + row(fig('images/ge-v12-vertical.webp', 'SolidWorks stress plot of V12 in the vertical case, on a color scale capped at the 825 MPa yield: the part is almost all dark blue, with green around the pin bore and the lug root.', 'Fig. 21', 'V12 in the vertical case, on a scale capped at the 825 MPa yield. Mostly blue, with the most stress around the bore and the lug root.', 1646, 837, group='ge'),
            fig('images/ge-v12-vertical-section.webp', 'SolidWorks section of V12 in the vertical case, looking at the cut through the lug: two walls under the lug with diagonal webs between them, and a thin red line where the webs meet the pocket floor.', 'Fig. 22', 'The same case in section. The thin red line is the concave edge where the diagonal webs meet the pocket floor, a geometric singularity that still needs a fillet.', 1507, 758, group='ge'))
      + row(fig('images/ge-v12-horizontal.webp', 'SolidWorks stress plot of V12 in the horizontal case, on a scale capped at yield: the lug in green, with small orange-red spots at the fillets where the lug meets the top skin.', 'Fig. 23', 'The horizontal case. The orange-red spots at the lug-root fillets are what governs V12, about 0.7–0.75 GPa read from the color scale.', 1641, 840, group='ge'),
            fig('images/ge-v12-horizontal-section.webp', 'SolidWorks section of V12 in the horizontal case: the lug and walls in green, with red at the lug-root fillets and along the concave edge at the bottom of the diagonal webs.', 'Fig. 24', 'The horizontal case in section, with the lug-root fillets and the concave edge in the core showing red.', 1537, 722, group='ge'))
      + row(fig('images/ge-v12-42.webp', 'SolidWorks stress plot of V12 in the 42 degree case on an automatic scale that tops out at 880.5 MPa; the visible part is blue with some green at the lug.', 'Fig. 25', 'The 42° case. The scale runs to an 880.5 MPa maximum that doesn&#39;t show in this view or the section, and I haven&#39;t found it yet.', 1642, 851, group='ge'),
            fig('images/ge-v12-42-section.webp', 'SolidWorks section of V12 in the 42 degree case: the two walls under the lug in green, the rest of the core and skins blue.', 'Fig. 26', 'The 42° case in section. The two walls under the lug carry most of it.', 1510, 726, group='ge'))
      + row(fig('images/ge-v12-torsion.webp', 'SolidWorks stress plot of V12 in torsion, on a scale to 1 GPa with yield marked at 825 MPa: the lug in green and yellow, highest around the pin bore.', 'Fig. 27', 'Torsion, on a scale to 1 GPa with yield marked at 825 MPa. The highest stress is the bearing at the end of the bore, about 0.8 GPa.', 1642, 837, group='ge'),
            fig('images/ge-v12-torsion-section.webp', 'SolidWorks section of V12 in torsion: a green band across the lug at the height of the pin, with the walls and core mostly blue.', 'Fig. 28', 'Torsion in section. The lug carries the twist in a band at pin height, and the core stays low.', 1493, 722, group='ge')) + '''</div>
<div class="prose" style="margin-top:28px"><p><strong>Where V12 stands.</strong> V12 is my final design, only 1.4 g heavier than V10. With the base fixed, the vertical and 42° cases read about 450–500 MPa through the body, and the top skin and core webs about 400–600 MPa under horizontal load. It still doesn't meet my 1.2 factor of safety everywhere. The spot that governs is the lug-root fillets under horizontal load, at about 0.7–0.75 GPa, a factor of safety of about 1.1. SolidWorks' probe tool wasn't working on V12, so its stresses on this page are estimates read from the color scale, and they're good enough for these checks. In torsion, the bearing at the end of the bore is about 0.8 GPa. The 42° plot also reports an 880.5 MPa maximum that doesn't show in the outside or section views, and I still have to find it.</p>
<p>A few things held from V1 on. The lugs and the skin under them set the strength, and the core set the weight. And I kept the bottom plate the whole way, since a closed box of top skin, walls and bottom plate resists torsion far better than an open section.</p></div>'''),
    ('print', 'Trying it in PLA', '''<div class="prose"><p>I printed V10 in PLA, and the whole team tried to load-test it. We clamped the base to the edge of a bench and put a rope through the pin bore to pull on it, but the screws didn't grip well enough to load it, so there's no result to report. The strength numbers on this page all come from the FEA.</p></div>
<div class="figs">''' + row(fig('images/ge-test-setup.webp', 'An orange PLA print of the bracket clamped to the edge of a lab bench, with white rope looped through the hole in its lug.', 'Fig. 29', 'My PLA print of V10 on the bench, clamped down with a rope through the pin bore.', 1500, 2000, mode='cover', group='ge'),
            fig('images/ge-test-clamps.webp', 'The orange print seen along the bench edge, held down by three blue quick-grip clamps, with rope hanging from the lug and calipers lying on the bench.', 'Fig. 30', 'The same setup from another angle, with three clamps holding the base to the bench edge.', 2000, 1500, mode='cover', group='ge')) + '''</div>'''),
    ('status', "What's next", '''<div class="prose"><p>Here's what's still open on V12.</p><ul>
  <li>Find where the 42° plot's 880.5 MPa maximum is.</li>
  <li>V13: gussets on the lug's front and back faces, or a rib under the lug, to spread the lug's moment into the skin.</li>
  <li>Fillet the concave edge inside the core where the diagonal webs meet the pocket floor.</li>
  <li>Merge the lug-root fillets into one continuous fillet.</li>
  <li>Model the mount as a rigid wall the part can't pass through, on a plane at the base face.</li>
  <li>Run a buckling study on the 42° and horizontal cases, for a load factor of 1.5 or more.</li>
  <li>Add powder drain holes in each closed cavity, and pick a build orientation that keeps down-facing surfaces at 45° or steeper.</li>
</ul><p>A titanium print was never part of the class. One would also need HIP and machining at the interfaces.</p></div>'''),
    ('reflection', 'What I took away', '''<div class="prose"><p>The biggest thing I learned is to prove the FEA before trusting it. My first peak was 4.6 GPa, far over yield, and refining the mesh showed it was a math artifact. Most of my worst results were setup errors, so now I check the boundary conditions before I look at a single stress.</p>
<p>I also learned where light structures actually fail. The corrugated core is efficient away from the loads, but wherever a concentrated load comes in, it needs solid material and a direct path to the supports. Thickness is unforgiving too. Thinning a wall saves mass in proportion, but bending strength drops with the square of the thickness and buckling resistance with the cube.</p>
<p>Material selection doesn't end at the ranking, either. When the top ten sit inside the data scatter, manufacturability makes the call. And next time I'll change one thing per version when I can. V2 changed several things at once, and it was hard to tell which one did what.</p>
<p>V11 and V12 added two more lessons. Boundary conditions can matter as much as geometry: V12&#39;s top skin read about 400–500 MPa with the base fixed and about 0.75–0.9 GPa without it, so when I don&#39;t know how the real support behaves, I bound the answer with two runs. And a topology study optimizes stiffness for one load case at a time. Combined conservatively across all four, it only let me remove the bolt ears, so I use it to see where material matters and still make the design calls myself.</p></div>'''),
    ('skills', 'Skills', tags(['Granta EduPack', 'Ashby material selection', 'Onshape', 'SolidWorks Simulation (FEA)', 'Singularity checks', 'Topology studies', 'Design for additive manufacturing', 'Sandwich structures', 'Ti-6Al-4V'])),
  ])

P_['issdc'] = dict(
  kind='leadership', num='01', cat='Team systems design · 2021–24', year='2021–24',
  title='Space settlement design', card_title='ISSDC: captain and advisor',
  lede='Operations design, including the construction and repair robots, and the atmospheric gas mix for a lunar settlement, for ISSDC proposals; named a Global Champion at Kennedy Space Center in 2023.',
  tags=['Captain', 'Global Champion', 'Robotics'],
  thumb=dict(kind='img', src='images/card-issdc.webp', mode='cover', alt='Dual-mode welding robot concept'),
  meta=[('Role', 'Captain, then student advisor'), ('When', 'September 2021 – August 2024'), ('Result', 'Global Champion, 2023'), ('My sections', 'Operations and robots; atmosphere gas mix')],
  lead=lead('images/issdc-robot-welder.webp', 'Rendering of a boxy robot on magnetic tank treads with RCS thrusters and two articulated arms ending in a laser welder with an oxygen sprayer and a nanobot dispenser; dimension arrows show 2 m, 3 m and 5 m.',
            'Fig. 1', 'My dual-mode welding configuration of the F1M8, a vendor robot. 3D model by Kelly Wang.', 980, 351, mode='pad', group='issdc'),
  glance=[('Result', 'Global Champion, 2023, Kennedy Space Center'), ('Also', 'Asia Regional Finals twice; Best Representor, China Finals 2021–22'),
          ('Format', 'Assigned team answers a request for proposal (RFP) in 24–48 hours'), ('Judges', 'Former NASA engineers')],
  sections=[
    ('challenge', 'How ISSDC works', '''<div class="prose"><p>ISSDC works a lot like a real aerospace proposal. You're put on a team with students you've often never met, you get a request for proposal, and you have 24 to 48 hours to design a whole settlement and present it to judges, many of them former NASA engineers.</p></div>'''),
    ('contribution', 'What was mine', '''<p class="contrib">On <strong>Bellevistat</strong>, Team Bread's proposal for the 30th ISSDC (2022–23), I designed nearly all of the operations and infrastructure section, including its construction and repair robots. On <strong>Alaskol</strong>, DAFC's lunar settlement and the winning design at the 2023 Global Finals, I designed the atmosphere's gas mix. I also built the team's design database and documented team strategy, which later teams worked from.</p>
<p class="contrib"><strong>Not mine:</strong> on Bellevistat, the structural, human factors, automation, and schedule and cost sections, though I added tables and figure labels to some of them; Kelly Wang built the 3D models of my robots. On Alaskol, everything but the gas mix, including the residential season calendar.</p>'''),
    ('process', 'Robots and air', '''<div class="prose"><p>Bellevistat is an orbital settlement for 7,850 people, built mostly by assembling prefabricated modules in orbit. I designed the robots that do that assembly. Looking back, I went at them the way I'd go at hardware now: start from something you can buy, then design around it.</p>
<p>The base is the F1M8, a multipurpose industrial robot offered by one of the competition's vendors, so effectively a COTS part. I configured it as a dual-mode welding robot: it flies in zero gravity on RCS thrusters and crawls along the hull on magnetic tank treads, so it only spends propellant when it has to. It carries two laser welders, each with an oxygen sprayer so the weld works in vacuum, and a magnetic clamp holds the two sections together while it welds. The robots ship as modules with magnets on their mating faces and assemble themselves on arrival.</p>
<p>Once construction ends, the same fleet becomes the settlement's ship-repair service. Swapping parts turns each robot into one of three types, eleven of each per fleet: cutting bots that remove damaged modules from a docked ship, grabber bots that fetch spares from cargo and hold them in place, and welding bots that attach them. Repurposing the construction fleet instead of building a second one kept the cost down.</p></div>
<div class="figs">''' + row(fig('images/issdc-robot-cutter.webp', 'The same robot fitted with a laser cutter on its arms.', 'Fig. 2', 'Repurposed as a cutting bot for ship repair.', 1273, 429, group='issdc'),
                       fig('images/issdc-robot-grabber.webp', 'The same robot fitted with magnetic plates on its arms.', 'Fig. 3', 'Repurposed as a grabber bot. Models by Kelly Wang.', 1097, 425, group='issdc')) + '''
<div class="row" data-reveal style="max-width: 620px">''' + fig('images/issdc-robot-clamp.webp', 'Rendering of a magnetic clamp: two electromagnets joined by a retractable screw that extends from 3 to 15 m.', 'Fig. 4', 'Magnetic clamp that holds sections together during welding.', 885, 441, group='issdc') + '''</div></div>
<div class="prose" style="margin-top:32px"><p>I also sized the settlement's life support and power from per-person and per-area assumptions:</p>
<ul>
  <li><strong>Air:</strong> an Earth-normal mix at 0.75 atm across 4.29 × 10⁸ m³ of pressurized volume, which works out to roughly 11,400 cargo containers of gas.</li>
  <li><strong>Power:</strong> 1.12 × 10⁸ kWh per day, summed from residential, industrial, agricultural, and warehouse demand, met by 3.37 × 10⁶ m² of solar panels with a reactor as backup. The panel area uses the competition program book's figure of 1.39 kW of electricity per m² of panel.</li>
</ul>
<p>Rechecking that power figure now: 1.39 kW per m² is about all the sunlight that reaches a panel near Earth, so it assumes the panels convert nearly all of it. At a realistic 30% efficiency the same load needs about 1.1 × 10⁷ m², roughly 3.4 times the area. That's the check I'd run now before using a number someone hands me.</p>
<p>Alaskol sits on the Moon next to mining operations. I gave each sector its own gas mix, and every number had a reason I had to defend:</p>
<ul>
  <li><strong>Residential:</strong> 28% oxygen, to make physical labor easier, at 50% humidity.</li>
  <li><strong>Industrial:</strong> oxygen down to 20.7% and humidity down to 40% to slow oxidation, but not bone-dry, because some moisture prevents static buildup.</li>
  <li><strong>Agricultural:</strong> carbon dioxide raised to 0.15% to help plants grow, but held below the level that would start acidifying the soil, at 70% humidity.</li>
</ul>
<p>One gap I'd close now: the slide gives the mix but not the total pressure, and 28% oxygen only makes sense with one. At sea-level pressure it's a fire risk. At a reduced cabin pressure it's the right call, because it holds the oxygen partial pressure near Earth's: 28% of 0.75 atm is 0.21 atm, the same as sea level. I'd state the pressure first.</p></div>
<div class="figs">''' + row(fig('images/issdc-bread-atmosphere.webp', 'Proposal page on community infrastructure with an air composition table and food production text.', 'Fig. 5', 'Bellevistat air composition and amounts.', 1100, 1424, group='issdc'),
                       fig('images/issdc-bread-power.webp', 'Proposal page with initial food quantity and power distribution tables.', 'Fig. 6', 'Bellevistat power budget.', 1100, 1424, group='issdc'),
                       fig('images/issdc-alaskol-atmosphere.webp', 'Proposal slide titled Atmosphere: a table of nitrogen, oxygen, carbon dioxide, and humidity for residential, industrial, and agricultural sectors, and a table of residential seasons.', 'Fig. 7', 'Alaskol atmosphere. The gas mix by sector (top table) is mine; the season calendar below it was a teammate&#39;s.', 1600, 900, group='issdc')) + '</div>'),
    ('outcome', 'Kennedy Space Center', '''<div class="prose"><p>I led a team to the Asia Regional Finals twice, was invited onto the Chinese national team for the 2022–23 Global Championship, and was named a Global Champion at Kennedy Space Center. After aging out as a competitor, I came back as a student advisor, and in November 2023 the ISSDC China organizing committee brought me on as a co-CEO for the China Finals: I co-managed one of the competing companies, taught its students STEM topics, and coached them on presenting.</p>
<p>After the Global Finals we toured the Kennedy Space Center Visitor Complex, and learning the story of the shuttle program and seeing Atlantis up close hit a lot harder than I expected. We'd just spent the competition designing a settlement set in the 2060s, and here was the work of the people who had pulled off one of the greatest engineering feats in the world. It made me realize we're all standing on the shoulders of giants. I went back on my own a couple of years later, and it's a big part of why I chose aerospace, in the hope of one day leaving an equally lasting impact of my own.</p></div>
<div class="figs">''' + row(fig('images/issdc-presenting.webp', 'A video-call screenshot of a slide titled 5.3 Automation Devices showing a cleaning bot, delivery bot, and butler bot, with Brian Yue speaking in a video tile at the top right.', 'Fig. 8', 'Presenting for Grumbo, the fictional aerospace company ISSDC assigned our team (that\'s me, top right). The robots on this slide are teammates\' designs.', 1728, 1080, group='issdc'),
                       fig('images/issdc-alaskol-cover.webp', 'Title slide: ALASKOL, with a domed lunar habitat and the DAFC logo.', 'Fig. 9', 'Alaskol title slide, our winning Global Finals design. Art by teammates.', 1600, 900, mode='cover', group='issdc'))
      + row(fig('images/issdc-ksc-team.webp', 'The Chinese national team in front of the ISSDC screen at Kennedy Space Center, wearing medals, holding the trophy and a Chinese flag.', 'Fig. 10', "The Chinese national team after the 2023 Global Finals, with our medals and the trophy. I'm on the far right.", 1441, 1080, mode='cover', group='issdc'),
            fig('images/issdc-rocket-garden.webp', "Four students in suits holding a Chinese flag in the Kennedy Space Center rocket garden, with tall white rockets behind them.", 'Fig. 11', "In the Kennedy Space Center rocket garden during the finals. I'm on the left.", 1080, 1440, mode='cover', group='issdc'),
            fig('images/issdc-with-dad.webp', 'Brian Yue in a suit standing with his dad in front of the International Space Settlement Design Competition screen.', 'Fig. 12', 'With my dad at the Global Finals.', 1600, 1001, mode='cover', group='issdc')) + '<div class="row" data-reveal style="max-width: 560px">' + fig('images/issdc-china-finals.webp', 'Tsinghua International School students in navy varsity jackets holding the school banner in front of the ISSDC China Finals screen.', 'Fig. 13', "Our school's team at the ISSDC China Finals.", 1440, 1080, mode='cover', group='issdc') + '</div></div>'),
    ('reflection', 'What it taught me', '''<div class="prose"><p>You hand off work and trust it comes back, and you decide fast which parts of the problem are worth the time you have left. That carries straight over to engineering.</p>
<p>The Global Finals gave us 24 hours to design and present a moon base. Under that deadline, with no sleep, it would have been easy to lift designs from NASA and other legacy projects and present them as ours. I wouldn't, and pushed for our own work instead. Every design decision had to be ours, and defensible.</p>
<p>Alaskol's gas mix is where that stuck. I was drilled on every one of those numbers: why more oxygen where people live, why any humidity at all in a factory, why stop the carbon dioxide at 0.15%. It taught me to justify every design decision I make.</p></div>'''),
    ('skills', 'Skills', tags(['Robotics concept design', 'COTS integration', 'Operations planning', 'Life-support sizing', 'Trade studies', 'Technical writing', 'Team leadership', 'Presenting to judges'])),
  ])

P_['teaching'] = dict(
  kind='leadership', num='02', cat='Teaching', year='2025–',
  title='Undergraduate Teaching Assistant', card_title='Teaching assistant, EGR 105 & ME 221',
  lede='Teaching EGR 105, Computing for Engineers, and grading for ME 221, Structure and Properties of Solids.',
  tags=['EGR 105', 'ME 221', 'Mentoring'],
  thumb=dict(kind='type', big='EGR 105', cap='Computing for Engineers · since 2025'),
  meta=[('Role', 'Undergraduate TA'), ('When', 'August 2025 – present'), ('Courses', 'EGR 105 (teaching), ME 221 (grading)'), ('Where', 'Duke University')],
  lead='',
  glance=[('EGR 105', 'Computing for Engineers, since fall 2025: office hours, lab sections, one-on-one sessions'), ('ME 221', 'Structure & Properties of Solids: grading'), ('Students', '39 in EGR 105, 39 in ME 221')],
  sections=[
    ('challenge', 'The job', '''<div class="prose"><p>I've been a teaching assistant for EGR 105, Computing for Engineers, since fall 2025, and I grade for ME 221, Structure and Properties of Solids. I have a section of 39 students in each course. In EGR 105, students come in with very different backgrounds, and the work spans coding projects, lab work, mini-activities, and problem sets. In ME 221, my job is grading.</p></div>'''),
    ('contribution', 'What I do', '''<p class="contrib">In EGR 105, I hold weekly office hours, lead lab sections, and run one-on-one sessions, and I review student projects, quizzes, and lab work. In ME 221, I grade.</p>'''),
    ('process', 'How I teach', '''<div class="prose"><p>I break hard concepts down into their fundamentals and teach the process instead of supplying answers. When I review EGR 105 work, I give feedback, suggest more efficient approaches where they exist, and recommend specific changes for resubmission.</p></div>
<div class="figs">''' + row(fig('images/teaching.jpg', 'Teaching a lab section.', 'Fig. 1', 'Teaching.', ar=1.5, mode='cover', group='teaching', dropin=True, optional=True)) + '</div>'),
    ('reflection', "What it's taught me", '''<div class="prose"><p>Teaching has taught me a lot of the same things coaching did, mostly how to lead and how to break a hard idea down into its basics. When a student is stuck, giving them the answer almost never helps. Finding the one basic idea they're missing usually does, and I've started working through my own problems the same way.</p></div>'''),
    ('skills', 'Skills', tags(['Technical communication', 'Python', 'Materials science', 'Mentoring', 'Feedback'])),
  ])

P_['coaching'] = dict(
  kind='leadership', num='03', cat='Coaching · 2020–24', year='2020–24',
  title='Student coach', card_title='Student coach, volleyball & basketball',
  lede='Assistant coach, then head coach of two middle school teams, while a full-time student-athlete.',
  tags=['Head coach', 'Volleyball', 'Basketball'],
  thumb=dict(kind='img', src='images/coaching-timeout.webp', mode='cover', alt='Coaching during a timeout'),
  meta=[('Role', 'Assistant, then head coach'), ('When', 'September 2020 – May 2024'), ('Where', 'Tsinghua International School, Beijing'), ('Teams', 'Volleyball, basketball')],
  lead='''<div class="p-lead stats" data-reveal>
  <div><div class="big">3</div><div class="cap">Teams coached: boys' volleyball, girls' volleyball, girls' basketball</div></div>
  <div><div class="big">2nd</div><div class="cap">Girls' basketball, ISAC U14 Division III, 2020–21, as assistant coach</div></div>
  <div><div class="big">3rd</div><div class="cap">Girls' basketball, ISAC U14 Division IV, 2022–23, as assistant coach</div></div>
</div>''',
  glance=[('Started as', 'Assistant coach, three middle school teams'), ('Senior year', 'Head coach, girls\' volleyball and girls\' basketball'), ('Alongside', 'Full-time student-athlete')],
  sections=[
    ('challenge', 'The teams', '''<div class="prose"><p>I started as an assistant coach for the middle school boys' volleyball, girls' volleyball, and girls' basketball teams at Tsinghua International School, and in my senior year became head coach of girls' volleyball and girls' basketball, all while playing as a full-time student-athlete.</p></div>
<div class="figs">''' + row(fig('images/coaching-bball-squad.webp', 'The Tsinghua International School middle school girls basketball program in Spartans jerseys, posed in the gym with their coaches; Brian Yue stands at the far right in a black polo.', 'Fig. 1', "The girls' basketball program. I'm on the far right.", 1080, 624, mode='cover', group='coaching'),
                       fig('images/coaching-vball-white.webp', 'The middle school girls volleyball team in white jerseys in front of the net with their coaches; Brian Yue stands at the far left.', 'Fig. 2', "The girls' volleyball team. I'm on the far left.", 1624, 1080, mode='cover', group='coaching'))
      + row(fig('images/coaching-bball-team.webp', 'A girls basketball team posed under a hoop in front of a climbing wall, with Brian Yue standing at the right in a black polo.', 'Fig. 3', "With one of the girls' basketball teams. I'm standing at right.", 1080, 717, mode='cover', group='coaching'),
            fig('images/coaching-vball-dark.webp', 'The middle school girls volleyball team in dark jerseys in front of the net with their student coaches.', 'Fig. 4', "The girls' volleyball team in their dark kit, with the student coaches.", 1619, 1080, mode='cover', group='coaching')) + '</div>'''),
    ('contribution', 'What I did', '''<p class="contrib">I ran practices, set lineups, gave individual feedback and advice, tracked and analyzed statistics, and managed rosters across multiple teams.</p>'''),
    ('outcome', 'Results', '''<div class="prose"><p>Both placements came with the girls' basketball team while I was an assistant coach, before my senior year: second in ISAC U14 Division III in 2020–21, and third in Division IV in 2022–23.</p></div>
<div class="figs">''' + row(fig('images/coaching-instruction.webp', 'Brian Yue, in a white sweater and holding a volleyball, pointing across the court while giving instructions at practice.', 'Fig. 5', 'Running a girls\' volleyball practice.', 1070, 1080, mode='cover', group='coaching', pos='40% 50%'),
                       fig('images/coaching-timeout.webp', 'Brian Yue, in a Spartans coaching shirt, kneeling with a tactics board while players gather around during a timeout.', 'Fig. 6', 'A timeout: drawing up the next rotation.', 1311, 843, mode='cover', group='coaching'),
                       fig('images/coaching-with-coach.webp', 'Brian Yue talking with a fellow coach courtside, clipboard in hand.', 'Fig. 7', 'Talking through the lineup with a fellow coach.', 1928, 1080, mode='cover', group='coaching'))
      + row(fig('images/coaching-bench.webp', 'The girls basketball bench during a game: players in Spartans jerseys cheering and clapping, with the coaching staff seated at the end of the bench and Brian Yue, in a suit, clapping on the right.', 'Fig. 8', "On the bench during a girls' basketball game. I'm on the right, in the suit.", 1182, 665, mode='cover', group='coaching')) + '</div>'),
    ('reflection', 'What it taught me', '''<div class="prose"><p>Coaching is where I first learned to lead, and to break something complicated into small pieces. A play only works once every kid knows their own part in it, so I'd teach it one piece at a time and then put it back together. I still learn and explain engineering that way.</p>
<p>It also taught me to plan for things going wrong, because they always did. Almost no practice or game went the way I'd drawn it up, so I came in with backups and changed things on the fly.</p></div>'''),
    ('skills', 'Skills', tags(['Leadership', 'Planning', 'Statistics', 'Feedback', 'Time management'])),
  ])

CARD = {
  'shear-balance': dict(card_title='Floating-element shear-force balance', status=['Internship · NC State', 'Finished'], dates='Jun 2026 → Aug 2026',
      lede="I designed it, ran the FEA and drew up the five-sheet drawing package. When a grad student's similar rig showed heavy friction losses, I took his suggestion and switched to a $159 ball-bearing carriage.",
      org=dict(word='NC STATE', sub='Turbulent Shear Flow Laboratory', name='NC State University', bg='#cc0000', logo='images/logo-ncstate.svg', logo_w='78%'),
      thumb_tint='#e9edf3'),
  'ttbw': dict(card_title='Transonic truss-braced wing review', status=['Research · Duke', 'Published'], dates='AIAA AVIATION · Jun 2026',
      lede="I wrote this AIAA paper on my own from 53 sources, then presented it at AVIATION 2026 with two of the authors I'd cited in the room.",
      org=dict(word='DUKE', sub='Mechanical Engineering &amp; Materials Science', name='Duke University', bg='#00539b', logo='images/logo-duke.svg', logo_h=17)),
  'forward-closure': dict(card_title='Unified forward closure', status=['Project', 'Flown'], dates='Duke Aero · Aug 2025 → present',
      lede='We used to machine three forward closures for every motor. I redesigned them as one part, and that part flew.',
      org=dict(word='DUKE AERO', sub='Solid Propulsion', name='Duke AERO', bg='#1d6363', logo='images/logo-duke-aero.svg', logo_w='70%')),
  'ge-bracket': dict(card_title='Jet engine bracket redesign', status=['Project', 'Final design'], dates='Duke ME 321 · Fall 2026',
      lede="For a class project, I redesigned a jet engine bracket for printed titanium, with a corrugated core inside. I picked the alloy myself and took the design through eleven versions, to 209 g, 65.7% lighter than the solid course model.",
      org=dict(word='ME 321', sub='ME 321 · Analysis for Design', name='Duke University', bg='#012169', logo='images/logo-duke.svg', logo_h=17)),
  'happy-meal': dict(card_title='Modular Happy Meal train', status=['Project', 'Toy Fair 2025'], dates='Duke · Spring 2025',
      lede='I modeled most of this Happy Meal train in Onshape. Kids swap the heads to build their own, and it costs $0.31 to make.',
      org=dict(word='EGR CORP', sub='Toy design · 2025 Toy Fair', name='EGR Corp', bg='#ffffff', fg='#1d1f24', logo='images/logo-egr-corp.webp', logo_w='88%', logo_h='70%')),
  'playseat': dict(card_title='Accessible PlaySeat', status=['Project', 'Delivered'], dates='Duke EGR 101 · Sep 2024 → Dec 2024',
      lede='We built a play seat for a three-year-old who loves Formula 1. The first time he sat in it, we learned the wheels were in the wrong place.',
      org=dict(word='DUKE', sub='EGR 101 · Engineering Design', name='Duke University', bg='#0577b1', logo='images/logo-duke.svg')),
  'issdc': dict(card_title='ISSDC captain, then advisor', status=['Leadership', 'Global Champion'], dates='Sep 2021 → Aug 2024',
      lede='I designed space settlements against the clock for three years, and my company won the 2023 Global Finals at Kennedy Space Center.',
      org=dict(word='ISSDC', sub='Space settlement design', name='International Space Settlement Design Competition', bg='#0b0d12', logo='images/logo-issdc.webp', logo_w='40%', logo_h='58%')),
  'teaching': dict(card_title='Teaching assistant, Duke', status=['Leadership', 'Ongoing'], dates='Aug 2025 → present',
      lede='I TA EGR 105, the computing class I took my first semester, and grade for ME 221.',
      org=dict(word='EGR 105<br>ME 221', sub='EGR 105 · ME 221 · Teaching Assistant', name='Duke University', bg='#012169', small=True, logo='images/logo-duke.svg', logo_h=17)),
  'coaching': dict(card_title='Student coach, Tsinghua International School', status=['Leadership', 'Finished'], dates='Sep 2020 → May 2024',
      lede='I coached middle schoolers in Beijing for four years while playing varsity myself, and became head coach of two teams.',
      org=dict(word='TIS', sub='Athletics · Beijing', name='Tsinghua International School', bg='#82318e', logo='images/logo-tis.webp', logo_w='84%')),
}
for _slug, _extra in CARD.items():
    _tint = _extra.pop('thumb_tint', None)
    P_[_slug].update(_extra)
    if _tint: P_[_slug]['thumb']['tint'] = _tint

# ---------------------------------------------------------------- build project pages
def next_of(i): return ORDER[(i + 1) % len(ORDER)]

def card(slug, P, delay=0.0):
    d = P_[slug]
    href = f'{P}{d["kind"]}/{slug}.html'
    status = ' '.join(f'<span class="{"k" if n == 0 else ""}">{x}</span>' for n, x in enumerate(d['status']))
    return f'''<article class="card" data-reveal style="--d:{delay:.2f}s">
  <a href="{href}">
    {media(d)}
    <div class="card-info"><h3>{d["card_title"]}</h3> <div class="status">{status}</div> <span class="dates">{d["dates"]}</span> <p>{d["lede"]}</p></div>
  </a>
</article>'''

LOGO_AR = {'images/logo-duke-aero.svg': 3405 / 966, 'images/logo-ncstate.svg': 121.25 / 11, 'images/logo-duke.svg': 140 / 50,
           'images/logo-egr-corp.webp': 604 / 246, 'images/logo-issdc.webp': 1.0, 'images/logo-tis.webp': 1600 / 274}
LOGO_SCALE = {'images/logo-duke-aero.svg': 1.3, 'images/logo-egr-corp.webp': 1.5, 'images/logo-issdc.webp': 1.1}

def org_mark(d, P):
    """Small single-color organization mark for the project banner (a mask in the page's ink color, so it never clashes)."""
    o = d.get('org')
    if not o or not o.get('logo'):
        return ''
    ar = LOGO_AR.get(o['logo'], 2.5)
    h = (60 if ar < 1.4 else 44) * LOGO_SCALE.get(o['logo'], 1.0)   # thin or detailed marks get a little more room
    w = ar * h
    if w > 200:
        w, h = 200, 200 / ar
    src = f'{P}{o["logo"]}'
    sub = re.sub(r'<[^>]+>', ' ', o.get('sub', ''))
    return (f'<aside class="p-org fade-in" style="--d:.35s">'
            f'<span class="p-org-logo" role="img" aria-label="{esc(o["name"])}" style="--w:{w:.0f}px;--h:{h:.0f}px;--ar:{ar:.3f};-webkit-mask-image:url({src});mask-image:url({src})"></span>'
            f'<span class="label">{sub}</span></aside>')

# Key numbers under each project banner, all visible at once (same box style as the coaching stats).
# Every figure is stated on that page; keep them in sync if a page changes.
NUMS = {
    'shear-balance': [('$159', 'carriage and rail'), ('~40%', 'of measured shear lost to friction in the old interface'),
                      ('5 / 1', 'degrees of freedom held / free'), ('⌀.010', 'true position on the M4 pattern'),
                      ('16 Ra', 'finish on the flow-facing surfaces'), ('5', 'drawing sheets')],
    'forward-closure': [('3 → 1', 'closures per motor'), ('67%', 'fewer parts'), ('2', 'machining setups cut'),
                        ('1', 'port for both hydrostatic and hot fire'), ('Apr 2026', 'static hot fire'), ('Aug 2024', 'on Duke Aero since')],
    'ttbw': [('53', 'sources'), ('9', 'disciplines covered'), ('~23 EPNdB', 'cumulative margin to FAA Stage 4'),
             ('2.9 EPNdB', 'sideline margin under Stage 5'), ('100+', 'rehearsals before the talk'), ('$1,747', 'travel grant')],
    'ge-bracket': [('65.7%', 'lighter than the solid course model, at 209.4 g'), ('4', 'load cases, each its own FEA study'), ('688 MPa', 'allowable stress, yield over a 1.2 safety factor'),
                   ('1.2 mm', 'corrugation and shell walls (top skin 1.6 mm)'), ('237 kJ/kg', 'specific strength of my pick, 5th of the top 10'), ('11', 'versions, V1 to V12 (there was no V4)')],
    'happy-meal': [('$0.31', 'per unit in PETG'), ('3', 'swappable heads'), ('±0.01 mm', 'shaft collar bore'),
                   ('+0.55', 'Pugh score for the train'), ('100,000', 'units a week per press'), ('1.25 in', 'choke tube, passed')],
    'playseat': [('6 / 6', 'requirements verified, 1 by proxy'), ('15.72 lb', 'against a 20 lb target'), ('11', 'weeks, concept to delivery'),
                 ('4 ft', 'highest drop test survived'), ('10 ft / 20 s', 'mobility target, met on every surface'), ('0.6 in', 'largest gap allowed')],
    'teaching': [('78', 'students, 39 in each course'), ('2', 'courses, EGR 105 and ME 221'), ('2nd', "year TA'ing EGR 105")],
    'issdc': [('1st', '2023 Global Finals, Kennedy Space Center'), ('24–48 h', 'to design a settlement'), ('7,850', 'residents on Bellevistat'),
              ('33', 'repair robots, 11 of each type'), ('28%', 'residential oxygen on Alaskol'), ('0.15%', 'agricultural CO₂ on Alaskol')],
}

def nums_grid(slug):
    nums = NUMS.get(slug)
    if not nums:
        return ''
    cells = ''.join(f'<div><div class="big">{n}</div><div class="cap">{t}</div></div>' for n, t in nums)
    return f'<div class="stats nums" data-reveal>{cells}</div>\n  '

def project_page(i, kind, slug):
    d = P_[slug]; P = '../'
    gname, gi, gn = GROUP_OF[slug]
    back_href = '../index.html#' + ('work' if kind == 'work' else 'leadership')
    back_label = 'All work' if kind == 'work' else 'All leadership'
    count = f'{gname} {gi:02d} / {gn:02d}'
    meta = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in d['meta'])
    glance = ''.join(f'<div><dt>{k}</dt><dd>{v}</dd></div>' for k, v in d['glance'])
    toc = ''.join(f'<li><a href="#{sid}"><span>{n + 1:02d}</span>{name}</a></li>' for n, (sid, name, _) in enumerate(d['sections']))
    secs = ''.join(f'''
      <section class="p-sec" id="{sid}" data-reveal>
        <h2><span class="n">{n + 1:02d}</span>{name}</h2>
        {body}
      </section>''' for n, (sid, name, body) in enumerate(d['sections']))
    todo = f'\n      <!-- TODO: {d["todo"]} -->' if d.get('todo') else ''
    nk, ns = next_of(i); nd = P_[ns]
    main = f'''
<section class="p-hero">
  <div class="wrap">
    <div class="crumbs fade-in" style="--d:.05s">
      <a class="pill" href="{back_href}"><span class="arrow">←</span> {back_label}</a>
      <span class="label">{count}</span>
    </div>
    <div class="p-head">
      <div>
        <p class="label accent fade-in" style="--d:.1s">{d["cat"]}</p>
        <h1 class="split">{d["title"]}</h1>
        <p class="p-lede fade-in" style="--d:.55s">{d["lede"]}</p>
      </div>
      {org_mark(d, P)}
    </div>
    <dl class="meta-grid fade-in" style="--d:.7s">{meta}</dl>
  </div>
</section>

<div class="wrap">
  {nums_grid(slug)}{d["lead"]}
  <div class="p-body">
    <aside class="toc" aria-label="On this page"><p class="label">On this page</p><ol>{toc}</ol></aside>
    <div>
      <div class="glance" data-reveal><dl>{glance}</dl></div>{secs}{todo}
    </div>
  </div>
</div>

<section class="next">
  <div class="wrap">
    <a href="../{nk}/{ns}.html">
      <div><p class="label">Next · {GROUP_OF[ns][0]}</p><p class="t">{nd["card_title"]} <span class="arrow">→</span></p></div>
      {media(nd, hover=False)}
    </a>
  </div>
</section>'''
    title = f'{html.unescape(d["card_title"])} · Brian Yue'
    return page(title, d.get('desc') or d['lede'], P, kind, main, progress=True, path=f'{kind}/{slug}', schema=project_schema(kind, slug), share=share_image(slug))

# ---------------------------------------------------------------- home
def home():
    P = ''
    marquee_items = ['SolidWorks', 'Onshape', 'GD&amp;T · ASME Y14.5', 'Fits · ASME B4.1', 'FEA', 'Tolerance analysis', 'Load path design',
                     'Lathe', 'Mill', 'CNC · 3- and 5-axis', 'Wire EDM', 'Laser cutting', 'Additive friction stir deposition', 'Load cells', 'Python']
    mq = '<ul>' + ''.join(f'<li>{x}</li>' for x in marquee_items) + '</ul>'
    exp_cards = ''.join(card(s_, P, delay=n * 0.08) for n, s_ in enumerate(EXPER))
    proj_cards = ''.join(card(s_, P, delay=n * 0.08) for n, s_ in enumerate(PROJ))
    small_cards = ''.join(small_card(x, P, delay=n * 0.08) for n, x in enumerate(SMALL))
    lead_cards = ''.join(card(s_, P, delay=n * 0.08) for n, s_ in enumerate(LEAD))
    main = f'''
<section class="hero">
  <div class="hero-grid" aria-hidden="true"></div>
  <div class="xhair" aria-hidden="true"><div class="xl"></div><div class="yl"></div><div class="ro"></div></div>
  <div class="wrap hero-in">
    <figure class="view fade-in" style="--d:.15s">
      <span class="reg" aria-hidden="true"></span>
      <div class="portrait"><img src="images/portrait.jpg" data-dropin="images/portrait.jpg" fetchpriority="high" alt="Portrait of Brian Yue in a navy suit, standing in a stone archway at Duke."></div>
    </figure>
    <div>
      <p class="label kicker fade-in" style="--d:.05s">Mechanical engineering student · Duke University</p>
      <h1 class="display split">I design hardware and then <em>make it.</em></h1>
      <dl class="titleblock fade-in" style="--d:.7s">
        <div class="wide"><dt>What I do</dt><dd>{WHAT_I_DO}</dd></div>
        <div class="third"><dt>School</dt><dd>Duke University</dd></div>
        <div class="third"><dt>Degree</dt><dd>B.S.E. in Mechanical Engineering</dd></div>
        <div class="third"><dt>Certificate</dt><dd>Aerospace Engineering</dd></div>
        <div><dt>Graduating</dt><dd>May 2028</dd></div>
        <div><dt>Based in</dt><dd>Durham, NC</dd></div>
      </dl>
      <div class="actions fade-in" style="--d:.85s">
        <a class="pill solid" href="#work">See the work <span class="arrow">↓</span></a>
        <a class="pill" href="about.html">About me <span class="arrow">→</span></a>
        <a class="pill" href="mailto:{EMAIL}">{EMAIL} <span class="arrow">↗</span></a>
      </div>
    </div>
  </div>
</section>


<div class="marquee"><span class="marquee-label">Tools &amp; skills</span><div class="marquee-track" aria-hidden="true">{mq}</div><p class="sr-only">Tools and skills: {", ".join(marquee_items)}.</p></div>

<section class="section" id="work">
  <div class="wrap">
    <div class="sec-head" data-reveal>
      <div><p class="label">Selected work</p><h2>Experience &amp; projects</h2></div>
      <p>The longer write-ups, including the parts that weren't mine and what I'd do differently.</p>
    </div>
    <div class="group">
      <div class="sub-head" data-reveal><h3>Experience</h3><span class="label">Internship · research</span></div>
      <div class="cards">{exp_cards}</div>
    </div>
    <div class="group">
      <div class="sub-head" data-reveal><h3>Projects</h3><span class="label">Design team · coursework · client work</span></div>
      <div class="cards{" three" if len(PROJ) % 3 == 0 else ""}">{proj_cards}</div>
    </div>
  </div>
</section>

<section class="section" id="leadership">
  <div class="wrap">
    <div class="sec-head" data-reveal>
      <div><p class="label">Teams &amp; teaching</p><h2>Leadership</h2></div>
      <p>Mostly teams and students. Some of it goes back to high school in Beijing.</p>
    </div>
    <div class="cards three">{lead_cards}</div>
  </div>
</section>

<section class="section" id="smaller">
  <div class="wrap">
    <div class="sec-head" data-reveal>
      <div><p class="label">Class projects &amp; side work</p><h2>Smaller work</h2></div>
      <p>Shorter class projects, and one I went way overboard on. <a class="link" href="work/smaller-work.html">All three <span class="arrow">→</span></a></p>
    </div>
    <div class="cards three">{small_cards}</div>
  </div>
</section>

<section class="section" id="about-teaser">
  <div class="wrap split-2">
    <div class="portrait" data-reveal><img src="images/aiaa-sign.webp" loading="lazy" style="object-position: 50% 40%" alt="Brian Yue at the AIAA AVIATION 2026 forum in San Diego."></div>
    <div data-reveal style="--d:.1s">
      <p class="label">About</p>
      <p class="big-text" style="font-weight: 600; font-size: clamp(2rem, 4vw, 3.2rem); letter-spacing: -0.045em; line-height: 1.05">Beijing, then Durham.</p>
      <p class="big-text" style="margin-top:0"> <span>I'm a mechanical engineering junior at Duke working toward an aerospace certificate. Before that, I captained ISSDC teams and coached middle school volleyball and basketball in Beijing.</span></p>
      <div class="actions">
        <a class="pill solid" href="about.html">More about me <span class="arrow">→</span></a>
        <a class="pill" href="{RESUME}" target="_blank" rel="noopener">Résumé <span class="arrow">↗</span></a>
      </div>
    </div>
  </div>
</section>

<section class="section" id="personalTeaser"{{TEASER_HIDDEN}} data-prerendered>
  <div class="wrap">
    <div class="sec-head" data-reveal>
      <div><p class="label">Personal</p><h2>Outside the shop</h2><div class="pchips">{{TEASER_CHIPS}}</div></div>
      <a class="pill" href="personal.html">See everything <span class="arrow">→</span></a>
    </div>
    <div class="strip" data-reveal>{{TEASER_STRIP}}</div>
  </div>
</section>'''
    chips, strip = render_teaser(P)
    main = (main.replace('{TEASER_HIDDEN}', '' if HAS_PERSONAL else ' hidden')
                .replace('{TEASER_CHIPS}', chips).replace('{TEASER_STRIP}', strip))
    return page('Brian Yue · Mechanical Engineering', 'Brian Yue, Duke mechanical engineering student: instrument design, GD&T drawing packages, FEA, flight hardware, and a sole-author AIAA paper.', P, 'home', main, path='',
                schema=ld({"@type": "WebSite", "@id": SITE + '/#site', "name": "Brian Yue", "url": SITE + '/', "author": {"@id": PERSON_ID}}, PERSON))

# ---------------------------------------------------------------- about
def about():
    P = ''
    main = f'''
<section class="p-hero">
  <div class="wrap split-2">
    <div class="portrait" data-reveal><img src="images/portrait.jpg" data-dropin="images/portrait.jpg" alt="Portrait of Brian Yue in a navy suit, standing in a stone archway at Duke."></div>
    <div>
      <p class="label accent fade-in" style="--d:.05s">About</p>
      <h1 class="split">Beijing, then Durham.</h1>
      <div class="prose fade-in" style="--d:.5s">
        <p>I'm a mechanical engineering junior at Duke's Pratt School of Engineering, working toward a certificate in aerospace engineering. Before Duke I was at Tsinghua International School in Beijing, where I captained our ISSDC teams and, as a full-time student-athlete, coached middle school volleyball and basketball, ending as head coach of both girls' teams.</p>
        <p>At Duke I split my time between research, teaching, and Duke Aero's solid propulsion subteam, which I joined in August 2024.</p>
        <p>I got into space through <i>The Martian</i> when I was ten. What stuck with me wasn't the rescue, it was all the hardware that made it possible. Airplanes came from <i>Mayday: Air Crash Investigation</i>, which I'll admit is a strange way to fall in love with them, but every episode took an aircraft apart and explained how it worked. These days the part I enjoy most is watching something I drew turn into a part that works.</p>
        <p>I want to design flight hardware for space, aviation, or defense programs. I want to work across both hardware engineering and requirements definition, so I understand what the mission needs, in numbers and otherwise, and what it takes to make it real. After I graduate in May 2028, I plan to work full time as an engineer in aerospace or defense, at a government lab, a federal agency or in industry, since most of my work so far has been academic. I also plan to go on to a master's in propulsion, hypersonics, or aerospace structures.</p>
        <p>Outside engineering, I play trombone in the Duke University Marching Band, and I play volleyball and basketball.</p>
        <p>I'm a native speaker of English and Mandarin, and a US citizen.</p>
      </div>
      <div class="actions fade-in" style="--d:.7s; margin-top:28px">
        <a class="pill solid" href="{RESUME}" target="_blank" rel="noopener">Résumé (PDF) <span class="arrow">↗</span></a>
        <a class="pill" href="{LINKEDIN}" target="_blank" rel="noopener">LinkedIn <span class="arrow">↗</span></a>
      </div>
    </div>
  </div>
</section>

<section class="section">
  <div class="wrap cv">
    <div data-reveal>
      <h2>Experience</h2>
      <ul class="tl">
        <li><span class="when">2026</span><a href="work/shear-balance.html">Research Intern<span class="sub">Turbulent Shear Flow Laboratory, NC State</span></a></li>
        <li><span class="when">2025–26</span><a href="work/ttbw.html">Student Researcher<span class="sub">Duke MEMS, with Dr. Earl H. Dowell</span></a></li>
        <li><span class="when">2025–</span><a href="leadership/teaching.html">Undergraduate Teaching Assistant<span class="sub">EGR 105 and ME 221, Duke</span></a></li>
        <li><span class="when">2024–</span><a href="work/forward-closure.html">Solid Propulsion Subteam<span class="sub">Duke Aero, since August 2024</span></a></li>
        <li><span class="when">2021–24</span><a href="leadership/issdc.html">Captain, then Student Advisor<span class="sub">International Space Settlement Design Competition</span></a></li>
        <li><span class="when">2020–24</span><a href="leadership/coaching.html">Student Coach<span class="sub">Tsinghua International School athletics, Beijing</span></a></li>
      </ul>
      <h2 style="margin-top:48px">Education</h2>
      <ul class="tl">
        <li><span class="when">2028</span><span>B.S.E. Mechanical Engineering, Certificate in Aerospace Engineering<span class="sub">Duke University, Pratt School of Engineering · GPA 3.776</span></span></li>
      </ul>
      <h2 style="margin-top:48px">Honors</h2>
      <ul class="tl">
        <li><span class="when">2026</span><span>Bellman Gift Travel Grant, $1,747<span class="sub">Duke MEMS</span></span></li>
        <li><span class="when">2024</span><span>Dean's List with Distinction<span class="sub">Duke Pratt School of Engineering</span></span></li>
        <li><span class="when">2023</span><span>Global Champion<span class="sub">ISSDC, Kennedy Space Center</span></span></li>
        <li><span class="when">2022</span><span>Best Representor<span class="sub">ISSDC China Finals, 2021–22 season</span></span></li>
      </ul>
    </div>
    <div class="skills" data-reveal style="--d:.1s">
      <h2>Skills</h2>
      <dl>
        <div><dt>CAD &amp; design</dt><dd>SolidWorks, Onshape, GD&amp;T (datum reference frames, positional tolerancing, surface finish), engineering drawings, BOMs, DFM/DFA</dd></div>
        <div><dt>Analysis</dt><dd>SolidWorks Simulation (FEA and topology studies), hand calculations, tolerance and load path analysis, measurement system design, trade studies, root cause analysis, ANSYS Granta EduPack</dd></div>
        <div><dt>Fabrication</dt><dd>Lathe, mill, drill press, band saw, CNC (3- and 5-axis), wire EDM, metallographic grinding and polishing, laser cutting, 3D printing, additive friction stir deposition, load cell integration</dd></div>
        <div><dt>Materials testing</dt><dd>Metallography, fractography, tensile testing, exposure to SEM</dd></div>
        <div><dt>Computing &amp; data</dt><dd>Python (NumPy, Matplotlib) for test-data processing; DAQ data collection in solid mechanics and dynamics labs</dd></div>
        <div><dt>Writing &amp; leadership</dt><dd>Technical writing (sole-author AIAA paper), proposal writing and presenting to judges (ISSDC captain), teaching (EGR 105) and coaching</dd></div>
        <div><dt>Standards</dt><dd>ASME Y14.5, ASME B4.1</dd></div>
        <div><dt>Coursework</dt><dd>Mechanics of Solids (EGR 201), Structure &amp; Properties of Solids (ME 221), Dynamics (EGR 244: a gravity car whose run time I predicted from a dynamic model, then tested), Thermodynamics (ME 331), Mechatronics, Space Systems Design (ME 490-04), ME Analysis for Design (ME 321), Fluid Mechanics (ME 336), Aircraft Propulsion (ME 490-05); spring 2027: Aircraft Performance, Constructal Theory and Design, Controls</dd></div>
        <div><dt>Memberships</dt><dd>AIAA and ASME student member since 2024</dd></div>
      </dl>
    </div>
  </div>
</section>'''
    return page('About · Brian Yue', 'About Brian Yue, a Duke mechanical engineering student: experience, education, honors, and skills in CAD, GD&T, FEA, and machining.', P, 'about', main, path='about',
                schema=ld({"@type": "ProfilePage", "@id": SITE + '/about', "url": SITE + '/about', "name": "About Brian Yue", "mainEntity": {"@id": PERSON_ID}}, PERSON))


# ---------------------------------------------------------------- animated card posters (smaller work)
# Dark, pointer-reactive posters driven by small physics loops in assets/site.js (data-anim). Still at rest.
STARS = '<circle cx="162" cy="60" r="0.6" opacity="0.18"/><circle cx="268" cy="146" r="0.6" opacity="0.56"/><circle cx="107" cy="34" r="1.2" opacity="0.18"/><circle cx="45" cy="170" r="1.6" opacity="0.21"/><circle cx="112" cy="251" r="0.6" opacity="0.41"/><circle cx="198" cy="391" r="0.6" opacity="0.40"/><circle cx="67" cy="168" r="1.6" opacity="0.20"/><circle cx="154" cy="326" r="0.8" opacity="0.20"/><circle cx="286" cy="75" r="0.6" opacity="0.40"/><circle cx="31" cy="24" r="0.8" opacity="0.37"/><circle cx="266" cy="311" r="1.2" opacity="0.41"/><circle cx="227" cy="120" r="0.8" opacity="0.46"/><circle cx="122" cy="230" r="1.6" opacity="0.37"/><circle cx="172" cy="180" r="1.6" opacity="0.59"/><circle cx="59" cy="167" r="1" opacity="0.22"/><circle cx="244" cy="16" r="0.6" opacity="0.49"/><circle cx="287" cy="350" r="1" opacity="0.30"/><circle cx="175" cy="199" r="1.2" opacity="0.18"/><circle cx="47" cy="108" r="0.6" opacity="0.18"/><circle cx="351" cy="259" r="1.2" opacity="0.28"/><circle cx="193" cy="267" r="0.6" opacity="0.57"/><circle cx="178" cy="244" r="1.2" opacity="0.18"/><circle cx="384" cy="52" r="0.8" opacity="0.33"/><circle cx="458" cy="199" r="0.8" opacity="0.35"/><circle cx="275" cy="353" r="1.2" opacity="0.54"/><circle cx="139" cy="166" r="1" opacity="0.46"/><circle cx="190" cy="92" r="0.6" opacity="0.23"/><circle cx="116" cy="93" r="1.2" opacity="0.52"/><circle cx="91" cy="113" r="0.8" opacity="0.34"/><circle cx="185" cy="227" r="0.8" opacity="0.46"/><circle cx="258" cy="247" r="0.6" opacity="0.36"/><circle cx="435" cy="381" r="1.6" opacity="0.33"/><circle cx="199" cy="41" r="1.2" opacity="0.18"/><circle cx="34" cy="84" r="0.8" opacity="0.20"/><circle cx="300" cy="41" r="1.6" opacity="0.22"/><circle cx="51" cy="145" r="0.6" opacity="0.18"/><circle cx="104" cy="150" r="1" opacity="0.58"/><circle cx="301" cy="190" r="0.6" opacity="0.53"/><circle cx="497" cy="186" r="1.2" opacity="0.29"/><circle cx="72" cy="300" r="1" opacity="0.37"/><circle cx="346" cy="207" r="0.8" opacity="0.58"/><circle cx="264" cy="59" r="1.6" opacity="0.56"/><circle cx="379" cy="119" r="0.6" opacity="0.46"/><circle cx="131" cy="147" r="0.8" opacity="0.31"/><circle cx="111" cy="217" r="1.6" opacity="0.30"/><circle cx="112" cy="325" r="0.8" opacity="0.51"/>'

def _anim_frame(kind, inner, labels):
    """Shared shell: cursor spotlight, the scene, and corner labels. The labels are SVG text in the same 500 x 400 frame as
    the art, so they scale with the card and stay put even when a visitor's browser enlarges small text."""
    tl, bl, br = labels
    hud = (f'<svg class="anim-svg hud" viewBox="0 0 500 400" aria-hidden="true" focusable="false">'
           f'<text x="25" y="40" class="hk">{tl}</text><text x="25" y="374" class="hk">{bl}</text>'
           f'<text x="475" y="374" class="hk end">{br}</text></svg>')
    return f'<span class="spot" aria-hidden="true"></span>{inner}{hud}'


def anim_iss():
    trail = ''.join('<line x1="0" y1="0" x2="0" y2="0"/>' for _ in range(28))
    inner = f'''<svg class="anim-svg iss" viewBox="0 0 500 400" aria-hidden="true" focusable="false">
  <defs><radialGradient id="iss-earth" cx="38%" cy="32%" r="78%"><stop offset="0" stop-color="#2c3036"/><stop offset="1" stop-color="#0c0e10"/></radialGradient>
  <radialGradient id="iss-glow"><stop offset=".55" stop-color="#f08a4b" stop-opacity="0"/><stop offset=".78" stop-color="#f08a4b" stop-opacity=".16"/><stop offset="1" stop-color="#f08a4b" stop-opacity="0"/></radialGradient>
  <radialGradient id="iss-flare"><stop offset="0" stop-color="#fff3e6"/><stop offset=".35" stop-color="#f08a4b"/><stop offset="1" stop-color="#f08a4b" stop-opacity="0"/></radialGradient></defs>
  <g class="par far">{STARS}</g>
  <g class="par near">
    <circle cx="250" cy="200" r="138" class="iss-orbit"/>
    <circle cx="250" cy="200" r="103" fill="url(#iss-glow)"/>
    <circle cx="250" cy="200" r="91" class="iss-atm"/>
    <circle cx="250" cy="200" r="80" fill="url(#iss-earth)" class="iss-earth"/>
    <g class="iss-trail">{trail}</g>
    <g class="iss-st" transform="translate(161.3 94.3)"><circle r="16" fill="url(#iss-flare)" class="iss-flare" opacity="0"/><circle r="5" class="iss-dot"/></g>
  </g>
</svg>'''
    return _anim_frame('iss', inner, ('Team SkyFall · EGR 105', 'Alt <tspan class="hv alt">420</tspan> km', 'Gravity + drag · RK4'))

def anim_snap():
    top_arm = '<polygon points="110,96 374,96 374,112 362,128 351,128 343,114 134,119"/>'
    strain_arm = top_arm.replace('<polygon', '<polygon fill="url(#strain)"')
    def arm(cls, flip):
        g = f'<g class="arm {cls}"><g class="arm-shape">{top_arm}</g><g class="arm-strain" opacity="0">{strain_arm}</g></g>'
        return f'<g transform="matrix(1 0 0 -1 0 400)">{g}</g>' if flip else g
    inner = f'''<svg class="anim-svg snap" viewBox="0 0 500 400" aria-hidden="true" focusable="false">
  <defs><linearGradient id="strain" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="#ff5a36"/><stop offset=".22" stop-color="#f08a4b"/><stop offset=".6" stop-color="#f6c36b" stop-opacity=".5"/><stop offset="1" stop-color="#f6c36b" stop-opacity="0"/></linearGradient>
  <pattern id="snap-grid" width="20" height="20" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".9" fill="#ffffff" opacity=".13"/></pattern></defs>
  <g class="par far"><rect x="-40" y="-40" width="580" height="480" fill="url(#snap-grid)"/></g>
  <g class="par near">
    <g class="cube"><rect x="150" y="125" width="150" height="150" rx="3"/><path d="M150 155h150M150 185h150M150 215h150M150 245h150" class="layers"/></g>
    <rect x="110" y="96" width="24" height="208" class="wall"/>
    {arm("top", False)}{arm("bot", True)}
    <circle cx="362" cy="128" r="8" class="snapring" opacity="0"/><circle cx="362" cy="272" r="8" class="snapring" opacity="0"/>
    <text x="242" y="338" text-anchor="middle" class="eps"><tspan class="nc">ε</tspan> max 6.3 × 10<tspan class="nc">⁻³</tspan> · root corner</text>
  </g>
</svg>'''
    return _anim_frame('snap', inner, ('Snap-fit · FEA check', 'Move to push · pull', 'FOS ≈ 2.9'))

# nozzle exits in images/card-vanguard.webp (% of width, % of height) and plume angle, measured from the 3D model
VANGUARD_NOZZLES = ((65.07, 54.3, 14.5), (63.5, 61.29, 16.2), (67.39, 55.81, 14.7))

def anim_vanguard(src, alt):
    plumes = ''.join(f'<span class="plume" style="--nx:{x}%;--ny:{y}%;--na:{a}deg"></span>' for x, y, a in VANGUARD_NOZZLES)
    inner = (f'<canvas class="warp" aria-hidden="true"></canvas>'
             f'<div class="ship"><img src="{{{{P}}}}{src}" loading="lazy" alt="{esc(alt)}">{plumes}</div>')
    return _anim_frame('fly', inner, ('Duke Vanguard · 1:1.7', 'Onshape · PLA', 'Thrust <tspan class="hv thr">0</tspan>%'))

# ---------------------------------------------------------------- smaller work (its own page + a row of cards on home)
SMALL = [
  dict(id='iss-deorbit', title='Simulating the ISS deorbit', label='EGR 105 · Fall 2024 · Team project',
       card='Our team simulated the ISS falling out of orbit. I wrote the orbital decay code, RK4 integrator and all.',
       thumb=dict(anim='iss'),
       prose="For a team project in EGR 105, Computing for Engineers, we simulated the International Space Station deorbiting. I wrote the orbital decay script. It treats the station as a point mass under Earth's gravity and aerodynamic drag, takes air density from the 1976 U.S. Standard Atmosphere, and steps the orbit forward with a fourth-order Runge-Kutta integrator I wrote by hand in Python. The project reported the station's altitude at each critical threshold and animated the whole descent.",
       figs=lambda: video(None, 'Team SkyFall ISS deorbit demonstration video', 'Fig. 1', "Team SkyFall's demonstration video, with the animation of the full deorbit. Plays from YouTube.", yt='yojsCxUHBxU', max_w=980, poster='images/iss-deorbit-poster.webp')),
  dict(id='snap-fit-fea', title='Checking a snap-fit with FEA', label='ME 321 · Fall 2026',
       card='I ran the FEA on a printed snap-fit grip, then printed it to check that it really snaps.',
       thumb=dict(anim='snap'),
       prose="A 3D-printed snap-fit grip that holds a 38 mm cube, for an ME 321 lab. My part here was the check, not the sizing. I ran a SolidWorks static study with the tab pushed 1.5 mm, a margin over the real 1.2 mm, which put the peak strain at 6.3 × 10⁻³ and the minimum factor of safety near 2.9, both at the inner arm-to-wall corner. That corner is sharp, so part of that peak is a stress singularity, and I wouldn't trust the exact number until it's filleted and the mesh converges. Then I printed and tested it: the cube snaps in, holds, and slides back out with a firm pull.",
       figs=lambda: row(fig('images/me321-grip-fos.webp', 'SolidWorks factor-of-safety plot of the U-shaped grip, mostly red, with the minimum of about 2.9 marked at the inner corner.', 'Fig. 2', 'Factor of safety: minimum about 2.9, at the inner arm-to-wall corner.', 1400, 717, group='me321'),
                         fig('images/me321-grip-strain.webp', 'SolidWorks strain plot of the grip, highest along the arm near the corner.', 'Fig. 3', 'Strain under the 1.5 mm tab displacement: peak 6.3 × 10⁻³.', 1400, 716, group='me321'))
                    + '<div class="row" data-reveal style="max-width: 560px">' + fig('images/me321-grip-print.webp', 'A purple 3D-printed grip holding a purple printed cube between its two arms, on a shop bench.', 'Fig. 4', 'Printed and assembled: the cube held in the grip.', 682, 511, group='me321') + '</div>'),
  dict(id='vanguard', title='Space Shuttle <i>Vanguard</i>', label='EGR 101 · Fall 2024',
       card='I went way overboard on a CAD assignment for EGR 101, lettering and all.',
       thumb=dict(anim='vanguard', src='images/card-vanguard.webp', alt='Render of the Vanguard shuttle model with its raised lettering'),
       prose='For a CAD assignment in EGR 101, my first semester at Duke, I went well past what was asked just for fun. I modeled a 4.9-inch Space Shuttle in Onshape, with DUKE and VANGUARD lettering and three engine bells, to print in PLA, and made a fully dimensioned drawing of it.',
       figs=lambda: model3d('shuttle', 'Interactive 3D model of a small Space Shuttle with a tail fin, three engine bells, and VANGUARD lettering along its back.', 'Fig. 5', 'The <i>Vanguard</i> model in 3D. Drag to rotate.', max_w=980)
                    + row(fig('images/dwg-shuttle-2400.webp', 'Drawing of the Space Shuttle Duke Vanguard model: top, right, front and isometric views at 1:1.7 scale, dimensioned in inches, PLA plastic, drawn by Brian Yue on 09/27/2024.', 'Fig. 6', 'Its drawing: four views, dimensioned in inches. Click to zoom.', 1000, 773, group='shuttle'))),
]

def small_card(x, P, delay=0.0):
    t = x['thumb']
    kind = t['anim']
    inner = {'iss': anim_iss, 'snap': anim_snap}[kind]() if kind != 'vanguard' else anim_vanguard(t['src'], t['alt'])
    da = {'iss': 'iss', 'snap': 'snap', 'vanguard': 'fly'}[kind]
    return f'''<article class="card mini" data-reveal style="--d:{delay:.2f}s">
  <a href="{P}work/smaller-work.html#{x["id"]}">
    <div class="media anim a-dark a-{da}" data-anim="{da}">{inner}<span class="go">View <span class="arrow">→</span></span></div>
    <div class="card-info"><h3>{x["title"]}</h3> <span class="dates">{x["label"]}</span> <p>{x["card"]}</p></div>
  </a>
</article>'''

def smaller_work():
    P = '../'
    groups = ''.join(f'''
  <section class="group" id="{x["id"]}">
    <div class="sub-head" data-reveal><h3>{x["title"]}</h3><span class="label">{x["label"]}</span></div>
    <div class="prose" data-reveal><p>{x["prose"]}</p></div>
    <div class="figs">{x["figs"]()}</div>
  </section>''' for x in SMALL)
    main = f'''
<section class="p-hero">
  <div class="wrap">
    <div class="crumbs fade-in" style="--d:.05s">
      <a class="pill" href="../index.html#smaller"><span class="arrow">←</span> All work</a>
      <span class="label">{len(SMALL)} projects</span>
    </div>
    <p class="label accent fade-in" style="--d:.1s">Class projects · side work</p>
    <h1 class="split">Smaller work</h1>
    <p class="p-lede fade-in" style="--d:.55s">Class projects that didn't need a full page each, plus one I went way overboard on.</p>
  </div>
</section>

<div class="wrap sw">{groups}
</div>'''
    return page('Smaller work · Brian Yue', 'Smaller projects by Brian Yue: an ISS deorbit simulation, an FEA check on a snap-fit, and a 3D-printable Space Shuttle model.', P, 'work', main, path='work/smaller-work',
                schema=ld(crumbs(('Brian Yue', SITE + '/'), ('Work', SITE + '/#smaller'), ('Smaller work', SITE + '/work/smaller-work')), PERSON_REF))

# ---------------------------------------------------------------- personal
def personal():
    P = ''
    main = '''
<section class="p-hero">
  <div class="wrap">
    <p class="label accent fade-in" style="--d:.05s">Personal</p>
    <h1 class="split">Outside the shop.</h1>
    <p class="p-lede fade-in" style="--d:.5s">Volleyball, basketball, music, and photography: what I do away from engineering.</p>
  </div>
</section>
<section class="wrap" style="padding-bottom: clamp(72px, 10vw, 128px)">
  <nav class="ptiles fade-in" style="--d:.7s" id="ptiles" aria-label="Categories">{TILES}</nav>
  <div id="psections" data-prerendered>{SECS}</div>
</section>'''
    TILES, SECS = render_personal(P)
    main = main.replace('{TILES}', TILES).replace('{SECS}', SECS)
    return page('Personal · Brian Yue', 'Volleyball, basketball, music, and photography: what Brian Yue does away from engineering.', P, 'personal', main, path='personal', schema=ld(crumbs(('Brian Yue', SITE + '/'), ('Personal', SITE + '/personal')), PERSON_REF))

# ---------------------------------------------------------------- write
_DISPLAY_IMG = re.compile(r'(\ssrc="|url\()((?:\.\./)*/?)(images/[^"/)]+\.(?:webp|jpe?g|png))(?=[")])')
_DISPLAY_MAP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'display_map.json')
DISPLAY_MAP = json.load(open(_DISPLAY_MAP)) if os.path.exists(_DISPLAY_MAP) else {}

def use_display_copies(rel, html):
    """Point this page's on-page images (<img src>, masked logos) at the lighter copies sized for this page
    (tools/make_display_images.py writes them and tools/display_map.json). Links are untouched, so the
    lightbox still opens the full original."""
    swaps = DISPLAY_MAP.get(rel, {})
    def sub(m):
        lead, prefix, path = m.groups()
        copy = swaps.get(path)
        return f'{lead}{prefix}{copy}' if copy and os.path.exists(os.path.join(OUT, copy)) else m.group(0)
    return _DISPLAY_IMG.sub(sub, html) if swaps else html

def write(rel, text):
    text = use_display_copies(rel.replace(os.sep, '/'), text) if rel.endswith('.html') else text
    path = os.path.join(OUT, rel)
    os.makedirs(os.path.dirname(path) or OUT, exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)
    print('wrote', rel, len(text))

def not_found():
    P = '/'   # root-absolute: this page is served at whatever broken URL was typed
    main = '''
<section class="p-hero" style="min-height: 62vh">
  <div class="wrap">
    <p class="label accent fade-in" style="--d:.05s">Error 404 · page not found</p>
    <h1 class="split">This part isn't in the assembly.</h1>
    <p class="p-lede fade-in" style="--d:.5s">The page you're looking for doesn't exist, or it moved. Try one of these instead.</p>
    <div class="actions fade-in" style="--d:.7s; margin-top: 32px">
      <a class="pill solid" href="/">Home <span class="arrow">→</span></a>
      <a class="pill" href="/#work">Work</a>
      <a class="pill" href="/#leadership">Leadership</a>
      <a class="pill" href="/about.html">About</a>
    </div>
  </div>
</section>'''
    out = page('Page not found · Brian Yue', 'This page does not exist.', P, 'none', main)
    return out.replace('<meta name="description"', '<meta name="robots" content="noindex">\n<meta name="description"', 1)

def sitemap():
    import datetime
    today = datetime.date.today().isoformat()
    paths = [''] + ['about', 'personal'] + [f'{k}/{s_}' for k, s_ in ORDER] + ['work/smaller-work']
    urls = ''.join(f'  <url><loc>{SITE}/{x}</loc></url>\n' for x in paths)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n'

# ---------------------------------------------------------------- link previews (what a shared link shows on LinkedIn, in messages, in Slack)
# Home, About, Personal and Smaller work show the main card (images/og-card.png, from make_brand.py). Each project page
# shows its own: images/og/<slug>.jpg, drawn by tools/make_share_cards.py from the inputs below.
SHARE_INPUTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'share_cards.json')
SHARE_DONE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'share_cards.done.json')

def share_image(slug):
    rel = f'images/og/{slug}.jpg'
    return rel if os.path.exists(os.path.join(OUT, rel)) else None

def share_cards():
    """Write what each project's preview card shows, and say so if a card on disk was drawn from older text."""
    cards = {}
    for kind, slug in ORDER:
        d = P_[slug]; t = d.get('thumb', {})
        c = dict(label=plain(d['cat']), title=plain(d['card_title']),
                 foot=plain(d['status'][0] if '·' in d['status'][0] else ' · '.join(d['status'])))
        if t.get('src'):
            c.update(image=t['src'], fit=t.get('mode') == 'fit', pos=t.get('pos', '50% 50%'), tint=t.get('tint', ''))
        else:   # no photo: the organization tile's colour and wording
            c.update(big=d['org']['word'].split('<br>'), bg=d['org']['bg'])
        cards[slug] = c
    with open(SHARE_INPUTS, 'w', encoding='utf-8') as f:
        json.dump(cards, f, indent=1, ensure_ascii=False); f.write('\n')
    done = json.load(open(SHARE_DONE, encoding='utf-8')) if os.path.exists(SHARE_DONE) else {}
    stale = [k for k, v in cards.items() if done.get(k) != v or not share_image(k)]
    if stale:
        print('NOTE: link-preview cards out of date for', ', '.join(stale), '-> run: python3 tools/make_share_cards.py, then this script again')

def llms():
    """llms.txt: a plain-text index of the site for AI assistants and other tools that read pages for people.
    Built from the same text as the cards, so it can't drift from the site."""
    def item(kind, slug):
        d = P_[slug]
        return f'- [{plain(d["card_title"])}]({SITE}/{kind}/{slug}): {plain(" · ".join(d["status"] + [d["dates"]]))}. {plain(d["lede"])}'
    small = [f'- [{plain(x["title"])}]({SITE}/work/smaller-work#{x["id"]}): {plain(x["label"])}. {plain(x["card"])}' for x in SMALL]
    text = '\n'.join([
        '# Brian Yue', '',
        f'> {PERSON["description"]} B.S.E. in Mechanical Engineering, graduating May 2028. Based in Durham, NC. {plain(WHAT_I_DO)}', '',
        'This is my portfolio. Every page is plain HTML and readable without JavaScript. The project pages say what was mine, what was a teammate\'s, and what I would do differently.', '',
        '## Contact',
        f'- Email: {EMAIL}', f'- LinkedIn: {LINKEDIN}', f'- [Résumé (PDF)]({SITE}/{RESUME})',
        f'- [About]({SITE}/about): background, education, honors, skills and coursework', '',
        '## Experience', *[item('work', s_) for s_ in EXPER], '',
        '## Projects', *[item('work', s_) for s_ in PROJ], '',
        '## Leadership', *[item('leadership', s_) for s_ in LEAD], '',
        '## Smaller work', *small, '',
        '## Optional', f'- [Personal]({SITE}/personal): volleyball, basketball, music and photography', ''])
    # plain ASCII: the file is served as text/plain with no charset, so accents and arrows could arrive garbled
    for a, b in ((' · ', ', '), (' → ', ' to '), ('–', '-'), ('é', 'e'), ('’', "'")):
        text = text.replace(a, b)
    assert text.isascii(), sorted(set(c for c in text if not c.isascii()))
    return text

# The résumé lives in the repository as resume.pdf, and that address keeps working for links already out there.
# The site links to a copy whose name says whose it is, so it isn't one more "resume.pdf" in a recruiter's downloads.
if os.path.exists(os.path.join(OUT, 'resume.pdf')):
    shutil.copyfile(os.path.join(OUT, 'resume.pdf'), os.path.join(OUT, RESUME))

share_cards()
write('index.html', home())
write('llms.txt', llms())
write('404.html', not_found())
write('sitemap.xml', sitemap())
write('about.html', about())
write('personal.html', personal())
write('work/smaller-work.html', smaller_work())
for i, (kind, slug) in enumerate(ORDER):
    write(f'{kind}/{slug}.html', project_page(i, kind, slug))
