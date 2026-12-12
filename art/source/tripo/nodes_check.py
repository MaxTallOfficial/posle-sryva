"""Проверка узлов готовой модели перед приёмкой: всё, чего требуют запись объекта и код, есть в .glb.

python3 -I art/source/tripo/nodes_check.py ID… | --all        art/export/<id>.glb или пакет с корнем <id>
python3 -I art/source/tripo/nodes_check.py ID --file x.glb    модель до выгрузки

Требования: moving[].node и points записи (objects/*.json); пустышки, out_* и узлы MOTION из
export_stations.json (договор станков); nodes_check.json (то, чего запись формально не задаёт).
Подвижный узел без сетки (сам и дети) крутить нечем; у колёс точка вращения должна быть в самом колесе.
Код выхода: 1 — есть пропуски (для названных id — ещё и когда проверить нечего: нет файла, ярлык LFS)."""
import glob, json, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(HERE + '/../../..')
EXPORT = ROOT + '/art/export'
# вещи, чью модель игра берёт не из <id>.glb
MODEL_FILE = {'terminal': 'terminal_v2', 'cable_drum': 'cable_reel', 'fence_old_a': 'yard_sources', 'fence_old_b': 'yard_sources'}


def load_json(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def expand(text):
    """'door_l, door_r' и 'bubble_1…bubble_5' / 'ring_1…8' → список имён."""
    out = []
    for name in filter(None, (s.strip() for s in text.split(','))):
        m = re.fullmatch(r'(.*?)(\d+)\s*(?:…|\.\.\.)\s*(?:\1)?(\d+)', name)
        out += [f'{m[1]}{i}' for i in range(int(m[2]), int(m[3]) + 1)] if m else [name]
    return out


def read_glb(path):
    """JSON-чанк glb; ярлык LFS читается из локального кэша, без кэша — None."""
    with open(path, 'rb') as f:
        head = f.read(200)
        if head.startswith(b'version https://git-lfs'):
            oid = re.search(rb'oid sha256:([0-9a-f]{64})', head)[1].decode()
            cached = f'{ROOT}/.git/lfs/objects/{oid[:2]}/{oid[2:4]}/{oid}'
            return read_glb(cached) if os.path.exists(cached) else None
        if head[:4] != b'glTF':
            raise ValueError(f'не glb: {path}')
        f.seek(12)
        size = struct.unpack('<I', f.read(4))[0]
        f.seek(20)
        return json.loads(f.read(size))


def root_name(g, i):
    return g['nodes'][i].get('name', '')


def tree(g, ident):
    """Узлы вещи: {короткое имя: индекс}. В пакете — только поддерево корня <id>."""
    top = g['scenes'][g.get('scene', 0)]['nodes']
    own = [i for i in top if root_name(g, i).lower().replace('_', '') == ident.lower().replace('_', '')]
    stack, found = list(own or top), {}
    while stack:
        i = stack.pop()
        name = root_name(g, i)
        name = re.sub(r'\.\d{3}$', '', name)
        if '.' in name:  # forge.anvil, bed_planted.use
            name = name.split('.', 1)[1]
        found.setdefault(name, i)
        stack += g['nodes'][i].get('children', [])
    return found


def has_mesh(g, i):
    n = g['nodes'][i]
    return 'mesh' in n or any(has_mesh(g, c) for c in n.get('children', []))


def off_pivot(g, i):
    """Начало координат узла вне габаритов его сетки (с запасом 10 %)."""
    n = g['nodes'][i]
    if 'mesh' not in n:
        return False
    acc = [g['accessors'][p['attributes']['POSITION']] for p in g['meshes'][n['mesh']]['primitives']]
    lo = [min(a['min'][k] for a in acc) for k in range(3)]
    hi = [max(a['max'][k] for a in acc) for k in range(3)]
    pad = 0.1 * max(h - l for l, h in zip(lo, hi))
    return any(not lo[k] - pad <= 0 <= hi[k] + pad for k in range(3))


def motion_names():
    """Имена из таблицы MOTION в game/src/motion.ts."""
    with open(ROOT + '/game/src/motion.ts', encoding='utf-8') as f:
        block = re.search(r'const MOTION\b.*?\n\};', f.read(), re.S)
    if not block:
        sys.exit('nodes_check: в motion.ts не найдена таблица MOTION')
    return set(re.findall(r'^\s*(\w+):\s*\{', block[0], re.M))


def requirements():
    """id → (приоритет, {узел: подвижный ли})."""
    req = {}
    for path in sorted(glob.glob(HERE + '/objects/*.json')):
        for r in load_json(path):
            need = {}
            for p in r.get('points', []):
                need.update({n: False for n in expand(p)})
            for m in r.get('moving', []):
                need.update({n: not (n == 'steam' or n.startswith('fx_')) for n in expand(m['node'])})
            req[r['id']] = (r.get('priority', '—'), need)
    motion = motion_names()
    for ident, c in load_json(HERE + '/export_stations.json').items():
        need = req.setdefault(ident, ('—', {}))[1]
        for n in c['nodes']:
            short = n['name'].split('.', 1)[-1]
            if short not in (ident, 'base', 'Body') and (not n['mesh'] or short.startswith('out_') or short in motion):
                need.setdefault(short, False)
    for ident, names in load_json(HERE + '/nodes_check.json').items():
        if ident != '_':
            need = req.setdefault(ident, ('—', {}))[1]
            for n in names:
                need.setdefault(n, False)
    return req


def bundles():
    """Корни общих файлов (items_*.glb, stones.glb …) → файл."""
    index = {}
    for path in sorted(glob.glob(EXPORT + '/*.glb')):
        g = read_glb(path)
        if g:
            for i in g['scenes'][g.get('scene', 0)]['nodes']:
                index.setdefault(root_name(g, i), path)
    return index


def check(ident, need, path):
    """(статус, текст): ok | fail | lfs | none."""
    if not path or not os.path.exists(path):
        return 'none', 'нет .glb в art/export'
    g = read_glb(path)
    if g is None:
        return 'lfs', f'ярлык LFS без кэша ({os.path.relpath(path, ROOT)}), сделать git lfs pull'
    nodes = tree(g, ident)
    lower = {n.lower(): n for n in nodes}
    missing, empty, pivot = [], [], []
    for name, moving in need.items():
        if name not in nodes:
            missing.append(f'{name} (есть {lower[name.lower()]}: регистр)' if name.lower() in lower else name)
        elif moving and not has_mesh(g, nodes[name]):
            empty.append(name)
        elif moving and name.lower().startswith('wheel') and off_pivot(g, nodes[name]):
            pivot.append(name)
    bad = [f'{title}: {", ".join(sorted(v))}' for title, v in
           (('нет', missing), ('без сетки', empty), ('точка вращения вне колеса', pivot)) if v]
    return ('fail', '; '.join(bad)) if bad else ('ok', f'узлов {len(need)}')


def main(argv):
    file = None
    if '--file' in argv:
        i = argv.index('--file')
        file = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    every = argv == ['--all']
    if not argv or (file and (every or len(argv) != 1)) or (not every and any(a.startswith('-') for a in argv)):
        sys.exit(__doc__)
    req, index = requirements(), None
    count = dict.fromkeys(('ok', 'fail', 'lfs', 'none'), 0)
    for ident in (sorted(req) if every else argv):
        if ident not in req:
            sys.exit(f'nodes_check: нет записи {ident}')
        priority, need = req[ident]
        if not need:
            if not every:
                print(f'ok    {ident}: запись узлов не требует')
            continue
        path = file or f'{EXPORT}/{MODEL_FILE.get(ident, ident)}.glb'
        if not os.path.exists(path) and not file:
            index = bundles() if index is None else index
            path = index.get(ident)
        status, text = check(ident, need, path)
        count[status] += 1
        print(f'{status.upper():5} {ident} [{priority}]: {text}')
    if every:
        print(f'итого: с требованиями {sum(count.values())}, проверено {count["ok"] + count["fail"]}, '
              f'не проходит {count["fail"]}, ярлык LFS {count["lfs"]}, нет .glb {count["none"]}')
    return 1 if count['fail'] or (not every and (count['lfs'] or count['none'])) else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
