"""Удочка tool_rod_1: жердь заново круглой, катушка-банка из генерации в размер записи — узел reel на гвозде.

Что было не так (2026-12-10, сразу после Tripo и finish.py):
- жердь Tripo — плоская доска: спереди тонкая, сбоку 12 см шириной и почти без сужения (из одной картинки спереди
  генератор не угадал толщину), из двух слипшихся островов; гвоздь слит с жердью;
- банка в 2,3 раза больше записи (≈0,2 м поперёк, по записи 9 см) — так нарисовано на картинке;
- катушка не отдельный узел — крутить нечем.
Что сделано (как и предлагает note записи: «взять из генерации низ с катушкой, а жердь вытянуть в Blender»):
- генерация снята целиком: жердь — доска, банка рваная (обода и нить в разных островах, слиплись с жердью);
- жердь заново: круглая, 2,2 м, Ø5 см у комля → Ø1,5 см на вершинке, ровное сужение, лёгкая природная кривизна
  (до 6 мм), 12 граней по кругу; торцы закрыты; кора — вырезка жерди из concept.png вдоль (атлас tool_rod_1_tex.png);
- банка заново по записи: Ø9,2 см, длина 7,5 см, ось по X, два обода, шесть толстых витков нити посередине;
  центр на 37 см над комлем, в 1 см от жерди справа; текстуры — вырезки банки, обода и нити из concept.png;
- гвоздь заново: стержень Ø6 мм из жерди через центр банки вправо, шляпка Ø18 мм на правом торце банки;
- узел reel (банка с нитью) — начало на оси гвоздя в центре банки, крутится вокруг своей X.
Точки (от grip_r): grip_r — жердь у катушки (0,30 м над комлем), grip_l — 0,55 м, tip — вершинка, stow — середина;
rod_1…rod_4 — пустышки на оси жерди через каждые 0,44 м (места костей гибкого удилища; кожа и кости — в игре/риге).
brun.sh tool_rod_1_fix.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, os, math, random
from mathutils import Vector, Matrix
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fix_kit import *

a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
TEX = H + '/tool_rod_1_tex.png'
L, R0, R1 = 2.2, 0.025, 0.0075                    # длина, радиус у комля и на вершинке
ZC, GAP, CD, CL = 0.37, 0.01, 0.092, 0.075        # центр банки, зазор, диаметр и длина банки
rad = lambda z: R0 + (R1 - R0) * z / L
random.seed(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
R = build_atlas('tool_rod_1', (256, 1024), {
    'bark': ((0, 0, 128, 1024), (583, 150, 595, 950), 1.0),
    'end': ((128, 0, 256, 128), (583, 600, 595, 640), 0.7),
    'nail': ((128, 128, 256, 256), (733, 1022, 750, 1032), 1.0),
    'can': ((128, 256, 256, 512), (627, 983, 647, 1073), 1.0),
    'rim': ((128, 512, 256, 640), (720, 983, 733, 1073), 1.0),
    'rope': ((128, 640, 256, 896), (655, 990, 695, 1070), 1.0),
}, TEX)

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=SRC)
root = bpy.data.objects['tool_rod_1']; body = bpy.data.objects['Body']; orig = body.data.materials[0]
for o in list(bpy.data.objects):
    if o.type == 'EMPTY' and o is not root: bpy.data.objects.remove(o)
parts = tex_mat('rod_parts', TEX, 0.8, 0.0)

# --- банка заново (Tripo: банка рваная, обода и нить — в разных слипшихся островах с жердью)
CC = Vector((rad(ZC) + GAP + CL / 2, 0.0, ZC)); RC = CD / 2 - 0.002
rb = bmesh.new(); rb.loops.layers.uv.new('UVMap')
xa, xb = CC.x - CL / 2, CC.x + CL / 2
s_, c_, Lc, rg = cyl(rb, (xa, 0, ZC), (xb, 0, ZC), RC, 20); wire_uv_tube(rb, s_, rg, Lc, R, 'can')
uv_fn(rb, c_, R, 'can', lambda co, f: (0.5 + (co.y) / (2 * RC), 0.5 - (co.z - ZC) / (2 * RC)))
for x0 in (xa - 0.001, xb - 0.006):                                          # обода
    s_, c_, Lc, rg = cyl(rb, (x0, 0, ZC), (x0 + 0.007, 0, ZC), RC + 0.0025, 20); wire_uv_tube(rb, s_ + c_, rg, Lc, R, 'rim')
lay = rb.loops.layers.uv.active
for k in range(6):                                                           # шесть толстых витков нити (торы)
    x = CC.x - 0.0175 + 0.007 * k; rr = 0.0036; RM = RC + rr * 0.6; NS, NK = 16, 6
    V = [[rb.verts.new((x + rr * math.sin(2 * math.pi * q / NK) + 0.0008 * math.sin(2 * math.pi * j / NS),
                        (RM + rr * math.cos(2 * math.pi * q / NK)) * math.cos(2 * math.pi * j / NS),
                        ZC + (RM + rr * math.cos(2 * math.pi * q / NK)) * math.sin(2 * math.pi * j / NS)))
          for q in range(NK)] for j in range(NS)]
    for j in range(NS):
        for q in range(NK):
            f = rb.faces.new((V[j][q], V[(j + 1) % NS][q], V[(j + 1) % NS][(q + 1) % NK], V[j][(q + 1) % NK]))
            for l, (jj, qq) in zip(f.loops, ((j, q), (j + 1, q), (j + 1, q + 1), (j, q + 1))):
                l[lay].uv = uvr(R, 'rope', (jj / NS * 3) % 1.0001, qq / NK)
bmesh.ops.recalc_face_normals(rb, faces=rb.faces)

# --- жердь
pb = bmesh.new(); pb.loops.layers.uv.new('UVMap')
N = 31; off = [Vector((0, 0, 0))]
for i in range(1, N): off.append(off[-1] * 0.85 + Vector((random.uniform(-1, 1), random.uniform(-1, 1), 0)) * 0.0012)
path = [Vector((off[i].x * min(1, i / 4), off[i].y * min(1, i / 4), L * i / (N - 1))) for i in range(N)]
side, cap, Ls, rings = tube(pb, path, R0, 12, True, lambda i: rad(L * i / (N - 1)))
wire_uv_tube(pb, side, rings, Ls, R, 'bark')
uv_planar(pb, cap, R, 'end', 0.06, tile=True)
# гвоздь: стержень из жерди через банку, шляпка справа
x1 = CC.x + CL / 2
s1, c1, _, _ = cyl(pb, (-0.004, 0, ZC), (x1 + 0.001, 0, ZC), 0.003, 6)
s2, c2, _, _ = cyl(pb, (x1 + 0.001, 0, ZC), (x1 + 0.0045, 0, ZC), 0.009, 8)
uv_planar(pb, s1 + c1 + s2 + c2, R, 'nail', 0.02, tile=True)
bmesh.ops.recalc_face_normals(pb, faces=pb.faces)
for f in pb.faces: f.material_index = 0
# --- начало в grip_r (жердь у катушки 0,30 м над комлем)
O = Vector((0, 0, 0.30))
bmesh.ops.translate(pb, vec=-O, verts=pb.verts); bmesh.ops.translate(rb, vec=-O, verts=rb.verts)
body.data.materials.clear(); body.data.materials.append(parts)
pb.to_mesh(body.data); pb.free(); body.matrix_world = Matrix(); body.parent = root
to_object(rb, 'reel', [parts], root, CC - O)
def axis(z):
    i = min(int(z / L * (N - 1)), N - 2); t = z / L * (N - 1) - i
    return path[i].lerp(path[i + 1], t)
point('grip_r', root, axis(0.30) - O); point('grip_l', root, axis(0.55) - O)
point('tip', root, axis(L) - O); point('stow', root, axis(L / 2) - O)
for k in range(1, 5): point(f'rod_{k}', root, axis(0.44 * k) - O)
finish(OUT)
