"""Makes a photo ready for the site (needs a Mac):  python3 tools/image.py ~/Downloads/IMG_1234.HEIC tokyo-night-street

Saves images/tokyo-night-street.jpg: at most 1400 px wide, the right way up, and without
the hidden data a phone adds, such as the GPS location. The original is not changed.
"""
import re, subprocess, sys, tempfile
from pathlib import Path

IMAGES = Path(__file__).resolve().parent.parent / 'images'


def sips(*args):
    done = subprocess.run(['sips', *map(str, args)], capture_output=True, text=True)
    if done.returncode or 'Error' in done.stderr:
        sys.exit(f'could not read the picture: {(done.stderr or done.stdout).strip()}')
    return done.stdout


def segments(data):
    """Yields (marker, bytes) for the parts before the picture data, then ('data', rest)."""
    i = 2
    while data[i] == 0xFF and data[i + 1] != 0xDA:
        n = 2 + int.from_bytes(data[i + 2:i + 4], 'big')
        yield data[i + 1], data[i:i + n]
        i += n
    yield 'data', data[i:]


def orientation(data):
    for marker, part in segments(data):
        if marker == 0xE1 and part[4:10] == b'Exif\0\0':
            t = part[10:]
            order = 'little' if t[:2] == b'II' else 'big'
            start = int.from_bytes(t[4:8], order)
            for k in range(int.from_bytes(t[start:start + 2], order)):
                entry = t[start + 2 + 12 * k:start + 14 + 12 * k]
                if int.from_bytes(entry[:2], order) == 0x0112:
                    return int.from_bytes(entry[8:10], order)
    return 1


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, name = Path(sys.argv[1]).expanduser(), re.sub(r'\.(jpe?g|png)$', '', sys.argv[2])
    if not source.is_file():
        sys.exit(f'not found: {source}')
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', name):
        sys.exit('name the picture with lowercase English words joined by hyphens, e.g. tokyo-night-street')
    target = IMAGES / f'{name}.jpg'
    if target.exists() and target.resolve() != source.resolve():
        sys.exit(f'images/{target.name} already exists: pick another name')
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder) / 'work.jpg'
        sips('-s', 'format', 'jpeg', '-s', 'formatOptions', '90', source, '--out', work)
        turn = {3: 180, 6: 90, 8: 270}.get(orientation(work.read_bytes()))
        if turn:
            sips('-r', turn, work)
        wide = int(re.search(r'pixelWidth: (\d+)', sips('-g', 'pixelWidth', work)).group(1))
        sips(*(['--resampleWidth', '1400'] if wide > 1400 else []), '-s', 'format', 'jpeg', '-s', 'formatOptions', '78', work)
        # keep the picture and its colour profile, drop camera data, location and comments
        data = work.read_bytes()
        target.write_bytes(b'\xff\xd8' + b''.join(
            part for marker, part in segments(data) if marker == 'data' or not (0xE1 <= marker <= 0xEF or marker == 0xFE) or marker in (0xE2, 0xEE)))
    size = re.findall(r'pixel(?:Width|Height): (\d+)', sips('-g', 'pixelWidth', '-g', 'pixelHeight', target))
    print(f'images/{target.name}  {size[0]}x{size[1]}  {target.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main()
