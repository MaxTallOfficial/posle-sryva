"""Файлы «что осталось нарисовать» по разделам — для генерации вручную (Gemini и др.).
python3 -I art/source/tripo/remaining.py   (после build_docs.py)

Берёт шесть документов «Промпты моделей» и оставляет только вещи, которые можно генерировать и у которых ещё нет
картинки art/concept/tripo/ID/concept.png. Состояния уже нарисованных вещей идут отдельным разделом в конце файла."""
import os, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
DOCS = os.path.join(ROOT, 'design', 'Промпты моделей')
OUT = os.path.join(DOCS, 'Осталось')
PR = ('P0', 'P1', 'P2', '—')
# Картинка есть, но не годится (проверка 2026-12-08): рисовать заново.
REDO = {'mower_wreck': 'почти не отличается от целой косилки `mower`: нужен явный остов — тот же набор частей, но мёртвый: грязно-жёлтый пластик со сколами, кожух мотора выцвел и перекошен, две тёмные дыры в деке, голова поникла на 25°, антенна согнута, диск ржавый (мотор, мешок и четыре колеса на месте)',
        'part_control_1': 'мультяшная: ярко-зелёная, чёрная обводка, провода не сходятся',
        'concrete_block_s2': 'слишком близко к первой стадии: прутья торчали прямо, бетон в полную высоту; нужна только левая половина бетона ниже, верх обкрошен ступенями, четыре прута изогнуты до земли, три хомута-петли на оголённой части'}


def items(text):
    for blk in re.split(r'(?m)^(?=### `)', text):
        m = re.match(r'### `(\w+)` — (.+)', blk)
        if not m: continue
        head = re.search(r'\*\*(P\d|—)\*\* · ([^·\n]+)', blk)
        p = re.search(r'```text\n(.*?)\n```', blk, re.S)
        base = re.search(r'Последней приложить картинку `(\w+)`', blk)
        desc = blk.split('\n\n')[2] if blk.count('\n\n') > 2 else ''
        yield dict(id=m[1], name=m[2].strip(), pr=head[1] if head else '—', status=head[2].strip() if head else '',
                   prompt=p[1] if p else None, base=base[1] if base else None, desc=desc.strip())


OLD = {f[:-4] for f in os.listdir(os.path.join(ROOT, 'art', 'export')) if f.endswith('.glb')}


def has(i): return os.path.exists(os.path.join(ROOT, 'art', 'concept', 'tripo', i, 'concept.png'))


_Q = open(os.path.join(DOCS, 'Очередь картинок.md'), encoding='utf-8').read()
STAGES = set(re.findall(r'^- `(\w+)`', _Q.split('## Состояния')[1], re.M)) if '## Состояния' in _Q else set()


def is_stage(o):
    """Состояние уже нарисованной вещи — как решил build_docs.is_stage (раздел «Состояния» в очереди)."""
    return o['id'] in STAGES


os.makedirs(OUT, exist_ok=True)
summary = []
for fn in sorted(f for f in os.listdir(DOCS) if re.match(r'0[1-6] .+\.md$', f)):
    title = fn[3:-3]
    allo = list(items(open(os.path.join(DOCS, fn), encoding='utf-8').read()))
    ready = [o for o in allo if o['status'] == 'можно генерировать']
    done = [o for o in allo if has(o['id'])]
    left = [o for o in ready if not has(o['id']) and o['prompt']]
    redo = [o for o in allo if o['id'] in REDO and o['prompt']]
    main = [o for o in left if not is_stage(o) and o['id'] not in OLD]
    old = [o for o in left if not is_stage(o) and o['id'] in OLD]
    stages = [o for o in left if is_stage(o)]
    other = [o for o in allo if o['status'] != 'можно генерировать' and not has(o['id'])]
    summary.append((fn[:2], title, len(allo), len(done), len(old), len(main), len(stages), len(other)))
    s = [f'# Осталось: {title}', '',
         f'Всего записей {len(allo)}, картинки уже есть у {len(done)}. Здесь {len(main)} вещей к генерации; ещё {len(old)} уже сделаны раньше в Blender и {len(stages)} состояний — отдельными разделами в конце. '
         'Сделанные вещи сюда не попадают: их список — `design/Промпты моделей/Сделанные картинки.md`.', '',
         'К каждому промпту приложить две картинки-образца: `art/concept/tripo/style/board_buildings.png` и `board_props.png` (первая и вторая). '
         'Где написано «третьей приложить» — ещё и эту картинку, последней. Формат 1:1, одна картинка за раз.', '',
         'Название файла: у каждой вещи есть строка «Сохранить как» — папка называется ровно как ID в заголовке (латиницей, с подчёркиваниями), файл всегда `concept.png`. '
         'Скрипт не смотрит, что нарисовано: вещь считается сделанной, если файл лежит в папке с её ID.', '']
    n = 0
    if redo:
        s += [f'## Переделать — {len(redo)}', '', 'Картинка есть, но не годится. Новую положить на место старой.', '']
        for o in redo:
            n += 1
            s += [f"### {n}. `{o['id']}` — {o['name']}", '', f"Что не так: {REDO[o['id']]}.", '', f"Сохранить как (заменить старую): `art/concept/tripo/{o['id']}/concept.png`", '']
            if o['base']: s += [f"Третьей приложить: `art/concept/tripo/{o['base']}/concept.png`", '']
            s += ['```text', o['prompt'], '```', '']
    for pr in PR:
        x = [o for o in main if o['pr'] == pr]
        if not x: continue
        s += [f"## {pr if pr != '—' else 'Без приоритета'} — {len(x)}", '']
        for o in x:
            n += 1
            s += [f"### {n}. `{o['id']}` — {o['name']}", '', o['desc'], '', f"Сохранить как: `art/concept/tripo/{o['id']}/concept.png`", '']
            if o['base']:
                s += [f"Третьей приложить: `art/concept/tripo/{o['base']}/concept.png`" + ('' if has(o['base']) else ' (её ещё нет: сначала нарисовать эту вещь)'), '']
            s += ['```text', o['prompt'], '```', '']
    if old:
        s += [f'## Уже сделаны раньше в Blender — {len(old)}', '',
              'У этих вещей есть готовая модель `art/export/ID.glb` (старая, сделана скриптами в Blender). Картинки нет. '
              'Генерировать, только если старую модель решено заменить.', '']
        for o in old:
            n += 1
            s += [f"### {n}. `{o['id']}` — {o['name']}", '', o['desc'], '', f"Старая модель: `art/export/{o['id']}.glb`", '',
                  f"Сохранить как: `art/concept/tripo/{o['id']}/concept.png`", '']
            if o['base']: s += [f"Третьей приложить: `art/concept/tripo/{o['base']}/concept.png`", '']
            s += ['```text', o['prompt'], '```', '']
    if stages:
        s += [f'## Состояния уже нарисованных вещей — {len(stages)}', '',
              'Та же вещь в другом виде (разобрана, пустая, починена). Генерировать, только если решено, что нужна отдельная картинка; иначе — в Blender из готовой модели.', '']
        for o in stages:
            n += 1
            s += [f"### {n}. `{o['id']}` — {o['name']}", '', o['desc'], '', f"Сохранить как: `art/concept/tripo/{o['id']}/concept.png`", '',
                  f"Третьей приложить: `art/concept/tripo/{o['base']}/concept.png`" + ('' if has(o['base']) else ' (её ещё нет)'), '',
                  '```text', o['prompt'], '```', '']
    if other:
        s += [f'## Пока не генерировать — {len(other)}', '', 'Нужно решение, ждут героя или делаются не в Tripo:', '']
        s += [f"- `{o['id']}` {o['name']} — {o['status']}" for o in other] + ['']
    open(os.path.join(OUT, fn), 'w', encoding='utf-8').write('\n'.join(s))

t = ['| Раздел | Всего | Картинка есть | Старая модель Blender, картинки нет | К генерации | Состояния | Пока не генерировать |', '|---|---|---|---|---|---|---|']
t += [f'| [{n} {ti}]({(n + " " + ti).replace(" ", "%20")}.md) | {a} | {d} | {ol} | {m} | {st} | {o} |' for n, ti, a, d, ol, m, st, o in summary]
head = open(os.path.join(OUT, '00 Сводка.md'), encoding='utf-8').read().split('<!-- таблица -->')
open(os.path.join(OUT, '00 Сводка.md'), 'w', encoding='utf-8').write(head[0] + '<!-- таблица -->\n' + '\n'.join(t) + '\n<!-- таблица -->' + head[2])
print('\n'.join(t))
