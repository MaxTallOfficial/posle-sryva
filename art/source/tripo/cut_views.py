"""Режет картинку 2 × 2 на четыре вида для tripo_multiview_to_model.
python3 art/source/tripo/cut_views.py КАРТИНКА.png ПАПКА [--order front,left,back,right]
  --order — имена Tripo для клеток: верх-лево, верх-право, низ-лево, низ-право (по умолчанию как ниже).
  Лист «перед | зад / бок справа для зрителя | бок слева» — --order front,back,left,right.
python3 art/source/tripo/cut_views.py --kind КАРТИНКА.png ...  — печатает «4» (лист 2 × 2) или «1» (один вид, изометрия);
  маршрут в Tripo по этому числу — ПРАВИЛА.md, раздел «Очередь с сайта».
На картинке: перед | правый бок / зад | левый бок, где «правый» — правый для зрителя.
У Tripo left и right — стороны самого предмета, поэтому правый для зрителя бок уходит в left.png, а левый — в right.png
(проверено по ракурсам станка, которые Tripo нарисовал сам, 2026-12-08)."""
import os, sys
import numpy as np
from PIL import Image, ImageChops

CELLS = {'front': (0, 0), 'left': (1, 0), 'back': (0, 1), 'right': (1, 1)}
N = 1024


def gap(line, n):
    """Самая широкая пустая полоса рядом с серединой: виды не обязаны стоять ровно в половинах картинки."""
    best, start = None, None
    for i in range(int(n * .3), int(n * .7) + 1):
        if not line[i]:
            start = i if start is None else start
            if best is None or i - start > best[1] - best[0]: best = (start, i)
        else: start = None
    return best and (best[0] + best[1]) // 2


def thin(idx, most=6):
    """Разделитель — тонкая линия (до 6 строк из 1024). Широкая полоса — это предметы: полы двух соседних видов
    вместе закрывают почти всю ширину листа (камнерезка 2, 2026-12-09), их фоном не закрашивать."""
    out, run = [], []
    for i in list(idx) + [None]:
        if run and (i is None or i != run[-1] + 1):
            if len(run) <= most: out += run
            run = []
        if i is not None: run.append(i)
    return np.array(out, dtype=int)


def mask(im):
    """Что не фон, на уменьшенной до N копии. Линии-разделители через всю картинку (как у part_control_1) считаются фоном."""
    sm = im.resize((N, N), Image.BILINEAR); bg = sm.getpixel((3, 3))
    m = np.array(ImageChops.difference(sm, Image.new('RGB', sm.size, bg)).convert('L')) > 22
    rows, cols = thin(np.where(m.mean(axis=1) > .9)[0]), thin(np.where(m.mean(axis=0) > .9)[0])
    m[rows, :] = False; m[:, cols] = False
    mask.lines = rows, cols
    return Image.fromarray((m * 255).astype(np.uint8))


def views(src):
    """4 — лист 2 × 2 (пустая полоса между рядами и между видами в каждом ряду), иначе 1 — один вид."""
    m = mask(Image.open(src).convert('RGB'))
    y = gap([m.crop((0, i, N, i + 1)).getbbox() is not None for i in range(N)], N)
    if not y: return 1
    for r in ((0, y), (y, N)):
        if not gap([m.crop((x, r[0], x + 1, r[1])).getbbox() is not None for x in range(N)], N): return 1
    return 4


def main():
    if sys.argv[1] == '--kind':
        for p in sys.argv[2:]: print(views(p), p)
        return
    src, out = sys.argv[1:3]
    if '--order' in sys.argv:
        names = sys.argv[sys.argv.index('--order') + 1].split(',')
        assert sorted(names) == ['back', 'front', 'left', 'right'], names
        CELLS.clear(); CELLS.update(zip(names, [(0, 0), (1, 0), (0, 1), (1, 1)]))
    im = Image.open(src).convert('RGB'); w, h = im.size; os.makedirs(out, exist_ok=True)
    m = mask(im)
    cols = lambda box: [c.getbbox() is not None for c in (m.crop((x, box[0], x + 1, box[1])) for x in range(N))]
    y = gap([m.crop((0, i, N, i + 1)).getbbox() is not None for i in range(N)], N)
    if not y: sys.exit('нет пустой полосы между верхним и нижним рядом: виды налезают друг на друга')
    cells, boxes = {}, {}
    for n, (cx, cy) in CELLS.items():
        r = (0, y) if cy == 0 else (y, N); x = gap(cols(r), N)
        if not x: sys.exit(f'нет пустой полосы между видами в ряду {cy + 1}')
        q = (0, r[0], x, r[1]) if cx == 0 else (x, r[0], N, r[1]); b = m.crop(q).getbbox()
        if not b: sys.exit(f'пустая клетка {n}')
        b = (q[0] + b[0] - 2, q[1] + b[1] - 2, q[0] + b[2] + 2, q[1] + b[3] + 2)
        if min(b[0], b[1], N - b[2], N - b[3]) < 1: print(f'ВНИМАНИЕ: {n} касается края картинки, вид мог обрезаться')
        kx, ky = w / N, h / N; b = (int(b[0] * kx), int(b[1] * ky), int(b[2] * kx), int(b[3] * ky)); cells[n] = im; boxes[n] = b
    bg = im.getpixel((8, 8))
    # Разделители закрашиваем фоном, чтобы куски линий не попали в вид
    from PIL import ImageDraw
    d, kx, ky = ImageDraw.Draw(im), w / N, h / N
    for i in mask.lines[0]: d.rectangle((0, int((i - 1) * ky), w, int((i + 2) * ky)), fill=bg)
    for i in mask.lines[1]: d.rectangle((int((i - 1) * kx), 0, int((i + 2) * kx), h), fill=bg)
    # Один квадрат на все виды: масштаб у них общий
    side = int(max(max(b[2] - b[0], b[3] - b[1]) for b in boxes.values()) * 1.12)
    for n, c in cells.items():
        b = boxes[n]; q = Image.new('RGB', (side, side), bg); o = c.crop(b)
        q.paste(o, ((side - o.width) // 2, (side - o.height) // 2))
        q.resize((min(side, 2048),) * 2, Image.LANCZOS).save(f'{out}/{n}.png')
        print(n, 'ширина', b[2] - b[0], 'высота', b[3] - b[1], 'точек')
    hs = [boxes[n][3] - boxes[n][1] for n in boxes]
    if max(hs) > 1.12 * min(hs): print('ВНИМАНИЕ: высота видов расходится больше чем на 12 %: масштаб в клетках разный')


if __name__ == '__main__':
    main()
