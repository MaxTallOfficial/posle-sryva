"""Плавильня 3: трос и опора наклонных рельсов (замечания пользователя 2026-12-10:
«Тросик проебался. И кривой. На чём держится вся эта лестница?»).

Что было не так (smelter_3.glb после smelter3_fix.py):
- Трос лебёдки — два кривых обрывка (острова r≈3 см), висел от шкива вдоль рельсов и кончался в воздухе на высоте 1,07 м;
  сама лебёдка стояла отдельно в заднем правом углу (x 2,05–2,82, y 0,99–1,92), к ней ничего не шло.
- Трос бадьи вдоль рельсов — тоже два обрывка с волной.
- Верх рельсов со шкивом после прошлой правки отведён на 15 см от края крышки (котёл наклоняется) и висел в воздухе:
  под головкой (низ 2,38 м) до верха правого быка (1,49 м) — пусто.

Что сделано:
1. Четыре острова старых тросов удалены (тонкие r<0,045, длина >0,5 м справа от быка).
2. Лебёдка (все острова целиком в x>2,0, y>0,9) перенесена вперёд к подножию рельсов: сдвиг y −1,535,
   теперь x 2,05–2,82, y −0,55…0,38 — как в концепте, справа от рельсов, рядом с ногами лестницы, в габарит не выходит.
3. Рваный шкив Tripo (колесо с плавником и осколки щёк, острова 52/27/45 граней) и острый кончик старого загиба троса
   сняты; новый шкив: колесо r 9,5 см с двумя щеками r 12,5 см и осью с концами, центр (1,35; −0,10; 2,62), ось поперёк рельсов.
4. Два новых троса ровными трубками r 2 см, 8 граней, натянуты прямо (трос под грузом бадьи, без провиса), каждый
   ложится в ручей шкива дугой через верх: шкив → дужка бадьи вдоль рельсов (обжимная гильза) и шкив → навивка
   барабана лебёдки. UV тросов — самая светлая грань навивки барабана (тот же светлый канат, что на лебёдке).
5. Опора головки рельсов на правый бык: две стойки 7×7 см (x 1,12 и 1,32, y 0,02) с опорными плитами на верху быка
   (z 1,49, лучом проверено — все углы стоек на камне), поперечина под головкой (низ головки 2,38) и связь посередине.
   UV стоек и шкива — с родной грани рельса.
Итог 14 780 треугольников → decimate.py до 13 949 (бюджет 14 000).
brun.sh art/source/tripo/smelter3_rope_ladder.py ORIG.glb OUT.glb && brun.sh art/source/tripo/decimate.py OUT.glb FINAL.glb 13950
brun.sh art/source/tripo/smelter3_rope_ladder.py IN.glb OUT.glb
"""
import bpy, bmesh, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

a = sys.argv[sys.argv.index('--') + 1:]
IN, OUT = a[0], a[1]
WINCH_DY = -1.535
PULLEY = Vector((1.35, -0.10, 2.62)); PULLEY_R = 0.115   # шкив на головке рельсов (центр, радиус по оси троса)
P_SKIP = Vector((2.18, -0.98, 0.83))       # дужка бадьи
POSTS_X = (1.12, 1.32); POST_Y = 0.02; PH = 0.035; PIER_Z = 1.49; HEAD_Z = 2.38

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
o = [o for o in bpy.data.objects if o.type == 'MESH'][0]
for m in o.data.materials: m.use_backface_culling = False
mw = o.matrix_world.copy(); inv = mw.inverted()
bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(mw)
uv = bm.loops.layers.uv.active


def islands():
    seen = set(); out = []
    for f0 in bm.faces:
        if f0 in seen: continue
        st = [f0]; seen.add(f0); comp = []
        while st:
            f = st.pop(); comp.append(f)
            for e in f.edges:
                for g in e.link_faces:
                    if g not in seen: seen.add(g); st.append(g)
        out.append(comp)
    return out


def pca(vs):
    import numpy as np
    P = np.array([v.co[:] for v in vs]); c = P.mean(0)
    _, _, vt = np.linalg.svd(P - c, full_matrices=False); ax = vt[0]; t = (P - c) @ ax
    r = np.linalg.norm((P - c) - np.outer(t, ax), axis=1).max()
    return t.max() - t.min(), r, c


# 1. старые тросы: острова, целиком лежащие у двух линий старых тросов (вместе с мелкими обрывками и острыми кончиками)
OLD = [(Vector((1.40, -0.18, 2.70)), Vector((2.17, -0.97, 0.85))), (Vector((1.54, -0.17, 2.57)), Vector((2.34, -0.79, 1.07)))]


def near_old(p, tol=0.07):
    for A, B in OLD:
        d = B - A; L = d.length; d = d / L; t = max(-0.12, min(L + 0.12, (p - A).dot(d)))
        if (p - (A + d * t)).length < tol: return True
    return False


SHARDS = [(52, (1.22, -0.23, 2.50)), (27, (1.36, -0.24, 2.41)), (45, (1.35, -0.17, 2.49))]
dead = []
for comp in islands():
    vs = {v for f in comp for v in f.verts}
    if len(vs) < 400 and all(near_old(v.co) for v in vs): dead += comp
    elif len(comp) <= 30 and all(1.38 < v.co.x < 1.64 and -0.25 < v.co.y < 0.0 and 2.44 < v.co.z < 2.76 for v in vs):
        dead += comp      # старый загиб троса через шкив — острый кончик справа от шкива
    elif any(len(comp) == n and all(abs(min(v.co[i] for v in vs) - m[i]) < 0.015 for i in range(3)) for n, m in SHARDS):
        dead += comp      # рваный шкив Tripo: колесо с плавником, осколки щёк
print('ROPE faces removed', len(dead))
bmesh.ops.delete(bm, geom=dead, context='FACES')
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')

# 2. лебёдка
moved = 0
for comp in islands():
    vs = {v for f in comp for v in f.verts}
    if all(v.co.x > 2.0 and v.co.y > 0.9 for v in vs):
        for v in vs: v.co.y += WINCH_DY
        moved += len(vs)
print('WINCH verts moved', moved)

# UV троса — со светлой навивки барабана лебёдки (самая светлая грань в атласе)
img = [n.image for m in o.data.materials for n in m.node_tree.nodes if n.type == 'TEX_IMAGE'][0]
W, H = img.size; px = img.pixels[:]


def bright(u):
    x = int(u.x % 1 * (W - 1)); y = int(u.y % 1 * (H - 1)); i = (y * W + x) * 4
    return px[i] + px[i + 1] + px[i + 2]


coil = [f for f in bm.faces if all(2.22 < v.co.x < 2.56 and -0.33 < v.co.y < 0.0 and 0.32 < v.co.z < 0.62 for v in f.verts) and f.calc_area() > 2e-4]
best = max(coil, key=lambda f: sum(bright(l[uv].uv) for l in f.loops))
rope_uv = [l[uv].uv.copy() for l in best.loops][:3]
print('ROPE uv from coil face, brightness', round(sum(bright(l[uv].uv) for l in best.loops) / len(best.loops), 2))

# UV с родной грани рельса: самая большая грань у верха рельсов
cand = [f for f in bm.faces if all(1.5 < v.co.x < 2.0 and -0.7 < v.co.y < -0.3 and 1.5 < v.co.z < 2.0 for v in f.verts)]
rail_f = max(cand, key=lambda f: f.calc_area()); rail_uv = [l[uv].uv.copy() for l in rail_f.loops][:3]

new_faces = {}


def paint(faces, tri):
    """UV новых граней внутрь треугольника атласа tri: по положению вершины, чтобы рисунок не был одним пятном."""
    A, B, C = tri
    for f in faces:
        for l in f.loops:
            p = l.vert.co
            s = (math.sin(p.x * 37.1 + p.z * 11.3) * 0.5 + 0.5) * 0.6 + 0.2
            t = (math.sin(p.y * 29.7 + p.z * 17.9) * 0.5 + 0.5) * 0.6 + 0.2
            if s + t > 1: s, t = 1 - s, 1 - t
            s = 0.1 + s * 0.8; t = 0.1 + t * 0.8
            l[uv].uv = A + (B - A) * s + (C - A) * t


def tube(path, r, sides):
    rings = []; up = Vector((0, 0, 1)); made = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        a1 = d.cross(up if abs(d.dot(up)) < 0.9 else Vector((1, 0, 0))).normalized(); a2 = d.cross(a1)
        rings.append([bm.verts.new(p + (a1 * math.cos(2 * math.pi * k / sides) + a2 * math.sin(2 * math.pi * k / sides)) * r) for k in range(sides)])
    for i in range(len(rings) - 1):
        for k in range(sides):
            j = (k + 1) % sides; made.append(bm.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k])))
    made.append(bm.faces.new(list(reversed(rings[0])))); made.append(bm.faces.new(rings[-1]))
    return made


def box(lo, hi):
    lo, hi = Vector(lo), Vector(hi); r = bmesh.ops.create_cube(bm, size=1); vv = r['verts']
    bmesh.ops.scale(bm, vec=hi - lo, verts=vv); bmesh.ops.translate(bm, vec=(lo + hi) / 2, verts=vv)
    return list({f for v in vv for f in v.link_faces})


def seg(p, q, n):
    return [p.lerp(q, i / n) for i in range(n + 1)]


# 3. тросы
P_DRUM = Vector((2.25, -0.165, 0.50))       # в навивку барабана (центр 2,395 / 0,435, r≈0,2), с левого бока
print('DRUM top', P_DRUM)
ropes = []
UP = Vector((0, 0, 1)); AX = Vector((0.8, 0.6, 0))           # ось шкива поперёк рельсов
for off, end in ((-0.022, P_SKIP), (0.022, P_DRUM)):
    c = PULLEY + AX * off
    u = (end - c).normalized()                                  # вниз-вперёд к концу
    n = (UP - u * UP.dot(u)).normalized()                       # точка схода с обода
    back = (-u + UP * 0.2).normalized()                         # конец навивки — за верхом шкива
    arc = [c + (back.lerp(n, k / 6)).normalized() * PULLEY_R for k in range(7)]
    ropes += tube(arc + seg(arc[-1], end, 3)[1:], 0.02, 8)
d1 = (P_SKIP - PULLEY).normalized()
ropes += tube([P_SKIP - d1 * 0.10, P_SKIP - d1 * 0.01], 0.032, 8)   # обжимная гильза у дужки бадьи
paint(ropes, rope_uv)
# правая щека шкива: закрывает рваный край обоймы после снятия старого загиба троса
# новый шкив вместо рваного: колесо с ручьём, две щеки, ось с гайками
cheek = (tube([PULLEY - AX * 0.045, PULLEY + AX * 0.045], 0.095, 16) +
         tube([PULLEY - AX * 0.065, PULLEY - AX * 0.045], 0.125, 16) + tube([PULLEY + AX * 0.045, PULLEY + AX * 0.065], 0.125, 16) +
         tube([PULLEY - AX * 0.12, PULLEY + AX * 0.12], 0.025, 8))

# 4. опора головки на бык
T = BVHTree.FromBMesh(bm)
steel = []
for x in POSTS_X:
    for dx, dy in ((-PH, -PH), (PH, -PH), (-PH, PH), (PH, PH)):
        h = T.ray_cast(Vector((x + dx, POST_Y + dy, HEAD_Z - 0.02)), Vector((0, 0, -1)))
        print('POST', x, dx, dy, 'hit z', round(h[0].z, 3) if h[0] else None)
    steel += box((x - PH, POST_Y - PH, PIER_Z), (x + PH, POST_Y + PH, HEAD_Z + 0.01))
    steel += box((x - 0.07, POST_Y - 0.06, PIER_Z - 0.005), (x + 0.07, POST_Y + 0.06, PIER_Z + 0.025))
steel += box((POSTS_X[0] - 0.07, POST_Y - 0.05, HEAD_Z - 0.06), (POSTS_X[1] + 0.07, POST_Y + 0.05, HEAD_Z + 0.005))
steel += box((POSTS_X[0], POST_Y - 0.025, 1.90), (POSTS_X[1], POST_Y + 0.025, 1.95))
steel += cheek
paint(steel, rail_uv)

bmesh.ops.recalc_face_normals(bm, faces=ropes + steel)
for f in ropes + cheek: f.smooth = len(f.verts) == 4
bm.transform(inv); bm.to_mesh(o.data); bm.free()
print('TRIS', sum(len(p.vertices) - 2 for p in o.data.polygons))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
