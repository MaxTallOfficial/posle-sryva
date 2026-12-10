"""Текстуры торца печи кухни из снимков печи без света (kitchen_snap_stove.py: фасад x = −2,0 + px/1000, z = 1,6 − py/1000;
сверху y = 0,8 − py/1000). python3 art/source/tripo/kitchen_stove_tex.py ФАСАД.png СВЕРХУ.png ПАПКА
stove_front.png — кладка x −1,10…−0,35, z 0,12…1,41 (накладка на рваный правый край фасада, ряды на тех же высотах);
stove_side.png — кладка x −1,95…−0,56 (торец, 1,39 м — как глубина печи); cooktop_end.png — гладкая кромка чугунной плиты."""
import sys, os
from PIL import Image
fr = Image.open(sys.argv[1]).convert('RGB'); tp = Image.open(sys.argv[2]).convert('RGB'); out = sys.argv[3]
px = lambda x: int(round((x + 2.0) * 1000)); pz = lambda z: int(round((1.6 - z) * 1000))
from PIL import ImageFilter
def clean(im):  # чёрные щели — соседним кирпичом
    for _ in range(8):
        m = im.convert('L').point(lambda v: 255 if v < 30 else 0)
        if not m.getbbox(): break
        im.paste(im.filter(ImageFilter.MaxFilter(5)), (0, 0), m)
    return im
Z0, Z1 = 0.12, 1.41   # ниже — тень у земли, выше — свес чугунной плиты
clean(fr.crop((px(-1.10), pz(Z1), px(-0.35), pz(Z0)))).resize((375, 645)).save(os.path.join(out, 'stove_front.png'))
clean(fr.crop((px(-1.95), pz(Z1), px(-0.56), pz(Z0)))).resize((695, 645)).save(os.path.join(out, 'stove_side.png'))
tp.crop((600, 1380, 1300, 1470)).save(os.path.join(out, 'cooktop_end.png'))
print('stove tex ok')
