"""Скачивает модель или картинку Tripo по id: подписанная ссылка берётся из журнала сессии Claude Code,
поэтому её не нужно вставлять в команду и она не попадает в вывод.

python3 -I fetch.py ID OUT        — последняя ссылка, которую Tripo вернул для этого id
Картинка с сайта Tripo Studio: ID — её uuid из адреса, сначала прочитать src картинки инструментом браузера.
"""
import glob, json, os, re, subprocess, sys

LOGS = os.path.expanduser('~/.claude/projects/-Users-maxtall-Farm')


def find(ident):
    files = sorted(glob.glob(f'{LOGS}/**/*.jsonl', recursive=True), key=os.path.getmtime, reverse=True)[:40]
    for f in files:
        url = None
        for line in open(f, encoding='utf-8', errors='ignore'):
            if ident in line and ('model_url' in line or 'download_url' in line):
                url = scan(json.loads(line), ident) or url
        if url:
            return url


def find_page(ident):
    """Картинка, сделанная на сайте Tripo Studio: ссылка — из ответа браузера с src картинки."""
    rx = re.compile(r'https://tripo-data[\w.-]*\.tripo3d\.com/tripo-studio/[^"\\\s?]*' + re.escape(ident) + r'[^"\\\s]*')
    for f in sorted(glob.glob(f'{LOGS}/*.jsonl'), key=os.path.getmtime, reverse=True)[:10]:
        m = [u for line in open(f, encoding='utf-8', errors='ignore') if ident in line for u in rx.findall(line) if 'Signature=' in u]
        if m:
            return m[-1]


def scan(o, ident):
    if isinstance(o, str) and ident in o and o.lstrip().startswith('{'):
        try:
            o = json.loads(o)
        except ValueError:
            return None
    if isinstance(o, dict):
        if ident in (o.get('model_id'), o.get('image_id'), o.get('export_id'), o.get('task_id')):
            u = o.get('model_url') or o.get('download_url') or (o.get('retarget_result') or {}).get('download_url')
            if u:
                return u
        o = list(o.values())
    if isinstance(o, list):
        for v in o:
            u = scan(v, ident)
            if u:
                return u


if __name__ == '__main__':
    ident, out = sys.argv[1:3]
    url = find(ident) or find_page(ident)
    if not url or not url.startswith('https://') or '.tripo3d.com/' not in url:
        sys.exit(f'нет ссылки Tripo для {ident}: сначала вызвать tripo_get_model_asset')
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    r = subprocess.run(['curl', '--disable', '--http2', '--range', '0-', '--fail', '--silent', '--show-error', '--output', out, '--config', '-'],
                       input=f'url = "{url}"\n', text=True)
    sys.exit(r.returncode) if r.returncode else print(out, os.path.getsize(out), 'байт')
