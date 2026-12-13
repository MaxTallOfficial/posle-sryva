"""Короткие промпты под Nano Banana (Gemini) из файлов «Осталось».
python3 -I art/source/tripo/nano.py   (после remaining.py)

Общее (раскладка 2×2, правила видов, стиль, запреты) вынесено в «Nano Banana/00 Инструкция для Gemini.md».
С 2026-12-08 — один вид в изометрии (четыре вида Gemini не сводит). В промпте только сама вещь и картинки: 1 — стиль, 2 — прошлая версия или эталон детали."""
import os, re, json, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DOCS = os.path.join(ROOT, 'design', 'Промпты моделей')
SRC = os.path.join(DOCS, '_Архив (устарело)', 'Осталось')
OUT = os.path.join(DOCS, 'Nano Banana')
T = 'art/concept/tripo/'
# Образцы стиля (решение 2026-12-08): топор и верстак 1 — первые удачные картинки; лист из девяти вещей Gemini вставлял в картинку.
STY = [f'Картинка 1 (стиль): `{T}tool_axe_1/concept.png`  ', f'Картинка 2 (стиль): `{T}workbench_1/concept.png`  ']
STYLE_NOTE = ('Images 1 and 2 are finished assets of this game, given ONLY as style samples: match their hand-painted rendering, colours, wear and finish exactly; '
              'never draw their objects and never copy their four-view layout.')


def renum(t):
    """Картинки 1–2 — образцы стиля, прошлая версия или эталон детали — картинка 3."""
    t = t.replace('Image 2', 'Image 3').replace('Image 1', 'Images 1 and 2')
    return STYLE_NOTE + '\n\n' + t


BOARD = {'big': T + 'style/board_buildings.png', 'small': T + 'style/board_props.png'}

OBJ = {o['id']: o for f in sorted(glob.glob(os.path.join(ROOT, 'art', 'source', 'tripo', 'objects', '*.json'))) for o in json.load(open(f, encoding='utf-8'))}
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


def short(p, extra, oid=None):
    """Из полного промпта — только описание вещи."""
    head, _, body = p.partition('No black outlines, no flat cartoon fill.')
    body = body.strip()
    body = re.sub(r' ?Style: .*?Not cartoon, not photorealistic\.', '', body, flags=re.S)
    body = re.sub(r'View rules, check every cell against them:\n(?:- .*\n)+', '', body)
    body = re.sub(r'\nNever add: .*$', '', body.strip())
    body = body.replace('Exactly these parts, nothing else:', 'Parts (exactly these, nothing else):')
    lines = body.split('\n')
    first, rest = lines[0], '\n'.join(lines[1:]).strip()
    # Один вид в изометрии: четыре вида Gemini держать не может (три пробы лесопилки — виды не сходятся).
    rest = re.sub(r'What each view shows:\n(FRONT: (.*)\n)?(RIGHT SIDE: (.*)\n)?(?:(?:BACK|LEFT SIDE): .*\n?)*',
                  lambda m: ''.join(f'Seen from the {w}: {t}\n' for w, t in (('front', m[2]), ('right', m[4])) if t), rest + '\n').strip()
    rest = rest.replace(' in the same four views and at the same scale', ' at the same scale').replace('four views', 'view')
    o = OBJ.get(oid, {})
    if o.get('layout_en'):
        # Раскладка в метрах вместо описания четырёх видов: где что стоит, на чём держится, как работает.
        rest = re.sub(r'\nSeen from the (front|right): .*', '', rest)
        lay = ([f"How it works: {o['function_en']}"] if o.get('function_en') else []) + [f"Layout (left to right = width, front to back = depth): {o['layout_en']}"] \
            + ([f"In the picture: {o['iso_en']}"] if o.get('iso_en') else [])
        rest = rest.replace('\nMaterials:', '\n' + '\n'.join(lay) + '\nMaterials:', 1) if '\nMaterials:' in rest else rest + '\n' + '\n'.join(lay)
    cam = o.get('camera_en') or 'seen from the front-right corner and from above'
    out = [f'Make ONE image: a single isometric render of one 3D game model, {cam}, '
           f'the whole object centred on a plain light grey background. The object: {first}']
    if 'seen close up' in head:
        out.append('Small item seen close up: paint it as richly as the axe and the revolver in Image 1: believable weight and thickness, '
                   'worn uneven facets, several tones in every surface. Wood is medium warm brown, never pale beige.')
    last = re.search(r'The LAST attached picture[^\n]*', head)
    if last: out.append(last[0].replace('The LAST attached picture', 'Image 3').replace('the last picture', 'Image 3'))
    out.append(rest)
    out.append('Match the painting style of Image 1. Final check: square 1:1 image with ONE view of ONE object; '
               'a render of a 3D game model like Image 1, not a drawing: no outlines, no line art, no pencil or ink lines; no text, no labels, no frames; '
               'isometric: camera raised about 30 degrees, top faces visible, no perspective, parallel lines stay parallel; every part stands where the layout puts it and does its job; '
               'the whole object fits with empty space around it; no ground, no ground line, no shadow, no platform; every leg and support ends at the same level, nothing floats; '
               'exactly the listed parts and counts; muted colours, no orange wood.')
    if o.get('camera_en'): out[-1] = out[-1].replace('camera raised about 30 degrees, top faces visible', 'camera exactly as described at the start')
    return '\n\n'.join(out).replace(', in the same four views and at the same scale', ', at the same scale, as one isometric view').replace('the last picture', 'Image 3').replace('the LAST attached picture', 'Image 3')


os.makedirs(OUT, exist_ok=True)
for fn in sorted(f for f in os.listdir(SRC) if re.match(r'0[1-6] .+\.md$', f)):
    sec, text = fn[:2], open(os.path.join(SRC, fn), encoding='utf-8').read()
    intro, *blocks = re.split(r'(?m)^(?=## |### )', text)
    s = [f'# Nano Banana: {fn[3:-3]}', '',
         'Сначала — системная инструкция из `00 Инструкция для Gemini.md`. Тут у каждой вещи: какие картинки приложить (1 — стиль, 2 — если указана: прошлая версия или эталон детали), '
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
            # Уровень или состояние: картинка 2 — прошлая версия этой вещи (лист четырёх видов), рисуем новую одним видом.
            s += STY + [f'Картинка 3 (прошлая версия этой вещи): `{base[1]}`']
            text = renum(short(p[1], b, i).replace('Image 3', 'Image 2').replace('The object:', 'Image 2 shows the previous version of this object. Draw its new version, as one isometric view:'))
        elif base:
            s += STY + [f'Картинка 3 (эталон детали): `{base[1]}`']
            text = renum(short(p[1], b, i).replace('Image 3', 'Image 2'))
        else:
            s += [x.rstrip() for x in STY]
            text = renum(short(p[1], b, i))
        s += ['', '```text', text, '```', '']
    open(os.path.join(OUT, fn), 'w', encoding='utf-8').write('\n'.join(s))
    print(fn, sum(1 for b in blocks if b.startswith('### ')))
