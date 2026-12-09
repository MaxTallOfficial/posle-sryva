"""Проверка отгрузки моделей: всё сделанное лежит на GitHub, видно на сайте и доведено до конца.

python3 tools/assets_site/check.py — запускает и build.py в конце сборки; печатает только найденные дыры.
Появилась после того, как утверждённые сырые модели (костёр, хранилище, верстак 1) так и не прошли Blender,
а модель ткацкого станка 2 лежала только на диске (2026-12-10).
"""
import glob, json, os, subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
CON = os.path.join(ROOT, 'art', 'concept', 'tripo')
TRIPO = os.path.join(ROOT, 'art', 'source', 'tripo')
# сборные файлы 1.0 (несколько вещей в одном) и пробы — у них нет своей вещи на сайте
PACKS = ('items_', 'tools_', 'flora', 'stones', 'construction', 'yard_sources', 'ground-test')


def finished(d, i):
    return [f for f in (i + '.glb', i + '_parts.glb', 'rigged.glb') if os.path.exists(os.path.join(d, f))]


def raw(d):
    return [f for f in ('raw.glb', 'model_meshopt.glb', 'raw.fbx') if os.path.exists(os.path.join(d, f))]


def run():
    data = {x['id']: x for x in json.load(open(os.path.join(HERE, 'site', 'data.json')))}
    tracked = set(subprocess.run(['git', 'ls-files', 'art'], cwd=ROOT, capture_output=True, text=True).stdout.split('\n'))
    found = {}

    def add(k, v):
        found.setdefault(k, []).append(v)

    for d in sorted(glob.glob(os.path.join(CON, '*', ''))):
        i = os.path.basename(d.rstrip('/'))
        if i == 'brak':
            continue
        fin, rw, it = finished(d, i), raw(d), data.get(i)
        for f in fin + rw:
            rel = os.path.relpath(os.path.join(d, f), ROOT)
            with open(os.path.join(d, f), 'rb') as h:
                lfs = h.read(40).startswith(b'version https://git-lfs')
            if rel not in tracked:
                add('модель не в git — не выгружена на GitHub (offload.py push и коммит)', rel)
            elif not lfs:
                add('модель лежит на диске целиком — offload.py push', rel)
        if (fin or rw) and not it:
            add('модель есть, вещи на сайте нет', i)
        elif fin and not it.get('m') or rw and not fin and not it.get('r'):
            add('модель есть, на сайте её нет (build.py не скачал?)', i)
        if rw and not fin and it and it.get('ok'):
            add('утверждена, но не доделана в Blender (finish.py) — в игру не годится', i)
    for i in json.load(open(os.path.join(TRIPO, 'gen.json'))):
        it = data.get(i)
        if not it or not (it.get('m') or it.get('r')):
            add('генерация оплачена, модели на сайте нет', i)
    for p in sorted(glob.glob(os.path.join(ROOT, 'art', 'export', '*.glb'))):
        i = os.path.basename(p)[:-4]
        if not i.startswith(PACKS) and i not in data:
            add('модель 1.0 из art/export без вещи на сайте', i)
    ch = os.path.expanduser('~/Library/Caches/farm-assets-site/changes.json')
    if os.path.exists(ch):
        n = len(json.load(open(ch))['changed'])
        if n:
            add('сайт не опубликован: изменённых файлов', str(n))
    if not found:
        print('отгрузка: дыр нет')
    for k, v in found.items():
        print(f'ОТГРУЗКА — {k} ({len(v)}): ' + ', '.join(v))
    return found


if __name__ == '__main__':
    run()
