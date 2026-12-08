"""Загрузить модель в Tripo: put_model.py OBJECT_KEY ФАЙЛ (сначала tripo_create_model_upload_grant). Ссылку берёт из журнала сессии и не печатает."""
import glob, os, re, subprocess, sys

key, f = sys.argv[1:]
logs = sorted(glob.glob(os.path.expanduser('~/.claude/projects/-Users-maxtall-Farm/*.jsonl')), key=os.path.getmtime)[-3:]
text = ''.join(open(p, encoding='utf8').read()[-3_000_000:] for p in logs).replace('\\"', '"').replace('\\\\u0026', '&').replace('\\u0026', '&')
m = re.findall(re.escape(key) + r'","required_headers":\{([^}]*)\},"upload_url":"(https://tripo-data\.s3\.[a-z0-9-]+\.amazonaws\.com/[^"]+)"', text)
if not m: sys.exit('нет разрешения для этого ключа')
head, url = m[-1]; h = dict(re.findall(r'"([^"]+)":"([^"]*)"', head)); h.pop('Content-Length', None); h['Content-Type'] = 'application/octet-stream'
cfg = f'url = "{url}"\n' + ''.join(f'header = "{k}: {v}"\n' for k, v in h.items())
r = subprocess.run(['curl', '--disable', '-sS', '-o', '/dev/null', '-w', '%{http_code}', '-T', f, '--config', '-'], input=cfg, text=True, capture_output=True)
print(os.path.basename(f), r.stdout, r.stderr[:200])
