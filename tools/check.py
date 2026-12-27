"""Checks a post before it goes live:  python3 tools/check.py posts/my-post.md

FIX lines must be sorted out first (exit code 1). LOOK lines are advice.
Lengths are counted the way search results show them: a Chinese character takes the room of two letters.
"""
import datetime, re, sys, unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import build  # noqa: E402


def width(text):
    return sum(2 if unicodedata.east_asian_width(ch) in 'WF' else 1 for ch in text)


def has_gps(path):
    data = path.read_bytes()
    i = data.find(b'Exif\0\0')
    if i < 0 or i > 200000:
        return False
    t = data[i + 6:]
    order = 'little' if t[:2] == b'II' else 'big'
    start = int.from_bytes(t[4:8], order)
    count = int.from_bytes(t[start:start + 2], order)
    return any(int.from_bytes(t[start + 2 + 12 * k:start + 4 + 12 * k], order) == 0x8825 for k in range(min(count, 200)))


def check(path):
    fix, look = [], []
    text = path.read_text(encoding='utf-8-sig')
    info, body = build.read(path)
    if not text.startswith('---\n'):
        fix.append('the file must start with the --- block (title, date, …)')
    slug = path.stem
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug):
        fix.append(f'file name "{path.name}" becomes the web address: use lowercase English words joined by hyphens')
    elif len(slug) > 60:
        look.append(f'web address is long ({len(slug)} letters); 3 to 6 words is enough')

    title, seo, desc = info.get('title', ''), info.get('seo_title', ''), info.get('description', '')
    if not title:
        fix.append('title is missing')
    shown = seo or f'{title} | {build.NAME}'
    if width(shown) > 60:
        look.append(f'page title is {width(shown)} wide, Google cuts it at about 60: shorten seo_title')
    if not desc:
        fix.append('description is missing')
    elif not 90 <= width(desc) <= 160:
        look.append(f'description is {width(desc)} wide; 90 to 160 fits a search result')
    try:
        date = datetime.date(*map(int, re.findall(r'\d+', info.get('date', ''))[:3]))
        if date > datetime.date.today():
            look.append(f'date {date} is in the future; the post still shows as soon as it is published')
    except (ValueError, TypeError):
        fix.append('date must look like 2026-12-27')
    if not info.get('tags'):
        look.append('no tags')

    for other in (ROOT / 'posts').glob('*.md'):
        if other.resolve() == path.resolve() or other.name.startswith('_'):
            continue
        theirs = build.read(other)[0]
        if title and theirs.get('title') == title:
            fix.append(f'same title as {other.name}')
        if desc and theirs.get('description') == desc:
            fix.append(f'same description as {other.name}')

    levels = [len(m) for m in re.findall(r'^(#{1,6}) +\S', body, re.M)]
    if 1 in levels:
        fix.append('"# " is used in the text: the title is already the H1, so start with "## "')
    before = 1
    for level in levels:
        if level > before + 1 and level != 1:
            look.append(f'heading jumps from H{before} to H{level}')
            break
        before = level
    if levels and max(levels) > 4:
        look.append('headings deeper than H4 are shown as H4')
    length = width(re.sub(r'\s+', '', body))
    if length > 1200 and 2 not in levels:
        look.append('long post without any "## " heading')
    if re.search(r'\[(待確認|待補|TODO|TBC)|TODO:|待確認', text, re.I):
        fix.append('there is still a 待確認 / TODO note in the text')

    cover = re.sub(r'^/?(images/)?', '', info.get('cover', ''))
    pictures = [(cover, info.get('cover_alt', ''), 'cover')] if cover else []
    if not cover:
        look.append('no cover picture: shared links will show text only')
    pictures += [(m[1], m[0], 'picture') for m in re.findall(r'!\[([^\]]*)\]\(([^)\s]+)', body)]
    for name, alt, kind in pictures:
        if not alt.strip():
            look.append(f'{kind} {name} has no description ({"cover_alt" if kind == "cover" else "the text in ![ ]"})')
        if name.startswith('http'):
            look.append(f'{kind} is loaded from another website; copy it into images/ instead')
            continue
        file = ROOT / 'images' / re.sub(r'^(\.*/)*(images/)?', '', name)
        if not file.is_file():
            fix.append(f'{kind} images/{file.name} does not exist')
            continue
        if has_gps(file):
            fix.append(f'images/{file.name} contains the GPS location where it was taken: run tools/image.py on it')
        if file.stat().st_size > 1_000_000:
            fix.append(f'images/{file.name} is {file.stat().st_size / 1e6:.1f} MB: run tools/image.py on it')
        if file.suffix.lower() not in ('.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg'):
            fix.append(f'images/{file.name}: browsers cannot show this type, run tools/image.py on it')

    inside = 0
    for target in re.findall(r'(?<!!)\[[^\]]+\]\(((?:[^()\s]|\([^()\s]*\))+)\)', body):
        m = re.match(r'(?:https?://np0816wwry\.com)?(?:\.\./|/)*blog-posts/([^/#]+)|\.\./([^./][^/#]*)/?(?:#.*)?$', target)
        if m:
            inside += 1
            if not (ROOT / 'posts' / f'{m.group(1) or m.group(2)}.md').is_file():
                fix.append(f'link to a post that does not exist: {target}')
        elif not re.match(r'https?://|mailto:|tel:|#|\.\./\.\./(podcast|about)/', target):
            fix.append(f'link will not work: {target}')
    if not inside:
        look.append('no link to another post')
    return fix, look


def main():
    failed = False
    for name in sys.argv[1:] or sys.exit(__doc__):
        path = Path(name)
        path = path if path.is_file() else ROOT / name
        if not path.is_file():
            sys.exit(f'not found: {name}')
        fix, look = check(path)
        print(path.name + (': ready' if not fix else ': not ready'))
        for line in fix:
            print('  FIX   ' + line)
        for line in look:
            print('  LOOK  ' + line)
        failed |= bool(fix)
    sys.exit(failed)


if __name__ == '__main__':
    main()
