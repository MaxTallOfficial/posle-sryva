"""Учёт кредитов Tripo: сколько ушло на каждую вещь и сколько нужно на оставшиеся.

python3 -I ledger.py БАЛАНС
  1. В сессии Claude Code вызвать tripo_list_model_tasks (page_size 50) по всем страницам и audit.py (он пишет tripo_models.json).
  2. БАЛАНС — число кредитов из шапки Tripo Studio на сейчас.
Задачи берутся из журнала сессии (как в fetch.py), ссылки никуда не пишутся. Итог — ledger.json рядом.

Цены — справочные (скилл tripo-studio-mcp, references/credit-rules.md) и сверены с балансом 2026-12-08:
HD v3.5 30 + текстура 2K 10 = 40; Smart Mesh P2 100 + 10 = 110 (замер: 11 моделей 5415 → 4205);
картинки в Tripo Studio (GPT Image) кредитов не тратят: баланс после всех картинок сошёлся без них.
"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
LOGS = os.path.expanduser('~/.claude/projects/-Users-maxtall-Farm')
OUT = os.path.join(HERE, 'ledger.json')
HD, SMART = 40, 110


_G = json.load(open(os.path.join(HERE, 'gen.json'), encoding='utf-8'))
GEN = {g['task']: g for g in _G.values() if isinstance(g, dict) and g.get('task')}
GEN_ID = {g['task']: k for k, g in _G.items() if isinstance(g, dict) and g.get('task')}  # вещь по задаче, если модель ещё не сверена audit.py


def price(t):
    tt, fam, ver = t['task_type'], t.get('model_family', ''), t.get('model_version', '')
    g = GEN.get(t['task_id'], {})  # настройки, которых нет в списке задач: «Ультра» +15, текстура 4K +10 (станки, 2026-12-09)
    extra = (15 if g.get('geometry') == 'detailed' else 0) + (10 if g.get('texture') == '4K' else 0)
    if tt in ('image_to_model', 'multiview_to_model', 'text_to_model'):
        if fam == 'smart_mesh': return SMART + extra
        if ver.startswith('v3.5'): return HD + extra
        return 25  # HD v3.1 и старше: 15 + текстура 10
    return {'segment_model': 40, 'rig_model': 20, 'text_to_motion': 20, 'retarget_model': 10,
            'complete_model': 0, 'import_model': 0, 'export_model': 0}.get(tt, 0)


def walk(o, out):
    if isinstance(o, str):
        s = o.lstrip()
        if s.startswith('{') and '"tasks"' in s[:40]:
            try: walk(json.loads(s), out)
            except ValueError: pass
    elif isinstance(o, dict):
        if isinstance(o.get('tasks'), list):
            for t in o['tasks']:
                if isinstance(t, dict) and 'task_id' in t: out[t['task_id']] = t
        for v in o.values(): walk(v, out)
    elif isinstance(o, list):
        for v in o: walk(v, out)


def tasks_from_logs():
    out = {}
    for f in sorted(glob.glob(f'{LOGS}/*.jsonl'), key=os.path.getmtime)[-10:]:
        for line in open(f, encoding='utf-8', errors='ignore'):
            if '"tasks' in line and 'task_type' in line:
                try: walk(json.loads(line), out)
                except ValueError: pass
    return out


def main(balance):
    tasks = tasks_from_logs()
    models = {m['model_id']: m for m in json.load(open(os.path.join(HERE, 'tripo_models.json')))}
    by_model = {mid: m.get('item') for mid, m in models.items()}
    rows, items = [], {}
    for t in sorted(tasks.values(), key=lambda t: t['create_time']):
        if t.get('status') != 'success': continue
        item = next((by_model.get(m) for m in t.get('model_ids', []) if by_model.get(m)), None)
        item = item or GEN_ID.get(t['task_id'])
        if t['task_type'] == 'retarget_model':
            item = by_model.get((t.get('retarget_result') or {}).get('model_id'))
        if t['task_type'] == 'text_to_motion':
            item = 'hero_female'  # движения делались для рига героини
        rejected = any(models.get(m, {}).get('status') == 'rejected' for m in t.get('model_ids', []))
        c = price(t)
        rows.append(dict(task_id=t['task_id'], created=t['create_time'][:16], type=t['task_type'],
                         family=t.get('model_family', ''), credits=c, item=item or '—', rejected=rejected))
        k = item or '—'
        items.setdefault(k, {'credits': 0, 'tasks': 0})
        items[k]['credits'] += c; items[k]['tasks'] += 1
    spent = sum(r['credits'] for r in rows)
    json.dump(dict(balance=balance, spent=spent, hd=HD, smart=SMART, items=items, tasks=rows,
                   note='Цены справочные (credit-rules.md), сверены с балансом 2026-12-08. Картинки Tripo Studio — 0.'),
              open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'задач: {len(rows)}, потрачено ≈ {spent}, баланс {balance}; по вещам:')
    for k, v in sorted(items.items(), key=lambda kv: -kv[1]['credits']):
        print(f'  {k:22} {v["credits"]:5}  ({v["tasks"]} задач)')


if __name__ == '__main__':
    main(int(sys.argv[1]))
