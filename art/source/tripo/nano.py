"""Короткие промпты под Nano Banana (Gemini) из файлов «Осталось».
python3 -I art/source/tripo/nano.py   (после remaining.py)

Общее (раскладка 2×2, правила видов, стиль, запреты) вынесено в «Nano Banana/00 Инструкция для Gemini.md».
В каждом промпте остаётся только сама вещь; у каждой вещи — какие картинки приложить первой, второй и третьей."""
import os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DOCS = os.path.join(ROOT, 'design', 'Промпты моделей')
SRC = os.path.join(DOCS, 'Осталось')
OUT = os.path.join(DOCS, 'Nano Banana')
T = 'art/concept/tripo/'
BOARD = {'big': T + 'style/board_buildings.png', 'small': T + 'style/board_props.png'}
# Образцы раскладки: готовые листы четырёх видов нашей игры, по роду вещи.
LAYOUT = {'big': T + 'workbench_1/concept.png', 'machine': T + 'mower/concept.png', 'small': T + 'gun_zip_revolver/concept.png',
          'nature': T + 'stump_pine/concept.png', 'scrap': T + 'scrap_car/concept.png'}

SIZE = {}
for f in os.listdir(DOCS):
    if re.match(r'0[1-6] .+\.md$', f):
        for m in re.finditer(r'### `(\w+)`[^\n]*\n\n\*\*[^\n]*?размер ([\d,]+) × ([\d,]+) × ([\d,]+) м', open(os.path.join(DOCS, f), encoding='utf-8').read()):
            SIZE[m[1]] = max(float(m[i].replace(',', '.')) for i in (2, 3, 4))


def kind(sec, i):
    big = SIZE.get(i, 1) >= 1.2
    if sec == '04': return 'machine'
    if sec == '05' and re.match(r'(scrap|dump|cable|loot_container|concrete)', i): return 'scrap'
    if sec == '05' and re.match(r'(stump|log|tree|bush|boulder|stone|rock|branch|deadwood|crop|grass|flower|reed|mushroom)', i): return 'nature'
    return 'big' if big or sec == '01' else 'small'


def short(p, extra):
    """Из полного промпта — только описание вещи."""
    head, _, body = p.partition('No black outlines, no flat cartoon fill.')
    body = body.strip()
    body = re.sub(r' ?Style: .*?Not cartoon, not photorealistic\.', '', body, flags=re.S)
    body = re.sub(r'View rules, check every cell against them:\n(?:- .*\n)+', '', body)
    body = re.sub(r'\nNever add: .*$', '', body.strip())
    body = body.replace('Exactly these parts, nothing else:', 'Parts (exactly these, nothing else):')
    lines = body.split('\n')
    first, rest = lines[0], '\n'.join(lines[1:]).strip()
    out = ['Make a new image in exactly the format of Image 2: four orthographic renders of one 3D game model in a 2 x 2 grid, '
           'with the same rendering, soft light, camera height, straight-on view, grey background and size in the cell as Image 2. '
           f'Replace the object of Image 2 with this new object: {first}']
    if 'seen close up' in head:
        out.append('Small item seen close up: paint it as richly as the axe and the revolver in Image 1: believable weight and thickness, '
                   'worn uneven facets, several tones in every surface. Wood is medium warm brown, never pale beige.')
    last = re.search(r'The LAST attached picture[^\n]*', head)
    if last: out.append(last[0].replace('The LAST attached picture', 'Image 3').replace('the last picture', 'Image 3'))
    out.append(rest)
    out.append('Match the painting style of Image 1 and the format of Image 2. Final check: square 1:1 image; '
               'a 3D render like Image 2, not a drawing: no outlines, no line art, no pencil or ink lines; no text, no labels, no frames, no ground line; '
               'every view straight-on like Image 2, never three-quarter, parallel lines stay parallel; the camera at the same height in all four views; '
               'FRONT uses exactly the same straight-on camera as BACK: the long edges of the object run exactly horizontal across the picture, nothing turned at an angle; '
               'in the side views long parts that go away from the viewer are seen end-on and short, never stretching into the distance; '
               'a wheel, disc or cover seen round from one side is a thin edge from the side turned 90 degrees, never round in all views; '
               'the same single solid object in all four cells, parts overlapping in depth in the side views; every leg and support stands at the same invisible ground level, nothing floats; '
               'the same count of every part in all views; muted colours, no orange wood.')
    return '\n\n'.join(out).replace('the last picture', 'Image 3').replace('the LAST attached picture', 'Image 3')


os.makedirs(OUT, exist_ok=True)
for fn in sorted(f for f in os.listdir(SRC) if re.match(r'0[1-6] .+\.md$', f)):
    sec, text = fn[:2], open(os.path.join(SRC, fn), encoding='utf-8').read()
    intro, *blocks = re.split(r'(?m)^(?=## |### )', text)
    s = [f'# Nano Banana: {fn[3:-3]}', '',
         'Сначала — системная инструкция из `00 Инструкция для Gemini.md`. Тут у каждой вещи: какие картинки приложить (1 — стиль, 2 — раскладка, 3 — если указано), '
         'короткий промпт и куда сохранить. Список и порядок — как в папке «Осталось»; уже сделанного тут нет.', '']
    for b in blocks:
        if b.startswith('## '):
            s.append(b.rstrip() + '\n'); continue
        m = re.match(r'### (\d+)\. `(\w+)` — (.+)', b)
        p = re.search(r'```text\n(.*?)\n```', b, re.S)
        if not m or not p:
            s.append(b.rstrip() + '\n'); continue
        i = m[2]; k = kind(sec, i)
        board = BOARD['big' if k in ('big', 'machine', 'scrap') else 'small']
        note = [l for l in b.split('\n') if l.startswith(('Что не так:', 'Старая модель:', 'Сохранить как'))]
        base = re.search(r'Третьей приложить: `([^`]+)`', b)
        desc = b.split('\n\n')[1].strip() if b.count('\n\n') > 1 else ''
        if desc.startswith(('Что не так', 'Сохранить как', 'Старая модель')): desc = ''
        s += [f'### {m[1]}. `{i}` — {m[3]}', ''] + ([desc, ''] if desc else []) + [x + '\n' for x in note]
        part = base and 'shows one part used in this object' in p[1]   # эталон детали (батарея) — отдельной третьей картинкой
        if base and not part:
            # Уровень или состояние: правим саму прошлую картинку — она и раскладка, и образец этой вещи.
            s += [f'Картинка 1 (стиль): `{board}`  ', f'Картинка 2 (прошлая версия этой вещи): `{base[1]}`']
            text = short(p[1], b).replace('Image 3', 'Image 2').replace('Replace the object of Image 2 with this new object:', 'Image 2 shows the previous version of this object. Draw its new version:')
        else:
            s += [f'Картинка 1 (стиль): `{board}`  ', f'Картинка 2 (раскладка): `{LAYOUT[k]}`' + ('  ' if base else '')]
            if base: s.append(f'Картинка 3 (эталон детали): `{base[1]}`')
            text = short(p[1], b)
        s += ['', '```text', text, '```', '']
    open(os.path.join(OUT, fn), 'w', encoding='utf-8').write('\n'.join(s))
    print(fn, sum(1 for b in blocks if b.startswith('### ')))
