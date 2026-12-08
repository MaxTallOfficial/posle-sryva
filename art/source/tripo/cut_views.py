"""Режет картинку 2 × 2 на четыре вида для tripo_multiview_to_model.
python3 art/source/tripo/cut_views.py КАРТИНКА.png ПАПКА
На картинке: перед | правый бок / зад | левый бок, где «правый» — правый для зрителя.
У Tripo left и right — стороны самого предмета, поэтому правый для зрителя бок уходит в left.png, а левый — в right.png
(проверено по ракурсам станка, которые Tripo нарисовал сам, 2026-12-08)."""
import os, sys
from PIL import Image, ImageChops

CELLS = {'front': (0, 0), 'left': (1, 0), 'back': (0, 1), 'right': (1, 1)}


def box(im, bg):
    d = ImageChops.difference(im, Image.new('RGB', im.size, bg)).convert('L').point(lambda v: 255 if v > 22 else 0)
    return d.getbbox()


def main():
    src, out = sys.argv[1:3]
    im = Image.open(src).convert('RGB'); w, h = im.size; os.makedirs(out, exist_ok=True)
    bg = im.getpixel((4, 4)); cells, boxes = {}, {}
    for n, (x, y) in CELLS.items():
        c = im.crop((x * w // 2, y * h // 2, (x + 1) * w // 2, (y + 1) * h // 2)); b = box(c, bg)
        if not b: sys.exit(f'пустая клетка {n}')
        if min(b[0], b[1], c.width - b[2], c.height - b[3]) < 3: print(f'ВНИМАНИЕ: {n} касается края клетки, вид мог обрезаться')
        cells[n], boxes[n] = c, b
    # Один квадрат на все виды: масштаб у них общий
    side = int(max(max(b[2] - b[0], b[3] - b[1]) for b in boxes.values()) * 1.12)
    for n, c in cells.items():
        b = boxes[n]; q = Image.new('RGB', (side, side), bg); o = c.crop(b)
        q.paste(o, ((side - o.width) // 2, (side - o.height) // 2))
        q.resize((1024, 1024), Image.LANCZOS).save(f'{out}/{n}.png')
        print(n, 'ширина', b[2] - b[0], 'высота', b[3] - b[1], 'точек')
    hs = [boxes[n][3] - boxes[n][1] for n in boxes]
    if max(hs) > 1.12 * min(hs): print('ВНИМАНИЕ: высота видов расходится больше чем на 12 %: масштаб в клетках разный')


main()
