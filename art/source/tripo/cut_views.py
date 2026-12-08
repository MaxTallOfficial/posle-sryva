"""Режет картинку 2 × 2 на четыре вида для tripo_multiview_to_model.
python3 art/source/tripo/cut_views.py КАРТИНКА.png ПАПКА
На картинке: перед | правый бок / зад | левый бок, где «правый» — правый для зрителя.
У Tripo left и right — стороны самого предмета, поэтому правый для зрителя бок уходит в left.png, а левый — в right.png
(проверено по ракурсам станка, которые Tripo нарисовал сам, 2026-12-08)."""
import os, sys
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


def main():
    src, out = sys.argv[1:3]
    im = Image.open(src).convert('RGB'); w, h = im.size; os.makedirs(out, exist_ok=True)
    sm = im.resize((N, N), Image.BILINEAR); bg = sm.getpixel((3, 3))
    m = ImageChops.difference(sm, Image.new('RGB', sm.size, bg)).convert('L').point(lambda v: 255 if v > 22 else 0)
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
        k = w / N; b = tuple(int(v * k) for v in b); cells[n] = im; boxes[n] = b
    bg = im.getpixel((8, 8))
    # Один квадрат на все виды: масштаб у них общий
    side = int(max(max(b[2] - b[0], b[3] - b[1]) for b in boxes.values()) * 1.12)
    for n, c in cells.items():
        b = boxes[n]; q = Image.new('RGB', (side, side), bg); o = c.crop(b)
        q.paste(o, ((side - o.width) // 2, (side - o.height) // 2))
        q.resize((min(side, 2048),) * 2, Image.LANCZOS).save(f'{out}/{n}.png')
        print(n, 'ширина', b[2] - b[0], 'высота', b[3] - b[1], 'точек')
    hs = [boxes[n][3] - boxes[n][1] for n in boxes]
    if max(hs) > 1.12 * min(hs): print('ВНИМАНИЕ: высота видов расходится больше чем на 12 %: масштаб в клетках разный')


main()
