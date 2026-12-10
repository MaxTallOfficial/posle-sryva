"""Точка работника (worker_post): колышек выпрямлен, янтарные стёкла фонарика — свой материал lamp_glass.

Что было не так (2026-12-10, сразу после Tripo и finish.py): сетка цельная, без открытых краёв (внутри колышка —
лишний остров-сердцевина, его не видно, не трогал); но колышек кривой — ось гуляет до ~1 см от оси фонарика
(по записи «one straight upright round stake»); стёкла фонарика — та же сетка и тот же материал, что и жесть:
янтарное «дыхание» фонарика (separate в записи) игре не на что повесить.
Что сделано:
- колышек выпрямлен: по сечениям через 2 см ниже воротника (z < 0,90) центр каждого сечения сдвинут на ось
  фонарика; к воротнику сдвиг плавно сходит на нет (0,80…0,90), фонарик не тронут; низ остаётся плоским срезом;
- грани стёкол (по цвету текстуры Tripo: янтарь, выше 0,95 м) — отдельный материал lamp_glass с той же
  текстурой: игра задаёт ему свечение («дыхание»), атлас не меняется.
Точки (finish.json): lamp — центр фонарика, out_pile — у подножия спереди.
brun.sh worker_post_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
Z0, Z1, ZG = 0.80, 0.90, 0.95

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['worker_post']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
me = body.data; V = np.array([v.co[:] for v in me.vertices])

# --- ось фонарика и центры сечений колышка
lan = V[V[:, 2] > 0.97]; ax = (lan[:, :2].min(0) + lan[:, :2].max(0)) / 2
edges = np.arange(0.0, Z1 + 0.02, 0.02); cen = []
for z0 in edges:
    s = V[(V[:, 2] >= z0) & (V[:, 2] < z0 + 0.02)]
    cen.append((s[:, :2].min(0) + s[:, :2].max(0)) / 2 if len(s) else ax)
cen = np.array(cen); cs = cen.copy()
for i in range(len(cen)): cs[i] = cen[max(i - 1, 0):i + 2].mean(0)     # сглаживание по трём сечениям
print('AXIS', ax.round(4), 'max offset', np.abs(cs - ax).max().round(4))
for v in me.vertices:
    z = v.co.z
    if z >= Z1: continue
    i = min(int(z / 0.02), len(cs) - 1); w = 1.0 if z < Z0 else (Z1 - z) / (Z1 - Z0)
    d = (ax - cs[i]) * w; v.co.x += d[0]; v.co.y += d[1]

# --- стёкла: свой материал по цвету текстуры
tex = [n for n in orig.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage'][0].image
W, Hh = tex.size; px = np.array(tex.pixels[:], dtype=np.float32).reshape(Hh, W, 4)
glass = orig.copy(); glass.name = 'lamp_glass'; me.materials.append(glass)
uv = me.uv_layers.active.data; n = 0
for p in me.polygons:
    if p.center.z < ZG: continue
    u = np.mean([uv[li].uv[:] for li in p.loop_indices], axis=0)
    r, g, b = px[min(int(u[1] % 1 * Hh), Hh - 1), min(int(u[0] % 1 * W), W - 1), :3]
    if r > 0.45 and r - b > 0.35 and 0.18 < g < 0.7 and g < r - 0.12: p.material_index = 1; n += 1
print('GLASS faces', n)
finish(OUT)
