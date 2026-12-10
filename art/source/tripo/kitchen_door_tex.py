"""Текстура столешницы кухни (двери) из снимка сверху без света (door_raw.png — kitchen_snap_door.py, 1 px = 1 мм, x = 0,45 + px/1000, y = 0,6 − py/1000).
python3 art/source/tripo/kitchen_door_tex.py door_raw.png ВЫХОД.png
Задняя половина старой столешницы загнута и порвана, поэтому дверь собрана из чистой передней:
спереди назад — нижняя перекладина с почтовой щелью, филёнки, они же зеркально (длинные филёнки двери),
верхняя перекладина — нижняя без щели, зеркально. Ширина — x 0,55…1,89, длина — y −1,10…0,48 (1340 × 1580)."""
import sys
from PIL import Image, ImageOps
raw = Image.open(sys.argv[1]).convert('RGB')
X0, X1 = 100, 1440
rail = raw.crop((X0, 1395, X1, 1700))                      # с щелью, 305
panel = raw.crop((X0, 1010, X1, 1395)).resize((X1 - X0, 495))   # без тени у дыры, вытянуто вдоль волокон
plain = rail.copy()
fill = rail.crop((310 - X0, 0, 505 - X0, rail.height)).resize((1035 - 510, rail.height))
plain.paste(fill, (510 - X0, 0))
top = ImageOps.flip(plain.crop((0, 20, plain.width, plain.height)))   # 285
out = Image.new('RGB', (X1 - X0, 1580))
out.paste(top, (0, 0)); out.paste(ImageOps.flip(panel), (0, 285)); out.paste(panel, (0, 780)); out.paste(rail, (0, 1275))
# чёрные щели между кусками — залить соседним деревом
from PIL import ImageFilter
for _ in range(12):
    m = out.convert('L').point(lambda v: 255 if v < 40 else 0)
    if not m.getbbox(): break
    out.paste(out.filter(ImageFilter.MaxFilter(5)), (0, 0), m)
out = out.resize((868, 1024), Image.LANCZOS)   # 1 м ≈ 650 px, как у остальной модели
out.save(sys.argv[2]); print('door tex', out.size)
# дерево полки: левая доска двери (волокна вдоль), темнее и краснее — как стойки и доски полки
import os
pw = out.crop((9, 0, 61, out.height)).point(lambda v: v)
r, g, b = pw.split(); pw = Image.merge('RGB', (r.point(lambda v: int(v * 0.56)), g.point(lambda v: int(v * 0.49)), b.point(lambda v: int(v * 0.44))))
pw.save(os.path.join(os.path.dirname(sys.argv[2]), 'post_wood.png')); print('post wood', pw.size)
