"""Стопка батарей (battery_stack) собрана заново из эталона bat_lead.

Что было не так (2026-12-10, сразу после Tripo): батареи Tripo — мятые коробки другой формы (почти кубы, а эталон
bat_lead узкий 23 × 9 см), ремешки и клеммы кашей, стопка повёрнута на ~15°, высота 1,09 м вместо 0,8, сетка из ~270
открытых лоскутов; правило «одинаковые вещи одинаковы» требует саму модель эталона.
Что сделано:
- батарея = модель bat_lead (готовая, с GitHub LFS), упрощённая до ~180 треугольников (планарное слияние + collapse,
  текстура родная), масштаб 1,7 по записи: 0,39 × 0,15 × 0,36 м с ремешком;
- поддон заново: 3 бруса вдоль глубины (торцы спереди, как в концепте) и 5 досок настила слева направо; текстура —
  вырезки из concept.png (доска — выпрямленный правый край поддона, торец бруса с кольцами): battery_stack_tex/atlas.png;
- нижний слой 3 × 3 (узел layer_low), верхний 2 × 2 слева спереди (узел layer_top — стадия «половина» = снять его,
  «пусто» = снять оба слоя, остаётся поддон Body); батареи чуть сдвинуты и повёрнуты, как поставленные руками;
  верхние стоят на крышках нижних, ремешки и клеммы под ними спрятаны внутри;
- точка hit — на верхнем слое спереди, ~0,75 м.
Глубина 0,56 м вместо 1,0 из size_m: в три ряда батареи эталона ×1,7 занимают 0,49 м (запись противоречит сама себе).

Атлас (один раз, системный python3 с PIL):  python3 battery_stack_build.py --atlas
Сборка:  brun.sh battery_stack_build.py BAT_LEAD.glb OUT.glb
  BAT_LEAD.glb — git show HEAD:art/concept/tripo/bat_lead/bat_lead.glb | git lfs smudge > /tmp/bat_lead.glb
"""
import sys, os, math, random
H = os.path.dirname(os.path.abspath(__file__)); ATLAS = H + '/battery_stack_tex/atlas.png'
CONCEPT = os.path.abspath(H + '/../../concept/tripo/battery_stack/concept.png')

if '--atlas' in sys.argv:
    from PIL import Image
    im = Image.open(CONCEPT).convert('RGB'); k = im.size[0] / 900
    D = lambda x, y: (480 * k + x * 0.5 * k, 460 * k + y * 0.5 * k)   # координаты листа-разметки 800 px → concept.png
    # доска: верх и бок правой доски поддона (UL, LL, LR, UR), выпрямлены в полосу 1024 × 128
    q = [*D(300, 505), *D(385, 630), *D(750, 130), *D(700, 40)]
    board = im.transform((1024, 128), Image.QUAD, q, Image.BICUBIC).crop((0, 14, 1024, 66)).resize((1024, 128))   # только светлая доска, без тени снизу
    end = im.crop((*map(int, D(155, 642)), *map(int, D(285, 732)))).resize((256, 256))
    at = Image.new('RGB', (1024, 512), (120, 80, 50))
    at.paste(board, (0, 0)); at.paste(board.transpose(Image.FLIP_LEFT_RIGHT), (0, 128)); at.paste(end, (0, 256))
    os.makedirs(os.path.dirname(ATLAS), exist_ok=True); at.save(ATLAS); print('ATLAS', ATLAS); sys.exit()

import bpy, bmesh
from mathutils import Vector, Matrix
a = sys.argv[sys.argv.index('--') + 1:]; BAT, OUT = a[0], a[1]
S = 1.7; STRAP0 = 0
random.seed(5)

BAKED = H + '/battery_stack_tex/bat_low.png'

def catmull(pts, n):
    P = [Vector(p) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return out

def low_battery():
    """Чистая батарея по замерам bat_lead (в его единицах): корпус, крышка с фаской, 2 площадки, 2 клеммы, ремешок."""
    B = bmesh.new()
    def rings(R):   # R: [(hx, hy, z)] — кольца прямоугольника снизу вверх, низ и верх закрыты
        L = [[B.verts.new((sx * hx, sy * hy, z)) for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for hx, hy, z in R]
        for a_, b_ in zip(L, L[1:]):
            for k in range(4): B.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
        B.faces.new(list(reversed(L[0]))); B.faces.new(L[-1])
    def at(dx, dy, R):
        n0 = set(B.verts); rings(R); bmesh.ops.translate(B, vec=(dx, dy, 0), verts=[v for v in B.verts if v not in n0])
    at(0, 0, [(0.1125, 0.044, 0.0), (0.1125, 0.044, 0.142)])                                     # корпус
    at(0, 0, [(0.1147, 0.045, 0.140), (0.1147, 0.045, 0.166), (0.109, 0.040, 0.1725)])           # крышка с фаской
    for sx in (-1, 1):
        at(sx * 0.082, -0.003, [(0.0175, 0.018, 0.1715), (0.0175, 0.018, 0.1815)])              # площадка
        c = Vector((sx * 0.082, -0.002, 0)); n0 = set(B.verts)
        lo_ = [B.verts.new(c + Vector((0.0125 * math.cos(k * math.pi / 4), 0.0125 * math.sin(k * math.pi / 4), 0.180))) for k in range(8)]
        hi_ = [B.verts.new(c + Vector((0.0115 * math.cos(k * math.pi / 4), 0.0115 * math.sin(k * math.pi / 4), 0.1925))) for k in range(8)]
        for k in range(8): B.faces.new((lo_[k], lo_[(k + 1) % 8], hi_[(k + 1) % 8], hi_[k]))
        B.faces.new(hi_)                                                                         # клемма
    global STRAP0; B.verts.index_update(); STRAP0 = len(B.verts)
    path = catmull([(-0.064, 0, 0.178), (-0.05, 0, 0.198), (0, 0, 0.2075), (0.05, 0, 0.198), (0.064, 0, 0.178)], 2)
    R = []
    for i, p in enumerate(path):
        d = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized(); nrm = Vector((0, 1, 0)).cross(d).normalized()
        R.append([B.verts.new(p + Vector((0, sy * 0.013, 0)) + nrm * sn * 0.0028) for sy, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    for a_, b_ in zip(R, R[1:]):
        for k in range(4): B.faces.new((a_[k], a_[(k + 1) % 4], b_[(k + 1) % 4], b_[k]))
    B.faces.new(list(reversed(R[0]))); B.faces.new(R[-1])                                      # ремешок
    bmesh.ops.recalc_face_normals(B, faces=B.faces)
    me = bpy.data.meshes.new('bat_low'); B.to_mesh(me); B.free()
    o = bpy.data.objects.new('bat_low', me); bpy.context.scene.collection.objects.link(o); return o

bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=BAT)
hi = [o for o in bpy.data.objects if o.type == 'MESH'][0]; hi.data.transform(hi.matrix_world); hi.matrix_world = Matrix()
lo = low_battery()
# развёртка и запекание цвета с эталона (Cycles, selected → active)
bpy.context.view_layer.objects.active = lo
for o in bpy.data.objects: o.select_set(o == lo)
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.03); bpy.ops.object.mode_set(mode='OBJECT')
img = bpy.data.images.new('bat_low', 512, 512); img.filepath_raw = BAKED; img.file_format = 'PNG'
bmat = bpy.data.materials.new('bat_lead_low'); nt = bmat.node_tree; bsdf = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img; nt.links.new(tn.outputs['Color'], bsdf.inputs['Base Color']); nt.nodes.active = tn
src_b = [n for n in hi.data.materials[0].node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
for k in ('Metallic', 'Roughness'): bsdf.inputs[k].default_value = src_b.inputs[k].default_value if not src_b.inputs[k].is_linked else 0.5
lo.data.materials.append(bmat)
sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.samples = 1; sc.cycles.device = 'CPU'
sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.006; sc.render.bake.max_ray_distance = 0.03; sc.render.bake.margin = 6
hi.select_set(True); lo.select_set(True); bpy.context.view_layer.objects.active = lo
bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'})
img.save(); print('BAKED', BAKED)
bpy.data.objects.remove(hi)
src = lo
print('BAT tris', sum(len(p.vertices) - 2 for p in src.data.polygons))
src.data.transform(Matrix.Scale(S, 4))
W, D_, ZC = 0.23 * S, 0.09 * S, 0.1725 * S     # шаг по ширине и глубине, верх крышки

def battery(B, x, y, z, rot, torn=False):
    t = bmesh.new(); t.from_mesh(src.data)
    if torn:   # ремешок оторван у правой клеммы: правый кусок снят, обрыв закрыт, остаток свисает с вершины дуги
        t.verts.ensure_lookup_table(); sv = t.verts[STRAP0:]
        bmesh.ops.delete(t, geom=[v for v in sv if v.co.x > 0.025 * S], context='VERTS')
        t.verts.ensure_lookup_table(); sv = t.verts[STRAP0:]
        bmesh.ops.holes_fill(t, edges=[e for e in t.edges if e.is_boundary], sides=4)
        for v in sv:
            if v.co.x > 0: q = v.co.x; v.co.z -= q * 0.9; v.co.y -= q * 0.3
    t.transform(Matrix.Translation((x, y, z)) @ Matrix.Rotation(rot, 4, 'Z'))
    me = bpy.data.meshes.new('t'); t.to_mesh(me); t.free(); B.from_mesh(me); bpy.data.meshes.remove(me)

PZ = 0.13; GX, GY = 0.015, 0.015
xs = [-(W + GX), 0, W + GX]; ys = [-(D_ + GY), 0, D_ + GY]
j = lambda s: random.uniform(-s, s)
low, top = bmesh.new(), bmesh.new()
for x in xs:
    for y in ys: battery(low, x + j(0.006), y + j(0.003), PZ, math.radians(j(1.5)), torn=(x > 0 and y < 0))
for x in xs[:2]:
    for y in ys[:2]: battery(top, x + j(0.006), y + j(0.003), PZ + ZC, math.radians(j(2.0)))

# --- поддон
pal = bmesh.new(); uv = pal.loops.layers.uv.new('UVMap')
def box(c, s, kind):
    """kind 'board' — длина по x; 'beam' — длина по y, торцы спереди и сзади (кольца)"""
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    vs = [pal.verts.new(Vector(c) + Vector((x * hx, y * hy, z * hz))) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    band = random.randrange(2)
    for q in ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)):
        f = pal.faces.new([vs[i] for i in q]); f.normal_update(); n = f.normal
        for l in f.loops:
            p = l.vert.co - Vector(c); u = lambda t, h: (t / h + 1) / 2
            if kind == 'beam' and abs(n.y) > 0.5:                      # торец бруса — кольца
                l[uv].uv = (0.05 + 0.18 * u(p.x, hx), 0.1 + 0.36 * u(p.z, hz))
            elif (kind == 'board' and abs(n.x) > 0.5):                 # торец доски — тоже кольца, мелко
                l[uv].uv = (0.05 + 0.15 * u(p.y, hy), 0.1 + 0.08 * u(p.z, hz))
            else:                                                      # вдоль волокон
                L, Lh = (p.x, hx) if kind == 'board' else (p.y, hy)
                cross = (p.y / hy if kind == 'board' else p.x / hx) if abs(n.z) > 0.5 else p.z / hz
                l[uv].uv = (0.02 + 0.96 * u(L, Lh), 1 - (band * 128 + 10 + 108 * (cross + 1) / 2) / 512)
PD = 3 * D_ + 2 * GY + 0.07
for x in (-0.5, 0.0, 0.5):
    box((x + j(0.005), 0, 0.05), (0.1, PD, 0.1), 'beam')
bw = (PD - 4 * 0.02) / 5
for k in range(5):
    box((j(0.006), -PD / 2 + bw / 2 + k * (bw + 0.02), 0.115), (1.2, bw, 0.03), 'board')

wood = bpy.data.materials.new('pallet_wood'); nt = wood.node_tree; bs = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
tx = nt.nodes.new('ShaderNodeTexImage'); tx.image = bpy.data.images.load(ATLAS); nt.links.new(tx.outputs['Color'], bs.inputs['Base Color'])
bs.inputs['Roughness'].default_value = 0.85

bpy.data.objects.remove(src)
for o in list(bpy.data.objects):
    if o.type != 'MESH': bpy.data.objects.remove(o)
root = bpy.data.objects.new('battery_stack', None); bpy.context.scene.collection.objects.link(root)
def obj(name, B, m):
    me = bpy.data.meshes.new(name); B.to_mesh(me); B.free(); me.materials.append(m)
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); o.parent = root; return o
obj('Body', pal, wood); obj('layer_low', low, bmat); obj('layer_top', top, bmat)
e = bpy.data.objects.new('hit', None); bpy.context.scene.collection.objects.link(e); e.parent = root
e.location = (-(W + GX) / 2, ys[0] - D_ / 2 - 0.02, 0.75)
for m in bpy.data.materials: m.use_backface_culling = False
tri = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
ms = [o for o in bpy.data.objects if o.type == 'MESH']
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
print('TRIS', {o.name: tri(o) for o in ms}, sum(tri(o) for o in ms),
      'SIZE', [round(max(p[i] for p in P) - min(p[i] for p in P), 3) for i in range(3)])
for o in bpy.data.objects: o.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
