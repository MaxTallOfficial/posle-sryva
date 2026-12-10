"""Дрон Надзирателя (warden_drone): светящиеся части — отдельным материалом WardenLight (стекло прожектора и полоса).

Что было не так (2026-12-11, после Tripo и finish.py; перёд = −Y):
- сетка цельная (одна замкнутая оболочка; дыр, просвета, пропавших частей нет), медное кольцо по краю днища есть;
- свет глаза (прожектор) и полоса по записи меняют цвет по тому, кто управляет машиной («Стиль» 4.4: цвет задаёт
  игра), а были в общем материале — игре нечего подсветить;
- высота 0,229 против 0,18 при диаметре 0,5 (купол выше) — по картинке, не тянул; глубина 0,548 — прожектор выступает.
Что сделано:
- грани стекла прожектора (круг r 0,04 у центра прожектора, впереди) и светлой полосы по краю диска (пояс z 0,092–0,110,
  края полосы прорезаны плоскостями, у прожектора полоса обрывается) переведены в материал WardenLight — та же текстура, игра меняет цвет и свечение;
- точка Searchlight — центр стекла (направление луча −Y).
brun.sh finish.py warden_drone → brun.sh warden_drone_fix.py IN.glb OUT.glb → brun.sh decimate.py OUT.glb OUT.glb 2000
"""
import bpy, bmesh, sys, os, math
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from split_kit import load, empty, set_body, cut
from worker_kit import tex_sampler
from fix_kit import finish

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, bm = load(SRC, 'warden_drone'); mat = body.data.materials[0]
col = tex_sampler(mat, bm)
lum = lambda c: 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]
FY = min(v.co.y for v in bm.verts)
# центр прожектора: вершины передней выпуклости
F = [v.co for v in bm.verts if v.co.y < FY + 0.03]
SC = Vector(((min(p.x for p in F) + max(p.x for p in F)) / 2, FY + 0.03, (min(p.z for p in F) + max(p.z for p in F)) / 2))
print('SEARCH', [round(x, 3) for x in SC], 'FY', round(FY, 3))
glass, strip = [], []
ZS0, ZS1 = 0.092, 0.110                               # пояс полосы (ниже — тёмная лента, выше — край белой крышки)
for z in (ZS0, ZS1):                                  # ровные края полосы: рез по краю диска
    cut(bm, (0, 0, z), (0, 0, 1), lambda c: math.hypot(c.x, c.y) > 0.17 and abs(c.z - z) < 0.04)
bm.faces.ensure_lookup_table()
for f in bm.faces:
    c = f.calc_center_median(); L = lum(col(f)); r = math.hypot(c.x, c.y)
    if c.y < SC.y - 0.005 and all(math.hypot(v.co.x - SC.x, v.co.z - SC.z) < 0.047 for v in f.verts): glass.append(f)
    elif ZS0 < c.z < ZS1 and r > 0.2 and abs(f.normal.z) < 0.6 and not (abs(c.x - SC.x) < 0.075 and c.y < -0.2): strip.append(f)
print('GLASS', len(glass), 'STRIP', len(strip), 'zrange', round(min(f.calc_center_median().z for f in strip), 3), round(max(f.calc_center_median().z for f in strip), 3))
light = mat.copy(); light.name = 'WardenLight'; body.data.materials.append(light)
for f in glass + strip: f.material_index = 1
GC = sum((f.calc_center_median() for f in glass), Vector()) / max(1, len(glass))
set_body(body, bm)
empty('Searchlight', root, GC)
print('POINT Searchlight', [round(x, 3) for x in GC])
finish(OUT)
