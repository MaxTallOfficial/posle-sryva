"""Брак картинок: art/concept/tripo/<id>/brak/ + журнал art/source/tripo/brak.json (путь → причина, дата, откуда).

python3 -I brak.py history          — прежние версии concept.png из истории git достать с сервера LFS в brak/ (один раз, потом только новые)
python3 -I brak.py apply ВЕРДИКТЫ   — применить решения с сайта: ВЕРДИКТЫ — JSON-список {id, file, verdict, reason, at}
                                      из базы артефакта (коллекция brak; читает Claude через db_list и сохраняет в файл).
  verdict "brak":    concept.png → brak/<дата>_concept.<ext>; вещь возвращается в очередь «нужна картинка»
  verdict "restore": brak/<файл> → concept.png (нынешняя concept.png, если есть, уходит в брак)
Файлы двигаются через git mv; коммит и выгрузка — offload.py push, как всегда. Печатает, какие записи базы можно удалить.
"""
import json, os, re, ssl, subprocess, sys, urllib.request, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
CONCEPT = 'art/concept/tripo'
LOG = os.path.join(ROOT, 'art', 'source', 'tripo', 'brak.json')
API = 'https://github.com/MaxTallOfficial/posle-sryva.git/info/lfs/objects/batch'
CTX = ssl.create_default_context(cafile='/etc/ssl/cert.pem')


def git(*a):
    return subprocess.run(['git', *a], cwd=ROOT, check=True, capture_output=True, text=True).stdout


def load():
    return json.load(open(LOG, encoding='utf-8')) if os.path.exists(LOG) else {}


def save(log):
    json.dump(log, open(LOG, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)


def ext_of(b):
    return '.jpg' if b[:3] == b'\xff\xd8\xff' else '.webp' if b[8:12] == b'WEBP' else '.png'


def lfs_get(oid, size):
    body = json.dumps({'operation': 'download', 'transfers': ['basic'], 'objects': [{'oid': oid, 'size': size}]}).encode()
    r = urllib.request.Request(API, data=body, headers={'Accept': 'application/vnd.git-lfs+json', 'Content-Type': 'application/vnd.git-lfs+json'})
    o = json.load(urllib.request.urlopen(r, context=CTX, timeout=60))['objects'][0]
    a = o.get('actions', {}).get('download')
    if not a:
        raise RuntimeError('нет на сервере')
    return urllib.request.urlopen(urllib.request.Request(a['href'], headers=a.get('header', {})), context=CTX, timeout=120).read()


def history():
    log = load()
    have = {v.get('oid') for v in log.values()}
    cur = set()
    for p in git('ls-files', f'{CONCEPT}/*/concept.png').split():
        m = re.search(r'oid sha256:(\w+)', git('show', f'HEAD:{p}'))
        if m: cur.add(m[1])
    out = git('log', '--all', '--diff-filter=DM', '--format=@%H|%ad|%s', '--date=short', '--name-only', '--', f'{CONCEPT}/*/concept.png')
    n = 0
    for blk in out.split('@')[1:]:
        head, *paths = [x for x in blk.strip().split('\n') if x]
        c, date, subj = head.split('|', 2)
        for p in paths:
            try:
                ptr = git('show', f'{c}^:{p}')
            except subprocess.CalledProcessError:
                continue
            m = re.search(r'oid sha256:(\w+)\nsize (\d+)', ptr)
            if not m or m[1] in have or m[1] in cur:
                continue
            b = lfs_get(m[1], int(m[2]))
            iid = p.split('/')[3]
            dst = f'{CONCEPT}/{iid}/brak/old_{date}_{m[1][:8]}{ext_of(b)}'
            os.makedirs(os.path.join(ROOT, os.path.dirname(dst)), exist_ok=True)
            open(os.path.join(ROOT, dst), 'wb').write(b)
            log[dst] = {'reason': f'прежняя версия, заменена: {subj[:90]}', 'date': date, 'from': 'history', 'oid': m[1]}
            have.add(m[1]); n += 1
            print(dst)
    save(log)
    print(f'достано из истории: {n}')


def apply(path):
    log, done = load(), []
    today = datetime.date.today().isoformat()
    for v in json.load(open(path, encoding='utf-8')):
        iid, f, verdict = v['id'], v['file'], v['verdict']
        base = f'{CONCEPT}/{iid}'
        if verdict == 'brak' and f == 'concept.png' and os.path.exists(os.path.join(ROOT, base, f)):
            b = open(os.path.join(ROOT, base, f), 'rb').read(16)
            dst = f'{base}/brak/{today}_concept{ext_of(b)}'
            os.makedirs(os.path.join(ROOT, base, 'brak'), exist_ok=True)
            git('mv', f'{base}/{f}', dst)
            log[dst] = {'reason': v.get('reason') or 'в брак с сайта', 'date': today, 'from': 'user'}
            print('в брак:', dst)
        elif verdict == 'restore' and f.startswith('brak/') and os.path.exists(os.path.join(ROOT, base, f)):
            if os.path.exists(os.path.join(ROOT, base, 'concept.png')):
                b = open(os.path.join(ROOT, base, 'concept.png'), 'rb').read(16)
                old = f'{base}/brak/{today}_concept_replaced{ext_of(b)}'
                git('mv', f'{base}/concept.png', old)
                log[old] = {'reason': 'заменена картинкой, возвращённой из брака', 'date': today, 'from': 'user'}
            git('mv', f'{base}/{f}', f'{base}/concept.png')
            log.pop(f'{base}/{f}', None)
            print('вернул:', f'{base}/{f}', '→ concept.png')
        else:
            print('пропуск (нет файла или уже сделано):', iid, f, verdict)
        done.append(v.get('key') or v.get('_id') or f'{iid}/{f}')
    save(log)
    print('записи базы можно удалить:', ', '.join(done))


if __name__ == '__main__':
    {'history': lambda: history(), 'apply': lambda: apply(sys.argv[2])}[sys.argv[1]]()
