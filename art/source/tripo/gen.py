"""С какими параметрами сделана текущая модель вещи — для сайта ассетов (просьба пользователя 2026-12-09). Учёт — gen.json.
python3 art/source/tripo/gen.py set ID --task TASK --route image|views --geometry standard|detailed --texture 2K|4K --faces N --credits N [--blender "что правили"]
python3 art/source/tripo/gen.py blender ID "что правили в Blender"     — дописать правку к текущей записи
python3 art/source/tripo/gen.py seed                                   — вещам без записи взять задачу из ledger.json (настройки тогда не записывались)
Модель, сделанную пользователем в Tripo Studio, записывать с src "studio" и note (пример — workbench_2). Пишется после каждой генерации из очереди (ПРАВИЛА.md, «Очередь с сайта»)."""
import argparse, datetime, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__)); F = f'{HERE}/gen.json'
ROUTE = {'image_to_model': 'image', 'multiview_to_model': 'views', 'text_to_model': 'text'}
ALIAS = {'machete': 'wpn_machete'}


def load():
    return json.load(open(F, encoding='utf-8')) if os.path.exists(F) else {}


def save(d):
    json.dump(dict(sorted(d.items())), open(F, 'w', encoding='utf-8'), ensure_ascii=False, indent=1); open(F, 'a').write('\n')


def main():
    d = load()
    if sys.argv[1] == 'seed':
        L = json.load(open(f'{HERE}/ledger.json', encoding='utf-8'))['tasks']
        for t in L:
            if t.get('rejected') or t.get('type') not in ROUTE: continue
            i = ALIAS.get(t['item'], t['item'])
            if i in d and d[i].get('src') != 'ledger': continue
            d[i] = {'src': 'ledger', 'task': t['task_id'], 'route': ROUTE[t['type']], 'family': t.get('family', 'hd'), 'credits': t.get('credits'), 'date': t['created'][:10]}
        save(d); print('записей', len(d)); return
    if sys.argv[1] == 'blender':
        d[sys.argv[2]]['blender'] = sys.argv[3]; save(d); print(d[sys.argv[2]]); return
    p = argparse.ArgumentParser(); p.add_argument('cmd'); p.add_argument('id'); p.add_argument('--task', required=True)
    p.add_argument('--route', choices=['image', 'views', 'text'], required=True); p.add_argument('--family', default='hd'); p.add_argument('--version', default='v3.5-20261108')
    p.add_argument('--geometry', choices=['standard', 'detailed'], default='standard'); p.add_argument('--texture', default='2K')
    p.add_argument('--faces', type=int, required=True); p.add_argument('--credits', type=int, required=True); p.add_argument('--blender')
    a = p.parse_args()
    d[a.id] = {k: v for k, v in dict(task=a.task, route=a.route, family=a.family, version=a.version, geometry=a.geometry, texture=a.texture,
                                     faces=a.faces, credits=a.credits, date=datetime.date.today().isoformat(), blender=a.blender).items() if v is not None}
    save(d); print(a.id, d[a.id])


main()
