"""Кухня: текстуры нового стола и кастрюль с картинки concept.png (замечание пользователя 2026-12-10:
«Кострюли без текстур. Стол другого оттенка и недоделан»).
python3 art/source/tripo/kitchen_table_tex.py   → art/concept/tripo/kitchen/table_door.png, table_leg.png, table_edge.png, pot_enamel.png

- table_door.png — столешница-дверь: door_top.png (kitchen_door_tex.py) без мятой верхней перекладины и тёмного угла:
  стойки — их чистая середина во всю длину, верхняя перекладина — нижняя без щели, зеркально; цвет подогнан
  (среднее и разброс по каналам) к столешнице на картинке — тёплое тёмно-коричневое дерево, как ножки.
- table_leg.png — передняя ножка с картинки (две доски, волокна вдоль); идёт на ножки, царгу и длинные торцы столешницы.
- table_edge.png — передний торец столешницы с картинки (с табличкой).
- pot_enamel.png — атлас эмалевой кастрюли 512×1024: верх — стенка (снизу сколы до чёрного, сверху сколотый бортик),
  зеркально по ширине для шва; середина — крышка; низ — тёмный металл (ручка крышки, ушки, дно).
"""
import os
from PIL import Image, ImageOps, ImageStat, ImageFilter
D = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'concept', 'tripo', 'kitchen')
C = Image.open(os.path.join(D, 'concept.png')).convert('RGB')

def match(img, ref):
    si, sr = ImageStat.Stat(img), ImageStat.Stat(ref)
    ch = [c.point(lambda v, i=i: max(0, min(255, int((v - si.mean[i]) / max(si.stddev[i], 1) * sr.stddev[i] * 0.9 + sr.mean[i]))))
          for i, c in enumerate(img.split())]
    return Image.merge('RGB', ch)

# --- дверь
d = Image.open(os.path.join(D, 'door_top.png')).convert('RGB')          # 868×1024
W, H = 868, 1024
out = Image.new('RGB', (W, 994))
out.paste(d.crop((0, 200, 130, 830)).resize((130, 994)), (0, 0))           # левая стойка
out.paste(d.crop((738, 200, 868, 830)).resize((130, 994)), (738, 0))       # правая стойка
rail = d.crop((130, 832, 738, 1004))                                       # нижняя перекладина со щелью, 608×172
plain = rail.crop((8, 0, 138, 172)).resize((608, 172), Image.LANCZOS)   # чистый кусок без щели, волокна поперёк — растянут вдоль
out.paste(ImageOps.flip(plain), (130, 0))                                  # верхняя — без щели, зеркально
out.paste(d.crop((130, 186, 738, 830)).resize((608, 650)), (130, 172))     # филёнки
out.paste(rail, (130, 822))
out = out.resize((W, H), Image.LANCZOS)
ref_top = C.crop((1530, 960, 1740, 1280))                                  # столешница на картинке (без кастрюль)
out = match(out, ref_top)
from PIL import ImageDraw
dr = ImageDraw.Draw(out)
for i in range(6):                                                          # ровная тёмная кромка по краю
    dr.rectangle((i, i, W - 1 - i, H - 1 - i), outline=tuple(int(c * (0.55 + i * 0.07)) for c in ImageStat.Stat(out).mean))
out.save(os.path.join(D, 'table_door.png'))
# --- ножка, торец
leg = C.crop((1588, 1450, 1688, 1925)).resize((128, 512), Image.LANCZOS)
leg.save(os.path.join(D, 'table_leg.png'))
C.crop((1660, 1352, 2172, 1425)).resize((1024, 146), Image.LANCZOS).save(os.path.join(D, 'table_edge.png'))
# --- кастрюля
body = C.crop((1795, 1027, 1990, 1152)).resize((256, 440), Image.LANCZOS)  # стенка без бортика, внизу сколы
rimc = C.crop((1845, 1001, 1935, 1018)).resize((128, 72), Image.LANCZOS)   # середина бортика (прямой кусок)
strip = Image.new('RGB', (512, 512))
strip.paste(body, (0, 72)); strip.paste(ImageOps.mirror(body), (256, 72))
for x in range(0, 512, 128): strip.paste(rimc if (x // 128) % 2 == 0 else ImageOps.mirror(rimc), (x, 0))
lid = C.crop((1860, 963, 1945, 984)).resize((256, 256), Image.LANCZOS)
lid = Image.merge('RGB', [c.filter(ImageFilter.GaussianBlur(3)) for c in lid.split()])
lidrow = Image.new('RGB', (512, 256)); lidrow.paste(lid, (0, 0)); lidrow.paste(ImageOps.mirror(lid), (256, 0))
dark = rimc.resize((512, 256), Image.LANCZOS).point(lambda v: int(v * 0.42))   # бортик, притемнённый до чёрного металла
atl = Image.new('RGB', (512, 1024)); atl.paste(strip, (0, 0)); atl.paste(lidrow, (0, 512)); atl.paste(dark, (0, 768))
atl.save(os.path.join(D, 'pot_enamel.png'))
print('ok')
