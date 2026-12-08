"""Листы-образцы стиля: два листа по девять готовых вещей (3×3), прикладываются к каждой генерации картинки.
python3 art/source/tripo/style_boards.py   (картинки должны лежать на диске, не ярлыками)"""
import os, subprocess, sys, tempfile
from PIL import Image, ImageChops

T = 'art/concept/tripo/'
SINGLE = ('assembly_rig_1', 'tool_axe_1')   # на этих картинках один вид, а не четыре
BOARDS = {'board_buildings': ['assembly_rig_1', 'workbench_1', 'workbench_2', 'forge', 'smelter_1', 'kitchen', 'sawmill_1', 'stonecutter_1', 'storage'],
          'board_props': ['tool_axe_1', 'tool_pick_1', 'gun_zip_revolver', 'bat_lead', 'campfire', 'bed', 'fence_old_a', 'scrap_car', 'stump_pine']}
W = 600


def view(n):
    src = f'{T}{n}/concept.png'
    if n in SINGLE: im = Image.open(src).convert('RGB')
    else:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run([sys.executable, 'art/source/tripo/cut_views.py', src, d], check=True, stdout=subprocess.DEVNULL)
            im = Image.open(d + '/front.png').convert('RGB')
    bg = im.getpixel((4, 4))
    b = ImageChops.difference(im, Image.new('RGB', im.size, bg)).convert('L').point(lambda v: 255 if v > 26 else 0).getbbox()
    return im.crop(b), bg


os.makedirs(T + 'style', exist_ok=True)
for name, ids in BOARDS.items():
    o = Image.new('RGB', (3 * W, 3 * W), (203, 203, 203))
    for i, n in enumerate(ids):
        im, bg = view(n); k = min((W - 70) / im.width, (W - 70) / im.height)
        im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
        m = ImageChops.difference(im, Image.new('RGB', im.size, bg)).convert('L').point(lambda v: min(255, max(0, (v - 6) * 14)))
        o.paste(im, (i % 3 * W + (W - im.width) // 2, i // 3 * W + (W - im.height) // 2), m)
    o.save(f'{T}style/{name}.png'); print(name, o.size)
