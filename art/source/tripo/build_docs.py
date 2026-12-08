"""Собирает промпты и документ «design/Промпты моделей/» из objects/*.json и проверяет данные.
python3 -I art/source/tripo/build_docs.py [--check] [партия ...]   (--check — только проверка, без записи)
python3 -I art/source/tripo/build_docs.py --show ID               (промпты одного объекта)"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', '..', 'design', 'Промпты моделей')
TITLES = {'01_buildings': 'Постройки и точки добычи', '02_tools_weapons': 'Инструменты, оружие, патроны, гранаты',
          '03_items': 'Расходники, находки, снаряжение, транспорт', '04_machines': 'Машины, боссы, работники',
          '05_nature_loot': 'Природа, лом, контейнеры, границы убежища', '06_world': 'Локации, бункеры, декор, коллекции, ресурсы'}
STATUS = {'ready': 'можно генерировать', 'needs_decision': 'нужно решение', 'after_hero': 'после героя', 'not_tripo': 'не для Tripo'}
# Только манера исполнения: ни одной детали, материала или цвета — иначе генератор дорисует их к любому предмету.
FAMILY = {
    'salvage': 'Made by hand from scrap: uneven cuts, rough honest joints, nothing factory-perfect.',
    'repaired': 'Old factory-made equipment, repaired by hand: straight sturdy shapes.',
    'bunker': 'Cold-war civil defence hardware: heavy, thick, simple, built to last.',
    'corp': 'Modern consumer product design: soft rounded shapes, clean even gaps, friendly look.',
    'industrial': 'Heavy industrial machinery design: boxy, massive, utilitarian.',
    'military': 'Military contractor design: low, angular, faceted, strict.',
    'overseer': 'Not made by humans: seamless, smooth, no bolts, no panel gaps.',
    'oldworld': 'Ordinary pre-war everyday object, recognisable at a glance.',
    'nature': 'Natural object with believable shapes.'}
WEAR = {'slight': 'Slightly worn: rubbed edges.', 'working': 'Worn but in use: a few large stains, dirt at the bottom.',
        'abandoned': 'Left outdoors for six years: sun-faded top, dull worn surfaces, dirt at the bottom.',
        'ruin': 'Ruined by six years outdoors: rust, broken edges.', 'none': ''}
STYLE = ('Style: stylized hand-painted game asset, big clean shapes, every part a separate raised volume, wide chamfered edges catching light. '
         'Strong contrast: light top faces, darker sides, deep shading where parts meet. Matte materials, few large wear patches. Not cartoon, not photorealistic.')
# Одна картинка — четыре вида 2 × 2 (решение пользователя 2026-12-08). «Правый бок» — правый для зрителя, который смотрит на перед.
ISO = ('Orthographic, each side seen straight on, camera raised about 25 degrees so the top faces are visible.')
HAND = ('Orthographic, camera level. The object stands upright as on a turntable, working end up, handle down; '
        'front and back show the broad side, right and left show the narrow edge.')
GUN = ('Orthographic, camera level. The weapon is horizontal as on a turntable: front shows its side with the muzzle pointing right, '
       'right looks into the muzzle, back shows the other side, left looks at the rear end.')
VIEW = {'tool': HAND, 'melee': HAND, 'gun': GUN}
NEG = 'text, letters, numbers, logo, ground, base, shadow, people, extra objects, tiny clutter, scratches noise, speckles, low poly, cartoon, photorealistic'
FACES = {'building': 11000, 'structure': 10000, 'tool': 4000, 'melee': 4000, 'gun': 8000, 'small': 2000, 'medfood': 3000, 'pack': 4000,
         'vehicle': 18000, 'machine': 10000, 'boss': 30000, 'prop': 4000, 'nature': 3000}
REQ = ['id', 'name', 'priority', 'status', 'source', 'kind', 'summary_ru']
KNOWN = set(REQ) | {'id_new', 'family', 'size_m', 'what_en', 'parts', 'proportions', 'tones', 'wear', 'forbid', 'separate', 'moving', 'points',
                    'decals', 'variants', 'conflicts', 'question', 'note', 'faces'}
LIMIT = 2000


def body(o):
    s = o['what_en'].rstrip('.') + '.\nExactly these parts, nothing else:\n'
    s += '\n'.join(f'{i}. {p}' for i, p in enumerate(o['parts'], 1))
    s += f"\nProportions: {o['proportions']}"
    t = o['tones']
    s += f'\nColours: light {t[0]}; dark {t[1]}; only accent {t[2]}.'
    return s


def prompt_text(o):
    s = body(o) + '\n' + ' '.join(x for x in (FAMILY[o['family']], WEAR[o['wear']], STYLE) if x)
    if o.get('forbid'):
        s += '\nMust NOT have: ' + ', '.join(o['forbid']) + '.'
    return s


def prompt_image(o):
    return ('Turnaround sheet of ONE object for 3D modeling. Square image, highest resolution, 2 x 2 grid of equal cells: '
            'top-left FRONT, top-right RIGHT SIDE (the side on the viewer\'s right in the front view), bottom-left BACK, bottom-right LEFT SIDE. '
            'The same object in every cell: identical parts, shape, colours and wear, same scale; it only turns by 90 degrees. '
            f'{VIEW.get(o["kind"], ISO)} Each view is whole and centered in its cell with empty space around it. '
            'Plain flat light grey background, soft even light, no cast shadow, no ground, no grid lines, no captions. '
            'Sides that are not described stay plain: nothing new appears on the back or on the sides.\n\n'
            f'{prompt_text(o)}\nNever add: {NEG}.')


def has_image(o):
    return os.path.exists(os.path.join(HERE, '..', '..', 'concept', 'tripo', o['id'], 'concept.png'))


def check(o, batch):
    e = [f'нет поля {k}' for k in REQ if not o.get(k)]
    e += [f'лишнее поле {k}' for k in o if k not in KNOWN]
    if o.get('status') not in STATUS: e.append('status?')
    if o.get('kind') not in FACES: e.append('kind?')
    if o.get('status') == 'needs_decision' and not o.get('question'): e.append('нет question')
    if o.get('status') == 'ready':
        e += [f'нет поля {k}' for k in ('family', 'what_en', 'parts', 'proportions', 'tones', 'wear', 'size_m') if not o.get(k)]
        if not e:
            if o['family'] not in FAMILY: e.append('family?')
            if o['wear'] not in WEAR: e.append('wear?')
            if len(o['tones']) != 3: e.append('tones: нужно 3')
            if len(o['size_m']) != 3: e.append('size_m: нужно 3 числа')
        if not e:
            n = len(prompt_text(o))
            if n > LIMIT: e.append(f'промпт {n} > {LIMIT}')
            en = ' '.join([o['what_en'], *o['parts'], o['proportions'], *o['tones']])
            if re.search('[а-яё]', en, re.I): e.append('кириллица в английских полях')
            if re.search(r'\bred\b', en, re.I) and o['kind'] not in ('machine', 'boss', 'structure'): e.append('красный цвет у полезной вещи')
            if re.search(r'red cross', en, re.I): e.append('красный крест')
    return [f'{batch}: {o.get("id", "?")}: {x}' for x in e]


def md(o):
    s = [f"### `{o['id']}` — {o['name']}", '']
    sz = ' × '.join(f'{x:g}'.replace('.', ',') for x in o['size_m']) + ' м' if o.get('size_m') else 'не задан'
    s.append(f"**{o['priority']}** · {STATUS[o['status']]} · размер {sz} · до {o.get('faces', FACES[o['kind']])} треугольников"
             + (' · имя ассета новое' if o.get('id_new') else ''))
    s += ['', o['summary_ru'], '']
    if o.get('question'): s += [f"**Вопрос:** {o['question']}", '']
    for k, t in (('separate', 'Отдельно от модели'), ('decals', 'Надписи и знаки в Blender'), ('variants', 'Варианты и состояния'),
                 ('conflicts', 'Противоречия в документах'), ('note', 'Примечание')):
        v = o.get(k)
        if v: s.append(f"- **{t}:** {'; '.join(v) if isinstance(v, list) else v}")
    if o.get('moving'): s.append('- **Движется:** ' + '; '.join(f"`{m['node']}` — {m['what']}" for m in o['moving']))
    if o.get('points'): s.append('- **Точки:** ' + ', '.join(f'`{p}`' for p in o['points']))
    s.append('- **Источник:** ' + '; '.join(o['source']))
    if o['status'] == 'ready':
        s += ['', f"Картинка: {'есть' if has_image(o) else 'нужна'}. Промпт копировать целиком, файл назвать `{o['id']}.png`.", '', '```text', prompt_image(o), '```']
    return '\n'.join(s) + '\n'


def main():
    a = sys.argv[1:]
    data = {os.path.basename(f)[:-5]: json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(f'{HERE}/objects/*.json'))}
    if a[:1] == ['--show']:
        o = next(o for v in data.values() for o in v if o['id'] == a[1])
        return print(prompt_image(o), '\n\n--- текст для Tripo:', len(prompt_text(o)), 'знаков; face_limit', o.get('faces', FACES[o['kind']]))
    only = [x for x in a if x != '--check']
    errs, seen = [], {}
    for b, v in data.items():
        for o in v:
            if o.get('id') in seen: errs.append(f"{b}: {o['id']}: повтор, уже есть в {seen[o['id']]}")
            seen[o.get('id')] = b
            if not only or b in only: errs += check(o, b)
    for b, v in data.items():
        if not only or b in only:
            c = {s: sum(o.get('status') == s for o in v) for s in STATUS}
            print(b, len(v), c)
    print('\n'.join(errs) if errs else 'ошибок нет')
    if '--check' in a or errs: return sys.exit(1 if errs else 0)
    os.makedirs(OUT, exist_ok=True)
    idx = ['# Промпты моделей для Tripo', '', 'Собрано скриптом `art/source/tripo/build_docs.py` из `art/source/tripo/objects/`. Руками не править. '
           'Правила — `art/source/tripo/ПРАВИЛА.md`.', '', 'Порядок: промпт → картинка с четырьмя видами (GPT Image 2.5 в Tripo Studio, 1:1, 4K) → проверка картинки → модель в Tripo → проверка модели → GitHub. '
           'Какие картинки ещё нужны, видно в [очереди](Очередь%20картинок.md).', '', '| Раздел | Всего | Можно генерировать | Нужно решение | После героя | Не для Tripo |', '|---|---|---|---|---|---|']
    for b, v in data.items():
        t = TITLES.get(b, b); fn = f'{b[:2]} {t}.md'
        c = [sum(o['status'] == s for o in v) for s in STATUS]
        idx.append(f"| [{t}]({fn.replace(' ', '%20')}) | {len(v)} | " + ' | '.join(map(str, c)) + ' |')
        open(os.path.join(OUT, fn), 'w', encoding='utf-8').write(f'# {t}\n\n' + '\n'.join(md(o) for o in v))
    need = [(o, b) for b, v in data.items() for o in v if o['status'] == 'ready' and not has_image(o)]
    que = ['# Очередь картинок', '', f'Нужно картинок: {len(need)}. Сверху то, что нужно игре раньше.', '']
    for pr in ('P0', 'P1', 'P2', '—'):
        x = [(o, b) for o, b in need if o['priority'] == pr]
        if x: que += [f'## {pr} — {len(x)}', ''] + [f"- `{o['id']}` {o['name']} — раздел {b[:2]}" for o, b in x] + ['']
    open(os.path.join(OUT, 'Очередь картинок.md'), 'w', encoding='utf-8').write('\n'.join(que))
    q = [(o, b) for b, v in data.items() for o in v if o['status'] == 'needs_decision']
    idx += ['', '## Вопросы к пользователю', ''] + [f"- **{o['name']}** (`{o['id']}`): {o['question']}" for o, b in q]
    open(os.path.join(OUT, '00 Оглавление.md'), 'w', encoding='utf-8').write('\n'.join(idx) + '\n')


main()
