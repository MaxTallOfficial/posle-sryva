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
    'smith': 'Made by a skilled smith from salvaged metal: straight even edges, clean bevels, sturdy visible joints.',
    'repaired': 'Old factory-made equipment, repaired by hand: straight sturdy shapes.',
    'bunker': 'Cold-war civil defence hardware: heavy, thick, simple, built to last.',
    'corp': 'Modern consumer product design: soft rounded shapes, clean even gaps, friendly look.',
    'industrial': 'Heavy industrial machinery design: massive, utilitarian, simple strong shapes.',
    'military': 'Military contractor design: low, angular, faceted, strict.',
    'overseer': 'Not made by humans: seamless, smooth, no bolts, no panel gaps.',
    'oldworld': 'Ordinary pre-war everyday object, recognisable at a glance.',
    'nature': 'Natural object with believable shapes.'}
WEAR = {'slight': 'Almost new: lightly rubbed edges.', 'working': 'Worn but in use: rubbed light edges, slightly darker near the ground.',
        'abandoned': 'Left outdoors for six years: sun-faded top, dull worn surfaces, dirt at the bottom.',
        'ruin': 'Ruined by six years outdoors: rust, broken edges.', 'none': ''}
# Слова стиля — из промптов, по которым вышли утверждённые картинки станка и топора. Не пересказывать своими словами.
STYLE = ('Style: simplified stylized game asset, hand-painted, readable when small on a phone screen. Big clean shapes, every part a separate raised volume, '
         'wide chamfered edges that catch light. Strong value contrast: light top faces, clearly darker sides, deep shading where parts meet. '
         'Matte materials, soft painted variation. Not cartoon, not photorealistic.')
# Словарь материалов: одно описание на всю игру. Дерево, железо, камень, жёлтая краска сняты с утверждённой картинки станка (2026-12-08),
# остальные подобраны к ним. Объект называет ключи в поле materials.
MATERIALS = {
    'wood': 'WOOD: thick pieces in warm honey-brown, light #DAA16D, middle #BB8960, dark #886348; smooth painted faces, a few long darker grain lines, light chamfers, dark gaps between boards. No stains unless listed.',
    'old_wood': 'OLD WOOD: weathered warm grey-brown, darker and duller than fresh wood, a few long cracks along the grain, light worn edges.',
    'iron': 'IRON AND STEEL: warm grey-brown, light #9C806F, middle #685850, dark #3C322D; smooth faces, light worn edges, a few large soft orange-brown rust patches #8E6349. Never black.',
    'cast_iron': 'CAST IRON: very dark warm grey, smooth heavy shapes, light worn edges, no rust.',
    'clean_steel': 'CLEAN STEEL: light warm grey metal, matte, soft light edges, no rust.',
    'duralumin': 'DURALUMIN: pale matte silver-grey sheet, soft wide highlights, light edges, no rust.',
    'corrugated': 'CORRUGATED SHEET: sun-faded whitish warm grey, wide even ribs, light ridges, darker grooves, a few large soft rust patches at the edges.',
    'copper': 'COPPER: warm orange-brown, matte, soft light edges.',
    'brass': 'BRASS: muted warm yellow metal, matte, soft light edges.',
    'stone': 'STONE: warm grey, light #BCA592, middle #9B8472, dark #776457; big clean facets, no small cracks.',
    'concrete': 'CONCRETE: light warm grey, smooth large faces, chipped corners, no small cracks.',
    'blocks': 'CONCRETE BLOCKS: light warm grey large blocks, each with a soft chamfer, clear darker joints.',
    'brick': 'BRICK: muted brown bricks, large and simplified, clear lighter joints. Not red.',
    'yellow_paint': 'YELLOW PAINT: warm ochre yellow #D9922E with brown shading #9A6224. Not lemon.',
    'blue_paint': 'BLUE PAINT: muted workshop blue, darker blue shading, light rubbed edges.',
    'paint': 'PAINTED METAL: one flat muted colour as named in the list, darker shading of the same colour, light rubbed edges.',
    'white_plastic': 'WHITE PLASTIC: warm white matte shell, soft grey shading, clean rounded edges.',
    'dark_plastic': 'DARK PLASTIC: matte graphite grey, soft light edges.',
    'rubber': 'RUBBER: matte dark warm grey, soft shapes, no shine.',
    'glass': 'GLASS: simple smooth surface, one broad soft highlight, no reflections of surroundings.',
    'cloth': 'CLOTH: thick matte fabric in large simple folds, visible chunky seams, no fine weave.',
    'leather': 'LEATHER: matte warm brown, thick edges, large simple creases.',
    'rope': 'ROPE: thick, few large clear turns.',
    'plant_coloured': 'COLOURED PLANT: living matte leaves, stems and fruit in the colours listed above, thick simple shapes, soft lighter edges, one clear middle vein, no plastic shine.',
    'cable': 'CABLES: thick smooth insulated electric cables, matte, dark unless another colour is listed, few simple bends.',
    'wire': 'WIRE: smooth thick metal wire, dark warm grey, a few clear turns with a twisted knot, not rope.',
    'ceramic': 'CERAMIC AND ENAMEL: dull aged surface, muted low-saturation colour, one soft highlight, large chips down to dark metal.',
    'paper': 'PAPER AND CARDBOARD: thick matte sheets, simple folds, no print.',
    'plant': 'PLANTS: few large thick leaves with one clear middle line, two tones of green, no fine foliage.',
    'food': 'FOOD: big simple recognisable shapes, matte, two or three warm tones.',
    'soil': 'SOIL: loose crumbly earth, light #8A6A4E, middle #5E4634, dark #3A2A20; small and medium soft crumbs, matte, no flat plates, never stone-like.',
    'titanium': 'TITANIUM: dark matte grey metal, soft blue-violet sheen, bright thin edges, no rust.',
    'tungsten': 'TUNGSTEN: matte near-black metal, dull grey edges, no shine.',
    'alloy_steel': 'ALLOY STEEL: dark smooth grey steel, faint blue heat tint at edges, no rust.',
    'gold': 'GOLD: warm deep yellow metal, one soft highlight.',
    'lead': 'LEAD: dull blue-grey soft metal, rounded edges, no rust.',
    'magnet': 'MAGNET: smooth bright silver metal, one broad highlight.',
    'crystal': 'CRYSTAL: large flat facets, half-clear, colour as named in the list, no glow.',
    'coal': 'COAL: black, large flat facets, soft cool highlights.',
    'circuit': 'CIRCUIT BOARD: flat matte board, colour as named in the list, few large simple parts, no tiny traces.',
    'overseer_glass': 'BLACK GLASS-METAL: smooth seamless black surface, one broad cool highlight.',
    'clean_ceramic': 'CERAMIC: smooth matte surface, one soft highlight, no chips.',
    'plastic': 'PLASTIC: smooth matte surface, colour as named in the list, soft rounded edges.',
    'film': 'PLASTIC FILM: milky half-clear sheet, large simple folds.',
    'cork': 'CORK AND FOAM: matte, soft, one flat tone, rounded edges.',
    'bleached_wood': 'SUN-BLEACHED WOOD: light warm grey-beige, a few long cracks along the grain, light worn edges.',
    'painted_wood': 'PAINTED WOOD: one faded colour as named in the list, large peeled patches showing wood.',
    'bark': 'BARK: thick and simplified, large raised plates or large marks as named in the list.',
    'moss': 'MOSS AND LICHEN: flat soft patches with clear edges, muted green, no fine strands.',
    'dry_plant': 'DRY PLANTS: straw-yellow and brown, thick simple stems and leaves, no green.',
    'whitewash': 'WHITEWASH: old matte grey-beige lime, light #C9BFAE, middle #A99D8B, peeled in big patches down to brown-grey masonry, dirt at the bottom, never clean white.',
    'roofing_felt': 'ROOFING FELT: matte dark grey sheets with clear overlaps.',
    'solar_panel': 'SOLAR PANEL: flat dark blue cells in a large simple grid, thin light frame.'}
# К каждой генерации приложены два листа-образца по шесть готовых вещей (решение пользователя 2026-12-08): art/source/tripo/style_boards.py.
REF = ('The two attached pictures are STYLE BOARDS: each shows nine different finished objects (stations, tools, weapons, props) of the same game. They are STYLE REFERENCES ONLY. '
       'The new object must look as if the same artist painted it for the same set: the same old wood, metal, stone and paint, the same muted colours and wear, '
       'soft light, light chamfered edges, thickness of parts and amount of detail. '
       'Do not copy the objects of the boards or their grid layout: draw only the ONE object described below. No black outlines, no flat cartoon fill.')


# Уровни и состояния одной вещи (решение пользователя 2026-12-08): последней, после двух референсов стиля, прикладывается картинка прошлого уровня.
# Решение пользователя 2026-12-08: новый уровень — тот же станок, который стал заметно лучше: не одна добавленная деталь, но и не другой станок.
UP = ('The LAST attached picture is the previous level of this same station. Draw the SAME station after a good upgrade, in the same four views and at the same scale: it became better, it was not replaced by another one. '
      'Keep its layout, its general shape and the parts marked KEPT in their old places, so that it is recognised at once. '
      'Parts marked IMPROVED are the same parts in the same places, made stronger and neater, as described. Parts marked NEW are added, large and clearly visible. '
      'The upgrade must be obvious at a glance. Parts of the last picture that are not in the list are gone.')

# Работники и состояния: меняется только то, что перечислено.
UP_SAME = ('The LAST attached picture is the previous version of this same object. Draw its next version, in the same four views and at the same scale. '
      'Every part of the list below that already exists in the last picture stays exactly the same: shape, place, size, colour. '
      'Parts of the last picture that are not in the list are gone. Parts of the list that are not in the last picture are added, made by the same hands.')

# Верстак до починки рисуем по картинке починенного: UP_SAME велит всё оставить как было и спорит со списком поломок.
BEFORE = ('The LAST attached picture is this same workbench AFTER its repair. Draw it BEFORE the repair: old, abandoned and broken, in the same four views and at the same scale. '
      'Keep the size and place of the bench, the vise, the tool board, the right post and the roof, and the shape of the vise. '
      'Where the list below says old, rusty, broken, tilted or dropped, follow the list, not the picture. Parts of the last picture that are not in the list are gone.')


GROW = ('The LAST attached picture is the same plant at an earlier growth stage. Keep only its leaf type and painting style; '
        'size, number of parts and colours follow the list below.')


def base_of(o):
    """От какой картинки рисуем: явное поле base (null — с нуля) или прошлый уровень у построек и работников."""
    if 'base' in o: return o['base']
    m = re.fullmatch(r'(.+_)([2-9])', o['id'])
    return m[1] + str(int(m[2]) - 1) if m and (o['kind'] == 'building' or o['id'].startswith('worker_')) else None


def wood(t):
    """«Светлое дерево» документов — медовое, как на утверждённой картинке: слово pale давало серые доски."""
    return re.sub(r'\bpale (?=(?:\w+ )?(?:plank|log|wood|timber|board|crossbar|pole|beam|handle|stock))', 'light honey-brown ', t)


# Одинаковые вещи внутри других вещей (решение пользователя 2026-12-08: батарея выглядит одинаково везде, где её видно).
# Объект называет эталон в поле uses; вид списан с готовой картинки эталона. Третьей к генерации прикладывается картинка первого эталона, если нет прошлого уровня.
CANON = {
    'bat_lead': 'STANDARD BATTERY, the same everywhere in this game: upright graphite-black rectangular case, plain sides; light grey-beige flat cover with chamfered edges and the same outline; '
                'exactly two thick short round copper terminals, one at each end of the cover; a dark flat strap handle arching between them unless removed. Width : depth : height without the strap = 23 : 9 : 18.',
    'bat_lithium': 'LITHIUM BATTERY, the same everywhere in this game: smooth rounded block of matte warm-white plastic on a flush graphite base, one narrow pale horizontal charge strip in the middle of the front, no terminals, no handle. Width : depth : height = 21 : 12 : 15.',
    'part_power': 'POWER MODULE, the same everywhere in this game: boxy yellow metal housing with wide chamfers, black diagonal stripes along the bottom of the front, two black arched handles on top, two thick light metal terminals side by side in the middle of the front, one small round pale lens at the upper right.',
    'ammo_cell': 'CELL CASSETTE, the same everywhere in this game: exactly five white cylinder cells side by side in a dark tray with a dark band around their middle, one narrow pale strip along the tray.'}
SAME = ('The LAST attached picture shows one part used in this object: its exact look is fixed. Copy that part from the picture exactly: same shape, colours and details. Everything else follows the list below.')


def materials(o):
    return '\n'.join([MATERIALS[k] for k in o.get('materials', [])] + [CANON[k] for k in o.get('uses', [])])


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
                    'decals', 'base', 'views', 'materials', 'variants', 'conflicts', 'question', 'note', 'faces', 'uses',
                    'function_en', 'layout_en', 'iso_en', 'camera_en', 'fix_ru'}  # последние — для одного вида в изометрии (nano.py)
LIMIT = 4000  # промпт идёт в GPT Image (до 10 000 знаков), но длинные описания путают генератор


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


# Правила ракурсов (2026-12-08): без них генератор рисует на виде сзади второй перед и путает стороны.
TURN = ('View rules, check every cell against them:\n'
        '- It is one rigid object on a turntable. The camera never moves: same height, same distance, no perspective.\n'
        '- BACK is the FRONT mirrored left to right: what is at the left end in FRONT is at the right end in BACK.\n'
        '- In RIGHT SIDE the front of the object points to the LEFT edge of the picture. In LEFT SIDE the front points to the RIGHT edge.\n'
        '- FRONT and BACK have the same width. RIGHT SIDE and LEFT SIDE have the same width, equal to the depth of the object.\n'
        '- Every part keeps its height above the ground, its size and its count in all four views. A part hidden behind another part is simply not visible, it is never moved to be seen.')


def views(o):
    v, z = o.get('views'), o.get('size_m')
    if z and o['kind'] == 'gun': z = [z[1], z[0], z[2]]  # в модели ствол смотрит в −Y, а на листе длина видна на FRONT
    r = (f'\n- Measure the cells: RIGHT SIDE and LEFT SIDE are {z[1] / z[0]:.2f} times as wide as FRONT; '
         + (f'the object is {z[2] / z[0]:.2f} times as tall as FRONT is wide.' if o['kind'] in VIEW else
            f'the real height of the object is {z[2] / z[0]:.2f} times its front width, not counting the top faces that the raised camera also shows.')
         if z and all(z) else '')
    return TURN + r + '\n- A sloped surface slopes the same way in all views: if it goes down to the front, BACK shows only its high rear edge.' + ('\nWhat each view shows:\n' + '\n'.join(f'{n}: {v[k]}' for k, n in (('front', 'FRONT'), ('right', 'RIGHT SIDE'), ('back', 'BACK'), ('left', 'LEFT SIDE'))) if v else '')


# Вещи, которые видно вблизи (решение пользователя 2026-12-08: первая кирка вышла примитивной и мультяшной). Равняться на утверждённый топор.
CLOSE = {'tool', 'melee', 'gun', 'small', 'medfood'}
CLOSE_UP = ('This is a small item seen close up. Paint it as richly as the axe on the second board: believable weight and thickness, varied outline, '
        'visible traces of how each part was made and used, several tones inside every surface, uneven facets and edges. '
        'Any wood is medium warm brown, never pale beige. Any paint is dull and worn. Edges are formed by light and shade only: no dark contour line around the object or its parts. '
        'Not a simple icon, not a toy.')


def close(o, t):
    if o['kind'] not in CLOSE: return t
    for a, b in (('thick pieces in warm honey-brown, light #DAA16D, middle #BB8960, dark #886348', 'medium warm brown, light #B98A60, middle #966B49, dark #5F432F'),
                 ('Colours: light worn brown', 'Colours: worn brown'), ('warm ochre yellow #D9922E with brown shading #9A6224', 'dull old ochre #B5803A with brown shading #7A5226'),
                 ('simplified stylized game asset', 'stylized game asset'), ('Big clean shapes', 'Clear strong shapes'),
                 ('smooth painted faces, a few long darker grain lines', 'uneven hand-painted faces, many long darker grain lines of different width'),
                 ('smooth faces, light worn edges, a few large', 'uneven faces with soft tone changes, light worn edges, a few large')):
        t = t.replace(a, b)
    return t.replace('\n\nThe two attached', f'\n\n{CLOSE_UP}\n\nThe two attached', 1).replace('\n\nThe first two attached', f'\n\n{CLOSE_UP}\n\nThe first two attached', 1)


def prompt_image(o):
    return close(o, 'Turnaround sheet of ONE object for 3D modeling. Square image, highest resolution, 2 x 2 grid of equal cells: '
            'top-left FRONT, top-right RIGHT SIDE (the side on the viewer\'s right in the front view), bottom-left BACK, bottom-right LEFT SIDE. '
            'The same object in every cell: identical parts, shape, colours and wear, same scale; it only turns by 90 degrees. '
            f'{VIEW.get(o["kind"], ISO)} Each view is whole and centered in its cell with empty space around it. '
            'Plain flat light grey background, soft even light, no cast shadow, no ground, no grid lines, no captions. '
            'Sides that are not described stay plain: nothing new appears on the back or on the sides.\n\n'
            + (f'{GROW if o["id"].startswith("crop_") else BEFORE if o["id"] == "workbench_0" else UP if o["kind"] == "building" and re.search(r"_[2-9]$", o["id"]) else UP_SAME}\n\n{REF.replace("The two attached pictures", "The first two attached pictures")}' if base_of(o) else f'{SAME}\n\n{REF.replace("The two attached pictures", "The first two attached pictures")}' if o.get('uses') else REF) +
            f'\n\n{wood(prompt_text(o))}\n{views(o)}\nMaterials:\n{materials(o)}\nNever add: {NEG}.')


def is_stage(o):
    """Состояние уже нарисованной вещи (разобрана, пустая, починена): не уровень станка, не рост растения, не сломанный верстак."""
    b = base_of(o)
    return bool(b) and not o['id'].startswith(('crop_', 'part_')) and o['id'] != 'workbench_0' and not ((o['kind'] == 'building' or o['id'].startswith('worker_')) and re.search(r'_[2-9]$', o['id']))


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
        if set(o.get('materials', [])) - set(MATERIALS): e.append('материала нет в словаре')
        if not o.get('materials'): e.append('нет materials')
        if set(o.get('uses', [])) - set(CANON): e.append('эталона нет в CANON')
        if o['id'] not in CANON and not o.get('uses') and any(re.search(r'(?<!button )batter(y|ies)(?! (slot|socket|rack|case))|lithium cell|power module', p, re.I) for p in o.get('parts', [])):
            e.append('видна батарея или силовой модуль, но нет uses: вид должен совпадать с эталоном')
        if set(o.get('views') or {}) != {'front', 'right', 'back', 'left'}: e.append('нет views')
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
        s += ['', f"Картинка: {'есть' if has_image(o) else 'нужна'}. Референсы стиля: два листа из art/concept/tripo/style." + (f" Последней приложить картинку `{base_of(o) or o['uses'][0]}`." if base_of(o) or o.get('uses') else ''), '', '```text', prompt_image(o), '```']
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
    allo = [(o, b) for b, v in data.items() for o in v if o['status'] == 'ready' and not has_image(o)]
    need = [(o, b) for o, b in allo if not is_stage(o)]
    stages = [(o, b) for o, b in allo if is_stage(o)]
    que = ['# Очередь картинок', '', f'Нужно картинок: {len(need)}. Сверху то, что нужно игре раньше. '
           'Уже сделанные — в [списке](Сделанные%20картинки.md), их не генерировать.', '']
    for pr in ('P0', 'P1', 'P2', '—'):
        x = [(o, b) for o, b in need if o['priority'] == pr]
        if x: que += [f'## {pr} — {len(x)}', ''] + [f"- `{o['id']}` {o['name']} — раздел {b[:2]}" for o, b in x] + ['']
    # Решение пользователя 2026-12-08: состояния уже нарисованной вещи (разобрана, пустая, починена) — повтор; без его слова не генерировать.
    que += [f'## Состояния готовых вещей — {len(stages)}, не генерировать без слова пользователя', '',
            'Та же вещь в другом виде: делать в Blender из готовой модели или по отдельному решению.', '']
    que += [f"- `{o['id']}` {o['name']} — от `{base_of(o)}`" for o, b in stages] + ['']
    open(os.path.join(OUT, 'Очередь картинок.md'), 'w', encoding='utf-8').write('\n'.join(que))
    done = sorted(((o, b) for b, v in data.items() for o in v if has_image(o)), key=lambda x: (x[1], x[0]['id']))
    lst = ['# Сделанные картинки', '', f'Картинок: {len(done)}. Каждая лежит в `art/concept/tripo/ID/concept.png`. '
           'Этих вещей и их состояний заново не генерировать: перерисовка — только по слову пользователя.', '']
    for b in data:
        x = [o for o, bb in done if bb == b]
        if x: lst += [f'## {TITLES.get(b, b)} — {len(x)}', ''] + [f"- `{o['id']}` {o['name']}" for o in x] + ['']
    open(os.path.join(OUT, 'Сделанные картинки.md'), 'w', encoding='utf-8').write('\n'.join(lst))
    q = [(o, b) for b, v in data.items() for o in v if o['status'] == 'needs_decision']
    idx += ['', '## Вопросы к пользователю', ''] + [f"- **{o['name']}** (`{o['id']}`): {o['question']}" for o, b in q]
    open(os.path.join(OUT, '00 Оглавление.md'), 'w', encoding='utf-8').write('\n'.join(idx) + '\n')


main()
