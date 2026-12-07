#!/usr/bin/env python3
"""Build static language copies of site/index.html for SEO.

  python3 tools/site_langs.py extract   -> tools/i18n/en.json (strings to translate)
  python3 tools/site_langs.py build     -> site/<lang>/index.html + hreflang + sitemap

Translations live in tools/i18n/<lang>.json as {"English": "Translated"}.
English stays at /, each language gets /<lang>/ with its own title, meta,
canonical, hreflang set and JSON-LD. Missing strings fall back to English.
"""
import html, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'site')
I18N = os.path.join(ROOT, 'tools', 'i18n')
BASE = 'https://neesmo.eu'
LANGS = {'it': 'Italiano', 'fr': 'Français', 'de': 'Deutsch', 'es': 'Español',
         'pt': 'Português', 'nl': 'Nederlands', 'pl': 'Polski', 'sv': 'Svenska'}
OG_LOCALE = {'en': 'en_GB', 'it': 'it_IT', 'fr': 'fr_FR', 'de': 'de_DE', 'es': 'es_ES',
             'pt': 'pt_PT', 'nl': 'nl_NL', 'pl': 'pl_PL', 'sv': 'sv_SE'}
SKIP_BLOCKS = re.compile(r'(<(script|style|svg)\b[\s\S]*?</\2>)', re.I)
TEXT = re.compile(r'(^|>)([^<>]+)(?=<|$)')
ATTR = re.compile(r'\b(alt|aria-label|title|placeholder)="([^"]*)"')
META = re.compile(r'(<meta (?:name|property)="(?:description|og:title|og:description|twitter:title|twitter:description)" content=")([^"]*)(")')
TITLE = re.compile(r'(<title>)([^<]*)(</title>)')
LDJSON = re.compile(r'(<script type="application/ld\+json">)([\s\S]*?)(</script>)')
LD_KEYS = {'description', 'name', 'text'}
KEEP = re.compile(r'^[\W\d_]*$|^(ok|tmux|OmniRoute|graphify|claude-mem|NEESMO|Neesmo|\$ .*|.*@neesmo\.eu|© .*)$')


def translatable(t):
    return bool(t) and not KEEP.match(t)


def split_body(s):
    i = s.index('<body')
    return s[:i], s[i:]


def walk_text(chunk, fn):
    """Apply fn(text)->text to text nodes and attrs outside script/style/svg."""
    def plain(seg):
        seg = TEXT.sub(lambda m: m.group(1) + sub_keep_space(m.group(2), fn), seg)
        return ATTR.sub(lambda m: f'{m.group(1)}="{esc_attr(fn(html.unescape(m.group(2))))}"', seg)
    out, pos = [], 0
    for m in SKIP_BLOCKS.finditer(chunk):
        out.append(plain(chunk[pos:m.start()]))
        out.append(m.group(0))
        pos = m.end()
    out.append(plain(chunk[pos:]))
    return ''.join(out)


def sub_keep_space(raw, fn):
    t = html.unescape(raw).strip()
    if not t:
        return raw
    lead = raw[:len(raw) - len(raw.lstrip())]
    trail = raw[len(raw.rstrip()):]
    return lead + html.escape(fn(t), quote=False) + trail


def esc_attr(t):
    return html.escape(t, quote=True)


def ld_walk(o, fn):
    if isinstance(o, dict):
        return {k: (fn(v) if k in LD_KEYS and isinstance(v, str) else ld_walk(v, fn)) for k, v in o.items()}
    if isinstance(o, list):
        return [ld_walk(v, fn) for v in o]
    return o


def collect(s):
    seen = []
    def add(t):
        t = t.strip()
        if translatable(t) and t not in seen:
            seen.append(t)
        return t
    head, body = split_body(s)
    TITLE.sub(lambda m: add(html.unescape(m.group(2))) and m.group(0), head)
    META.sub(lambda m: add(html.unescape(m.group(2))) and m.group(0), head)
    ld_walk(json.loads(LDJSON.search(head).group(2)), add)
    walk_text(body, add)
    return seen


def extract():
    s = open(os.path.join(SITE, 'index.html'), encoding='utf-8').read()
    strings = collect(s)
    os.makedirs(I18N, exist_ok=True)
    json.dump(strings, open(os.path.join(I18N, 'en.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(len(strings), 'strings ->', os.path.join(I18N, 'en.json'))


def alternates():
    rows = [f'<link rel="alternate" hreflang="en" href="{BASE}/">']
    rows += [f'<link rel="alternate" hreflang="{l}" href="{BASE}/{l}/">' for l in LANGS]
    rows.append(f'<link rel="alternate" hreflang="x-default" href="{BASE}/">')
    return '\n'.join(rows)


def lang_links(cur):
    items = [('en', 'English', '/')] + [(l, n, f'/{l}/') for l, n in LANGS.items()]
    a = ''.join(f'<a href="{u}" hreflang="{l}" lang="{l}"' + (' aria-current="page"' if l == cur else '') + f'>{n}</a>'
                for l, n, u in items)
    return f'<nav class="langs" aria-label="Language" data-langs>{a}</nav>'


def head_common(s, lang):
    s = re.sub(r'\n?<link rel="alternate" hreflang="[^"]*" href="[^"]*">', '', s)
    s = re.sub(r'\n?<meta property="og:locale(?::alternate)?" content="[^"]*">', '', s)
    url = BASE + ('/' if lang == 'en' else f'/{lang}/')
    s = re.sub(r'<link rel="canonical" href="[^"]*">',
               f'<link rel="canonical" href="{url}">\n{alternates()}\n<meta property="og:locale" content="{OG_LOCALE[lang]}">', s, 1)
    s = re.sub(r'<meta property="og:url" content="[^"]*">', f'<meta property="og:url" content="{url}">', s, 1)
    s = re.sub(r'<html lang="[^"]*"', f'<html lang="{lang}"', s, 1)
    s = re.sub(r'<nav class="langs"[^>]*>[\s\S]*?</nav>', lang_links(lang), s)
    return s


def build():
    src_path = os.path.join(SITE, 'index.html')
    s = open(src_path, encoding='utf-8').read()
    if 'data-langs' not in s:
        sys.exit('index.html has no <nav class="langs" data-langs> placeholder')
    open(src_path, 'w', encoding='utf-8').write(head_common(s, 'en'))
    s = open(src_path, encoding='utf-8').read()
    en = json.load(open(os.path.join(I18N, 'en.json'), encoding='utf-8'))
    for lang in LANGS:
        p = os.path.join(I18N, f'{lang}.json')
        if not os.path.exists(p):
            print('skip', lang, '(no translation file)'); continue
        d = json.load(open(p, encoding='utf-8'))
        miss = [t for t in en if t not in d]
        fn = lambda t: d.get(t.strip(), t)
        head, body = split_body(s)
        head = TITLE.sub(lambda m: m.group(1) + html.escape(fn(html.unescape(m.group(2))), quote=False) + m.group(3), head)
        head = META.sub(lambda m: m.group(1) + esc_attr(fn(html.unescape(m.group(2)))) + m.group(3), head)
        ld = ld_walk(json.loads(LDJSON.search(head).group(2)), fn)
        for o in ld:
            if isinstance(o, dict) and o.get('@type') in ('SoftwareApplication', 'FAQPage'):
                o['inLanguage'] = lang
                if 'url' in o: o['url'] = f'{BASE}/{lang}/'
        head = LDJSON.sub(lambda m: m.group(1) + json.dumps(ld, ensure_ascii=False) + m.group(3), head, 1)
        body = walk_text(body, fn)
        out = head_common(head + body, lang)
        # assets are relative to /, pages live in /<lang>/
        out = re.sub(r'\b(src|href)="(?!https?:|/|#|mailto:|data:)([^"]+)"', r'\1="/\2"', out)
        os.makedirs(os.path.join(SITE, lang), exist_ok=True)
        open(os.path.join(SITE, lang, 'index.html'), 'w', encoding='utf-8').write(out)
        print(lang, 'ok', f'{len(miss)} untranslated' if miss else '')
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
    alts = ''.join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{BASE}{u}"/>'
                   for l, u in [('en', '/')] + [(l, f'/{l}/') for l in LANGS] + [('x-default', '/')])
    import datetime
    today = datetime.date.today().isoformat()
    for u in ['/'] + [f'/{l}/' for l in LANGS]:
        sm.append(f'  <url><loc>{BASE}{u}</loc><lastmod>{today}</lastmod>{alts}</url>')
    for p in ['privacy', 'terms', 'refund']:
        sm.append(f'  <url><loc>{BASE}/{p}.html</loc><lastmod>{today}</lastmod></url>')
    sm.append('</urlset>')
    open(os.path.join(SITE, 'sitemap.xml'), 'w').write('\n'.join(sm) + '\n')
    print('sitemap ok')


if __name__ == '__main__':
    {'extract': extract, 'build': build}[sys.argv[1] if len(sys.argv) > 1 else 'build']()
