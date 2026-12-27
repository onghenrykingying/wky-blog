"""Builds the site into _site/. Needs only Python 3, nothing to install.

posts/*.md   one file per post (files starting with _ are ignored, so use that for drafts)
about.md     the About page
images/      cover photos and pictures used in posts
assets/      styles and the podcast script
"""
import datetime, email.utils, html, json, os, re, shutil, struct, sys, urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

NAME = 'W KY'
FEED = 'https://rss.buzzsprout.com/1255436.rss'
SHOW = 'https://www.buzzsprout.com/1255436'
SITE = re.sub(r'^http:', 'https:', os.environ.get('SITE_URL') or 'https://np0816wwry.com').rstrip('/')
TAGLINE = 'Writing and podcast by W KY.'
ROOT = Path(__file__).resolve().parent
OUT = ROOT / '_site'
FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Instrument+Sans:wght@400;500;600'
         '&family=Newsreader:ital,opsz,wght@1,6..72,400&display=swap">')
esc = html.escape


# ---------- text files -> HTML (a small, predictable subset of Markdown) ----------

URL = r'https?://[^\s<>"「」『』（）《》，。、；！？\u3000]+'


FIGURE = r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"([^"]*)")?\)'


def link(url, text):
    url = url.strip()
    ok = re.match(r'(https?:|mailto:|tel:|/|\.|#)', url) or ':' not in url
    return f'<a href="{esc(url)}">{text}</a>' if ok else text


def inline(text, up):
    kept = []

    def keep(fragment):
        kept.append(fragment)
        return f'\x01{len(kept) - 1}\x02'

    def bare(m):
        url = m.group(0)
        tail = re.search(r'[.,;:!?)\]*]*$', url).group(0)
        url = url[:len(url) - len(tail)]
        return keep(link(url, esc(url))) + tail

    text = re.sub(r'\\([\\*`\[\]<>#_.)!|-])', lambda m: keep(esc(m.group(1))), text)
    text = re.sub(r'!\[([^\]]*)\]\(([^)\s]+)\)', lambda m: keep(image(m.group(2), up, m.group(1))), text)
    text = re.sub(r'\[([^\]]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)', lambda m: keep(link(m.group(2), esc(m.group(1)))), text)
    text = re.sub(URL, bare, text)
    text = esc(text, quote=False)
    text = re.sub(r'\*\*(?=\S)(.+?)(?<=\S)\*\*', r'<strong>\1</strong>', text, flags=re.S)
    text = re.sub(r'\*(?=\S)(.+?)(?<=\S)\*', r'<em>\1</em>', text, flags=re.S)
    while '\x01' in text:
        text = re.sub(r'\x01(\d+)\x02', lambda m: kept[int(m.group(1))], text)
    return text.replace('\n', '<br>')


def markdown(source, up):
    out = []
    for block in re.split(r'\n\s*\n', source.replace('\r\n', '\n').strip()):
        block = '\n'.join(line.strip() for line in block.strip().split('\n'))
        lines = block.split('\n')
        heading = re.match(r'(#{1,6}) +(.+)', lines[0])
        if not block:
            continue
        if heading:
            level = max(2, min(4, len(heading.group(1))))
            anchor = re.sub(r'[^\w]+', '-', re.sub(r'[*`\\]|\]\([^)]*\)', '', heading.group(2)).lower()).strip('-')
            out.append(f'<h{level} id="{esc(anchor)}">{inline(heading.group(2), up)}</h{level}>')
            if lines[1:]:
                out.append(f'<p>{inline(chr(10).join(lines[1:]), up)}</p>')
        elif re.fullmatch(FIGURE, block):
            alt, name, caption = re.fullmatch(FIGURE, block).groups()
            picture = image(name, up, alt)
            if picture:
                out.append(f'<figure>{picture}' + (f'<figcaption>{inline(caption, up)}</figcaption>' if caption else '') + '</figure>')
        elif re.fullmatch(r'-{3,}|\*{3,}', block):
            out.append('<hr>')
        elif len(lines) > 1 and lines[0].startswith('|') and re.fullmatch(r'\|?[\s:|-]*-[\s:|-]*', lines[1]):
            cells = [[inline(x.strip(), up) for x in line.strip('|').split('|')] for line in lines[:1] + lines[2:]]
            out.append('<div class="table"><table><thead><tr>' + ''.join(f'<th scope="col">{x}</th>' for x in cells[0]) + '</tr></thead><tbody>'
                       + ''.join('<tr>' + ''.join(f'<td>{x}</td>' for x in r) + '</tr>' for r in cells[1:]) + '</tbody></table></div>')
        elif all(re.match(r'[-*] +', x) for x in lines):
            out.append('<ul>' + ''.join(f'<li>{inline(x[2:].strip(), up)}</li>' for x in lines) + '</ul>')
        elif all(re.match(r'\d+[.)] +', x) for x in lines):
            out.append('<ol>' + ''.join('<li>' + inline(re.sub(r'^\d+[.)] +', '', x), up) + '</li>' for x in lines) + '</ol>')
        elif all(x.startswith('>') for x in lines):
            out.append('<blockquote>' + inline('\n'.join(x[1:].strip() for x in lines), up) + '</blockquote>')
        else:
            out.append(f'<p>{inline(block, up)}</p>')
    return '\n'.join(out)


# ---------- images ----------

def size(path):
    """Width and height, so the page does not jump while a picture loads."""
    data = path.read_bytes()
    if data[:8] == b'\x89PNG\r\n\x1a\n':
        return struct.unpack('>II', data[16:24])
    if data[:2] == b'\xff\xd8':
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack('>HH', data[i + 5:i + 9])
                return w, h
            if marker == 0xFF or marker == 0x01 or 0xD0 <= marker <= 0xD8:
                i += 1 if marker == 0xFF else 2
            else:
                i += 2 + struct.unpack('>H', data[i + 2:i + 4])[0]
    return None


def image(name, up, alt='', cls=''):
    attrs = f' class="{cls}"' if cls else ' loading="lazy"'
    if name.startswith(('http://', 'https://')):
        return f'<img{attrs} src="{esc(name)}" alt="{esc(alt)}">'
    name = re.sub(r'^(\.*/)*(images/)?', '', name)
    path = ROOT / 'images' / name
    if not path.is_file():
        warn(f'picture not found, left out: images/{name}')
        return ''
    dims = size(path)
    if dims:
        attrs += f' width="{dims[0]}" height="{dims[1]}"'
    return f'<img{attrs} src="{up}images/{esc(urllib.request.quote(name))}" alt="{esc(alt)}">'


def warn(message):
    print(('::warning::' if os.environ.get('GITHUB_ACTIONS') else 'warning: ') + message)


# ---------- pages ----------

def absolute(name):
    return f'{SITE}/images/{urllib.request.quote(name)}'


def person():
    return {'@type': 'Person', '@id': f'{SITE}/about/#person', 'name': NAME, 'url': f'{SITE}/about/'}


def page(title, active, main, depth, description='', cover='', cover_alt='', lang='en', path='', script='',
         schema=(), article=None, up=None, target=None):
    up = up or '../' * depth or './'
    menu = ''.join(
        f'<a href="{up}{href}"{" class=on aria-current=page" if label == active else ""}>{label}</a>'
        for label, href in (('writing', ''), ('podcast', 'podcast/'), ('about', 'about/')))
    url = f'{SITE}/{urllib.request.quote(path)}'
    tags = [('og:site_name', NAME), ('og:title', title), ('og:type', 'article' if article else 'website'), ('og:url', url),
            ('og:locale', 'zh_HK' if lang.startswith('zh') else 'en_US')]
    if description:
        tags.append(('og:description', description))
    if cover:
        tags.append(('og:image', absolute(cover)))
        dims = size(ROOT / 'images' / cover)
        if dims:
            tags += [('og:image:width', str(dims[0])), ('og:image:height', str(dims[1]))]
        if cover_alt:
            tags.append(('og:image:alt', cover_alt))
    tags += article or []
    head = f'<meta name="description" content="{esc(description)}">' if description else ''
    if target:  # the "not found" page
        head += '<meta name="robots" content="noindex">'
    else:
        head += f'<link rel="canonical" href="{esc(url)}">'
        head += ''.join(f'<meta property="{key}" content="{esc(value)}">' for key, value in tags)
        head += f'<meta name="twitter:card" content="{"summary_large_image" if cover else "summary"}">'
    head += f'<link rel="alternate" type="application/rss+xml" title="{NAME}" href="{SITE}/feed.xml">'
    if schema:
        data = json.dumps({'@context': 'https://schema.org', '@graph': list(schema)}, ensure_ascii=False)
        head += '<script type="application/ld+json">' + data.replace('<', '\\u003c') + '</script>'
    # When the browser crossfades between pages, skip the page's own fade so it does not play twice.
    head += ('<script>addEventListener("pagereveal",function(e){if(e.viewTransition)'
             'document.documentElement.classList.add("vt")})</script>')
    text = (f'<!doctype html>\n<html lang="{lang}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{esc(title)}</title>{head}{FONTS}'
            f'<link rel="stylesheet" href="{up}assets/style.css">{script}</head>\n<body><div class="wrap">'
            f'<nav class="menu"><div class="menu-in"><a class="name" href="{up}">{NAME}</a>{menu}</div></nav>\n'
            f'<main class="page"><div class="col">{main}</div></main></div></body></html>\n')
    target = OUT / (target or f'{path}index.html')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding='utf8')


def read(path):
    text = path.read_text(encoding='utf-8-sig').replace('\r\n', '\n')
    m = re.match(r'---\n(.*?)\n---\s*(?:\n|$)(.*)', text, re.S)
    info = {}
    for line in (m.group(1) if m else '').split('\n'):
        key, sep, value = line.partition(':')
        if sep:
            info[key.strip().lower()] = value.strip()
    return info, (m.group(2) if m else text)


def language(text):
    return 'zh-HK' if len(re.findall(r'[\u4e00-\u9fff]', text)) > len(re.findall(r'[A-Za-z]+', text)) else 'en'


def load_posts():
    posts, problems = [], []
    for path in sorted((ROOT / 'posts').glob('*.md')):
        if path.name.startswith('_'):
            continue
        info, body = read(path)
        nums = re.findall(r'\d+', info.get('date', ''))
        try:
            date = datetime.date(*map(int, nums[:3]))
        except (ValueError, TypeError):
            problems.append(f'posts/{path.name}: the date line should look like  date: 2026-12-27')
            continue
        slug = re.sub(r'[\s/?#%&]+', '-', path.stem).strip('-')
        nums = re.findall(r'\d+', info.get('updated', ''))
        try:
            updated = max(date, datetime.date(*map(int, nums[:3]))) if nums else date
        except (ValueError, TypeError):
            problems.append(f'posts/{path.name}: the updated line should look like  updated: 2026-12-27')
            continue
        title = info.get('title') or path.stem
        posts.append(dict(slug=slug, title=title, seo_title=info.get('seo_title') or f'{title} | {NAME}', date=date, updated=updated,
                          body=body, description=info.get('description', ''), cover_alt=info.get('cover_alt', ''),
                          cover=re.sub(r'^/?(images/)?', '', info.get('cover', '')),
                          tags=[t.strip() for t in re.split(r'[,，、]', info.get('tags', '')) if t.strip()]))
    if problems:
        sys.exit('\n'.join('::error::' + p for p in problems))
    return sorted(posts, key=lambda p: (p['date'], p['slug']), reverse=True)


# ---------- podcast ----------

class Notes(HTMLParser):
    """Keeps plain formatting from the show notes and drops everything else."""
    allowed = {'p', 'br', 'strong', 'b', 'em', 'i', 'ul', 'ol', 'li', 'a'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.links = [], []

    def handle_starttag(self, tag, attrs):
        if tag == 'a':
            href = dict(attrs).get('href') or ''
            self.links.append(bool(re.match(r'https?://', href)))
            if self.links[-1]:
                self.out.append(f'<a href="{esc(href)}">')
        elif tag in self.allowed:
            self.out.append(f'<{tag}>')

    def handle_endtag(self, tag):
        if tag == 'a':
            if self.links and self.links.pop():
                self.out.append('</a>')
        elif tag in self.allowed and tag != 'br':
            self.out.append(f'</{tag}>')

    def handle_data(self, data):
        if any(self.links):
            self.out.append(esc(data, quote=False))
        else:
            self.out.append(re.sub(URL, lambda m: f'<a href="{m.group(0)}">{m.group(0)}</a>', esc(data, quote=False)))


def load_episodes():
    try:
        request = urllib.request.Request(FEED, headers={'User-Agent': 'Mozilla/5.0 (site build)'})
        channel = ET.fromstring(urllib.request.urlopen(request, timeout=30).read()).find('channel')
    except Exception as error:  # the page still fills itself in from the feed in the browser
        warn(f'podcast feed not reachable during build: {error}')
        return 'Podcast', []
    episodes = []
    for item in channel.findall('item'):
        audio = item.find('enclosure')
        if audio is None:
            continue
        raw = item.findtext('description') or ''
        raw = re.sub(r'<p>\s*<a[^>]*/fan_mail/[^>]*>.*?</a>\s*</p>', '', raw, flags=re.S)
        notes = Notes()
        notes.feed(raw)
        date = datetime.datetime.strptime(item.findtext('pubDate')[5:16], '%d %b %Y').date()
        episodes.append(dict(id=item.findtext('guid') or audio.get('url'), title=(item.findtext('title') or '').strip(),
                             date=date, audio=audio.get('url'), notes=''.join(notes.out)))
    return (channel.findtext('title') or 'Podcast').strip(), episodes


def long_date(date):
    return f'{date:%B} {date.day}, {date.year}'


def stamp(date):
    return f'{date.isoformat()}T09:00:00+08:00'


def row(title, date):
    return (f'<span class="t"><i>{esc(title)}</i></span>'
            f'<time class="d" datetime="{date.isoformat()}">{date.strftime("%Y.%m.%d")}</time>')


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    shutil.copytree(ROOT / 'assets', OUT / 'assets')
    shutil.copytree(ROOT / 'images', OUT / 'images', ignore=shutil.ignore_patterns('.*'))

    posts = load_posts()
    site = {'@type': 'WebSite', '@id': f'{SITE}/#website', 'url': f'{SITE}/', 'name': NAME, 'description': TAGLINE,
            'publisher': {'@id': person()['@id']}}
    page(f'{NAME} | Writing', 'writing',
         ''.join(f'<a class="row" href="./blog-posts/{esc(urllib.request.quote(p["slug"]))}/">{row(p["title"], p["date"])}</a>' for p in posts),
         0, description=TAGLINE, schema=[site, person()])
    for p in posts:
        up = '../../'
        path = f'blog-posts/{p["slug"]}/'
        url = f'{SITE}/{urllib.request.quote(path)}'
        lang = language(p['body'])
        cover = image(p['cover'], up, p['cover_alt'], cls='cover') if p['cover'] else ''
        name = p['cover'] if cover else ''
        revised = f' · updated {long_date(p["updated"])}' if p['updated'] != p['date'] else ''
        posting = {'@type': 'BlogPosting', '@id': f'{url}#post', 'mainEntityOfPage': url, 'url': url, 'headline': p['title'],
                   'datePublished': stamp(p['date']), 'dateModified': stamp(p['updated']), 'inLanguage': lang,
                   'author': person(), 'publisher': {'@id': person()['@id']}, 'isPartOf': {'@id': f'{SITE}/#website'}}
        if p['description']:
            posting['description'] = p['description']
        if name:
            posting['image'] = absolute(name)
        if p['tags']:
            posting['keywords'] = p['tags']
        crumbs = {'@type': 'BreadcrumbList', 'itemListElement': [
            {'@type': 'ListItem', 'position': 1, 'name': 'Writing', 'item': f'{SITE}/'},
            {'@type': 'ListItem', 'position': 2, 'name': p['title'], 'item': url}]}
        page(p['seo_title'], 'writing',
             f'<article><h1>{esc(p["title"])}</h1><p class="meta"><time datetime="{p["date"].isoformat()}">{long_date(p["date"])}</time>{revised}</p>{cover}'
             f'<div class="body" lang="{lang}">{markdown(p["body"], up)}</div></article>'
             f'<a class="back" href="{up}">← all writing</a>',
             2, description=p['description'], cover=name, cover_alt=p['cover_alt'], lang=lang, path=path, schema=[posting, crumbs],
             article=[('article:published_time', stamp(p['date'])), ('article:modified_time', stamp(p['updated']))]
                     + [('article:tag', tag) for tag in p['tags']])

    show, episodes = load_episodes()
    items = ''.join(
        f'<details class="ep" data-id="{esc(ep["id"])}"><summary class="row">{row(ep["title"], ep["date"])}</summary>'
        f'<div class="ep-in"><audio controls preload="none" src="{esc(ep["audio"])}"></audio><div class="body">{ep["notes"]}</div></div></details>'
        for ep in episodes)
    page(f'{NAME} | Podcast', 'podcast',
         f'<h1>{esc(show)}</h1><p class="meta">podcast</p><div id="episodes" data-feed="{FEED}">{items}</div>'
         f'<p class="more"><a class="back" href="{SHOW}">Buzzsprout ↗</a><a class="back" href="{SHOW}/fan_mail/new">send a message ↗</a></p>',
         1, description=f'{show}: every episode, with show notes.', lang='zh-HK', path='podcast/',
         schema=[{'@type': 'PodcastSeries', '@id': f'{SITE}/podcast/#show', 'name': show, 'url': f'{SITE}/podcast/', 'webFeed': FEED,
                  'author': person(), 'inLanguage': 'zh-HK'}],
         script='<script src="../assets/podcast.js" defer></script>')

    info, body = read(ROOT / 'about.md')
    page(f'{NAME} | About', 'about',
         f'<h1>{esc(info.get("title", "About"))}</h1><p class="meta">{esc(info.get("subtitle", ""))}</p><div class="body">{markdown(body, "../")}</div>',
         1, description=f'About {NAME}. {info.get("subtitle", "")}'.strip(), path='about/',
         schema=[{'@type': 'ProfilePage', 'url': f'{SITE}/about/', 'mainEntity': person()}])
    page(f'Page not found | {NAME}', '', '<h1>Page not found</h1><p class="meta">This page has moved or never existed.</p>'
         '<a class="back" href="/">← all writing</a>', 0, up='/', target='404.html')

    # For search engines and feed readers
    newest = max((p['updated'] for p in posts), default=datetime.date.today()).isoformat()
    urls = [('', newest), ('podcast/', ''), ('about/', '')] + [(f'blog-posts/{p["slug"]}/', p['updated'].isoformat()) for p in posts]
    (OUT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + ''.join(f'<url><loc>{SITE}/{esc(urllib.request.quote(u))}</loc>' + (f'<lastmod>{d}</lastmod>' if d else '') + '</url>\n' for u, d in urls)
        + '</urlset>\n', encoding='utf8')
    (OUT / 'robots.txt').write_text(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n', encoding='utf8')
    items = ''.join(
        f'<item><title>{esc(p["title"])}</title><link>{SITE}/blog-posts/{urllib.request.quote(p["slug"])}/</link>'
        f'<guid>{SITE}/blog-posts/{urllib.request.quote(p["slug"])}/</guid>'
        f'<pubDate>{email.utils.format_datetime(datetime.datetime.fromisoformat(stamp(p["date"])))}</pubDate>'
        f'<description>{esc(p["description"])}</description></item>\n' for p in posts[:20])
    (OUT / 'feed.xml').write_text(
        f'<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>{NAME}</title><link>{SITE}/</link>'
        f'<description>{TAGLINE}</description>\n{items}</channel></rss>\n', encoding='utf8')
    print(f'{len(posts)} posts, {len(episodes)} podcast episodes')


if __name__ == '__main__':
    main()
