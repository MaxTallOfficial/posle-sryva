"""Модели живут на GitHub (Git LFS), на диске пользователя — только ярлык на ~130 байт (решение пользователя 2026-12-08).

python3 -I offload.py push "сообщение коммита" ПУТЬ...   — коммит только этих путей, push, проверка на сервере, удаление локальных .glb и .fbx
python3 -I offload.py free ПУТЬ...                       — только удалить локально то, что уже есть на GitHub
python3 -I offload.py get ПУТЬ...                        — вернуть файл с GitHub
Локальная копия удаляется, только если сервер LFS подтвердил файл с тем же oid и размером."""
import json, os, re, subprocess, sys, tempfile, urllib.request, ssl

ROOT = '/Users/maxtall/Farm'
API = 'https://github.com/MaxTallOfficial/posle-sryva.git/info/lfs/objects/batch'
CO = 'Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>'


def git(*a, **k):
    return subprocess.run(['git', *a], cwd=ROOT, check=True, capture_output=True, text=True, **k).stdout


def pointers(paths):
    out = []
    for p in git('ls-files', '-z', '--', *paths).split('\0'):
        if p.endswith(('.glb', '.fbx')):  # сырые FBX из Smart Mesh тоже (2026-12-10)
            t = git('show', f'HEAD:{p}')
            m = re.match(r'version https://git-lfs\S+\noid sha256:(\w{64})\nsize (\d+)\n', t)
            if m:
                out.append((p, m[1], int(m[2]), t))
    return out


def on_server(items):
    body = json.dumps({'operation': 'download', 'transfers': ['basic'],
                       'objects': [{'oid': o, 'size': s} for _, o, s, _ in items]}).encode()
    r = urllib.request.Request(API, data=body, headers={'Accept': 'application/vnd.git-lfs+json', 'Content-Type': 'application/vnd.git-lfs+json'})
    d = json.load(urllib.request.urlopen(r, context=ssl.create_default_context(cafile='/etc/ssl/cert.pem'), timeout=60))
    return {x['oid'] for x in d['objects'] if 'download' in x.get('actions', {}) and 'error' not in x}


def free(paths):
    items = pointers(paths)
    ok = on_server(items) if items else set()
    total = 0
    for p, oid, size, text in items:
        f = os.path.join(ROOT, p)
        if oid not in ok:
            print('НЕ удаляю, на сервере нет:', p); continue
        if git('status', '--porcelain', '--', p).strip():
            print('НЕ удаляю, есть незакоммиченные правки:', p); continue
        if os.path.getsize(f) > 1000:
            with open(f + '.ptr', 'w') as h: h.write(text)
            os.replace(f + '.ptr', f); total += size
        obj = os.path.join(ROOT, '.git/lfs/objects', oid[:2], oid[2:4], oid)
        if os.path.exists(obj):
            os.remove(obj); total += size
    if items: git('add', '--', *[i[0] for i in items])
    print(f'ярлыков {len(items)}, освобождено {total / 1e6:.1f} МБ')


cmd, args = sys.argv[1], sys.argv[2:]
if cmd == 'push':
    msg, paths = args[0], args[1:]
    git('add', '--', *paths)
    if git('diff', '--cached', '--name-only', '--', *paths).strip():
        git('commit', '-m', f'{msg}\n\n{CO}', '--', *paths)
    # postBuffer: без него push с картинками больше 1 МБ обрывается («remote end hung up»)
    subprocess.run(['git', '-c', 'http.postBuffer=157286400', 'push', 'origin', 'HEAD'], cwd=ROOT, check=True)
    free(paths)
elif cmd == 'free':
    free(args)
elif cmd == 'get':
    subprocess.run(['git', 'lfs', 'pull', '--include', ','.join(args), '--exclude', ''], cwd=ROOT, check=True)
