"""Очередь решений с сайта ассетов (коллекция queue в базе артефакта; читает Claude через db_list и сохраняет в файл).

python3 -I tools/assets_site/queue.py apply ФАЙЛ   — ФАЙЛ: JSON-список документов {id, action, note, status, at}
  ok        → art/source/tripo/approved.json (модель утверждена)
  redo_img  → art/source/tripo/redo.json (картинку переделать; на сайте «На переделку», в «Что дальше»)
  3d, redo_3d — печатает список для генерации: их делает Claude через MCP Tripo по ПРАВИЛА.md («Очередь с сайта»)
Печатает, какие записи базы закрыть (status done) после обновления сайта.
"""
import json, os, sys, datetime

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
TRIPO = os.path.join(ROOT, 'art', 'source', 'tripo')


def jload(p):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def jsave(p, d):
    json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)


def apply(path):
    docs = json.load(open(path, encoding='utf-8'))
    ok_p, redo_p = os.path.join(TRIPO, 'approved.json'), os.path.join(TRIPO, 'redo.json')
    ok, redo = jload(ok_p), jload(redo_p)
    today = datetime.date.today().isoformat()
    gen, closed = [], []
    for d in docs:
        d = d.get('data', d)
        if d.get('status') not in ('new', None):
            continue
        i, a = d['id'], d['action']
        if a == 'ok':
            ok[i] = {'date': today, 'what': 'model'}
            redo.pop(i, None)
            closed.append(i)
        elif a == 'redo_img':
            redo[i] = d.get('note') or 'переделать по решению с сайта'
            closed.append(i)
        elif a in ('3d', 'redo_3d'):
            gen.append((i, a, d.get('note', '')))
    jsave(ok_p, ok)
    jsave(redo_p, redo)
    print('закрыть в базе (status done):', ', '.join(closed) or '—')
    print('в 3D через MCP:', len(gen))
    for g in gen:
        print('  ', *g)


if __name__ == '__main__':
    {'apply': lambda: apply(sys.argv[2])}[sys.argv[1]]()
