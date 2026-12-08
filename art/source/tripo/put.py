"""Загрузить виды в Tripo: put.py ФАЙЛ… Разрешения берёт из журнала сессии по точному размеру файла (сначала tripo_create_image_upload_grant).
Ссылки не печатает, только object_key."""
import glob, os, re, subprocess, sys

logs = sorted(glob.glob(os.path.expanduser('~/.claude/projects/-Users-maxtall-Farm/*.jsonl')), key=os.path.getmtime)[-3:]
text = ''.join(open(p, encoding='utf8').read()[-3_000_000:] for p in logs).replace('\\"', '"').replace('\\u0026', '&').replace('\\\\u0026', '&')
for f in sys.argv[1:]:
    n = os.path.getsize(f)
    g = re.findall(r'"object_key":"([^"]+)","required_headers":\{"Content-Length":"%d","Content-Type":"([^"]+)","If-None-Match":"\*","X-Amz-Meta-Owner-User-Id":"(\d+)"\},"upload_url":"(https://tripo-data\.s3\.[a-z0-9-]+\.amazonaws\.com/[^"]+)"' % n, text)
    if not g: sys.exit(f'нет разрешения на {f} ({n} байт)')
    key, mime, owner, url = g[-1]
    cfg = f'url = "{url}"\nheader = "Content-Type: {mime}"\nheader = "If-None-Match: *"\nheader = "X-Amz-Meta-Owner-User-Id: {owner}"\n'
    r = subprocess.run(['curl', '--disable', '-sS', '-o', '/dev/null', '-w', '%{http_code}', '-T', f, '--config', '-'], input=cfg, text=True, capture_output=True)
    print(os.path.basename(f), r.stdout, key)
