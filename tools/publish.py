"""Checks, uploads and confirms a post:  python3 tools/publish.py posts/my-post.md

Works for a new post and for changes to an old one. Uploads that post, the pictures it uses, and nothing else.
"""
import http.client, json, re, socket, ssl, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True
import build  # noqa: E402

LOGIN = ['-c', 'credential.helper=', '-c', 'credential.helper=!gh auth git-credential']


def run(*args, check=True):
    done = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    if check and done.returncode:
        sys.exit(f'stopped at: {" ".join(args[:6])}\n{(done.stdout + done.stderr).strip()}')
    return done.stdout.strip()


def fetch(scheme, path):
    """Asks GitHub's own server for the page, so an old address remembered by this computer does not matter."""
    host = 'np0816wwry.com'
    link = http.client.HTTPConnection(host, timeout=10)
    link.sock = socket.create_connection(('185.199.108.153', 443 if scheme == 'https' else 80), timeout=10)
    try:
        if scheme == 'https':
            link.sock = ssl.create_default_context().wrap_socket(link.sock, server_hostname=host)
        link.request('GET', path, headers={'User-Agent': 'Mozilla/5.0'})
        answer = link.getresponse()
        return answer.read().decode('utf8', 'replace') if answer.status == 200 else ''
    finally:
        link.close()


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    post = ROOT / 'posts' / Path(sys.argv[1]).name
    checked = subprocess.run([sys.executable, ROOT / 'tools' / 'check.py', post])
    if checked.returncode:
        sys.exit('not uploaded: sort out the FIX lines first')
    print(run(sys.executable, 'build.py'))

    info, body = build.read(post)
    names = [info.get('cover', '')] + re.findall(r'!\[[^\]]*\]\(([^)\s]+)', body)
    files = [post] + [ROOT / 'images' / Path(n).name for n in names if n and not n.startswith('http')]
    if not run('git', 'config', '--local', 'user.email', check=False):
        run('git', 'config', 'user.name', 'onghenrykingying')
        run('git', 'config', 'user.email', '279151492+onghenrykingying@users.noreply.github.com')
    new = not run('git', 'ls-files', str(post))
    run('git', 'add', '--', *map(str, files))
    if run('git', 'diff', '--cached', '--name-only'):
        run('git', 'commit', '-m', f'{"Add" if new else "Update"} post: {info["title"]}', '--', *map(str, files))
    run('git', *LOGIN, 'pull', '--rebase', '--autostash', 'origin', 'main')
    run('git', *LOGIN, 'push', 'origin', 'HEAD:main')
    commit = run('git', 'rev-parse', 'HEAD')
    print('uploaded')

    origin = run('git', 'remote', 'get-url', 'origin')
    if 'github.com' not in origin:
        return print(f'(origin is {origin}, not GitHub: nothing to wait for)')
    repo = re.search(r'github\.com[:/](.+?)(?:\.git)?$', origin).group(1)
    state = {}
    for _ in range(24):
        time.sleep(5)
        runs = json.loads(run('gh', 'run', 'list', '-R', repo, '-c', commit, '--json', 'status,conclusion,url', check=False) or '[]')
        state = runs[0] if runs else {}
        if state.get('status') == 'completed':
            break
    if state.get('conclusion') != 'success':
        sys.exit(f'uploaded, but the site has not finished updating: {state or "no run found"}')
    path = f'/blog-posts/{post.stem}/'
    for attempt in range(8):
        for scheme in ('https', 'http'):
            try:
                page = fetch(scheme, f'{path}?v={commit[:8]}')
            except (OSError, http.client.HTTPException):
                continue
            if build.esc(info['title']) in page and '"BlogPosting"' in page:
                return print(f'live: {scheme}://np0816wwry.com{path}')
        time.sleep(4)
    sys.exit(f'the site updated, but https://np0816wwry.com{path} could not be confirmed yet')


if __name__ == '__main__':
    main()
