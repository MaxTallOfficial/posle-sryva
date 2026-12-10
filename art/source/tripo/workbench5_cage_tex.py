"""Верстак 5: текстура медной клетки Фарадея (замечание пользователя 2026-12-10: «Не хватает же текстуры для клетки»).
art/source/lib/brun.sh art/source/tripo/workbench5_cage_tex.py ВХОД ВЫХОД

Было: клетку (узел `cage`, workbench5_cage.py) я собрал брусками bmesh с двумя однотонными материалами
copper_frame / copper_mesh — без UV и без картинки. Рядом с фактурным корпусом Tripo клетка читалась пластиковой.
На concept.png клетки нет (её добавила запись NEW cage), поэтому вырезать не из чего — атлас рисуется здесь же
(numpy, без PIL: Blender-Python), по цветам и износу остальной модели: потёртая тёмная медь, светлые царапины,
потёки окисла сверху вниз, пятна патины (ярь-медянка) гуще у земли, грязь у низа.

Атлас 2048 × 1024, один материал `cage_copper` (вместо двух): левая половина — рама (тёмная медь, ручка, петли),
правая — проволока сетки (светлее, патина мелкими пятнами). UV — плоская проекция каждой грани на её главную плоскость
в мировых метрах: куб клетки 0,9 м (x 0,61…1,51, y −1,25…−0,35, z −0,05…0,85) = половина атласа по u и весь по v,
≈ 1140 px/м, как у корпуса; низ картинки = низ клетки, поэтому патина и грязь садятся к земле. Грани сверху (нормаль z)
берут x/y — пятна на крыше без полос.
Геометрия, узлы (`cage`, `vise`, `Body`), точки `fx_arc`, `cage_door` и треугольники не меняются (11 497).
"""
import bpy, bmesh, sys
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=a[0]); bpy.context.view_layer.update()
cage = bpy.data.objects['cage']
assert cage.matrix_world.to_translation().length < 1e-6
rng = np.random.default_rng(55)
H, W = 1024, 1024                      # одна половина атласа

def vnoise(cy, cx):
    """плавный шум: случайная сетка с шагом cy × cx px, билинейно растянутая"""
    g = rng.random((H // cy + 2, W // cx + 2))
    ys = np.arange(H) / cy; xs = np.arange(W) / cx
    y0 = ys.astype(int); x0 = xs.astype(int); fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a_ = g[y0][:, x0]; b_ = g[y0][:, x0 + 1]; c_ = g[y0 + 1][:, x0]; d_ = g[y0 + 1][:, x0 + 1]
    return (a_ * (1 - fx) + b_ * fx) * (1 - fy) + (c_ * (1 - fx) + d_ * fx) * fy

def fbm(c):
    return (vnoise(c, c) * 0.5 + vnoise(c // 2, c // 2) * 0.3 + vnoise(c // 4, c // 4) * 0.2)

def sstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

def lerp(c0, c1, t):
    return np.asarray(c0)[None, None, :] * (1 - t[..., None]) + np.asarray(c1)[None, None, :] * t[..., None]

# строки сверху вниз: row 0 = верх клетки (z 0,85), row H-1 = низ (z −0,05)
zrow = np.linspace(0.85, -0.05, H)[:, None] * np.ones((1, W))

def half(dark, mid, light, patina_amt, wire):
    t = fbm(96)
    col = lerp(dark, mid, sstep(0.25, 0.75, t))
    # потёки окисла сверху вниз
    streak = vnoise(220, 7) * vnoise(90, 23)
    col = col * (1 - 0.18 * sstep(0.35, 0.8, streak))[..., None]
    # светлые потёртости — пятна стёртого до металла
    wear = sstep(0.62, 0.78, fbm(48) * 0.7 + vnoise(16, 16) * 0.3)
    k = 0.6 if not wire else 0.4
    col = col * (1 - wear[..., None] * k) + np.asarray(light)[None, None, :] * wear[..., None] * k
    # царапины: короткие светлые штрихи
    sc = np.zeros((H, W))
    for _ in range(140 if not wire else 60):
        y, x = rng.integers(0, H), rng.integers(0, W); ang = rng.uniform(0, np.pi); L = rng.integers(15, 70)
        for k in range(L):
            yy = int(y + np.sin(ang) * k); xx = int(x + np.cos(ang) * k)
            if 0 <= yy < H and 0 <= xx < W: sc[yy, xx] = max(sc[yy, xx], 1 - k / L * 0.5)
    col = col * (1 - sc[..., None] * 0.7) + np.asarray(light)[None, None, :] * 1.1 * sc[..., None] * 0.7
    # патина: ярь-медянка пятнами, гуще у земли и в потёках
    low = sstep(0.45, -0.02, zrow)
    pm = fbm(64) * 0.75 + vnoise(12, 12) * 0.25 + low * 0.22 + streak * 0.1
    pat = sstep(0.74 - patina_amt, 0.86 - patina_amt, pm)
    pcol = lerp((0.27, 0.50, 0.42), (0.52, 0.72, 0.62), vnoise(20, 20))
    col = col * (1 - pat[..., None] * 0.85) + pcol * pat[..., None] * 0.85
    # грязь у низа и мелкая зернистость
    col = col * (1 - 0.35 * sstep(0.12, -0.04, zrow))[..., None]
    col = col * (0.92 + 0.16 * rng.random((H, W)))[..., None]
    return np.clip(col, 0, 1)

frame = half((0.36, 0.15, 0.06), (0.60, 0.29, 0.12), (0.90, 0.60, 0.40), 0.0, False)
wire = half((0.55, 0.27, 0.11), (0.80, 0.45, 0.21), (0.96, 0.72, 0.50), -0.03, True)
atlas = np.concatenate([frame, wire], axis=1)[::-1]          # Blender: строка 0 — низ картинки
rgba = np.concatenate([atlas, np.ones((H, 2 * W, 1))], axis=2).astype(np.float32)
img = bpy.data.images.new('cage_copper', 2 * W, H, alpha=False)
img.pixels.foreach_set(rgba.ravel()); img.file_format = 'PNG'; img.pack()

m = bpy.data.materials.new('cage_copper'); m.use_backface_culling = False
nt = m.node_tree; bsdf = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img; tex.interpolation = 'Linear'
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
bsdf.inputs['Metallic'].default_value = 0.55; bsdf.inputs['Roughness'].default_value = 0.5

me = cage.data
old = [mm.name for mm in me.materials]
bm = bmesh.new(); bm.from_mesh(me)
uv = bm.loops.layers.uv.new('UVMap')
X0, Y0, Z0, S = 0.61, -1.25, -0.05, 0.9
for f in bm.faces:
    n = f.normal; ax = max(range(3), key=lambda i: abs(n[i])); u0 = 0.0 if f.material_index == 0 else 0.5
    for l in f.loops:
        p = l.vert.co
        if ax == 0: s, t = (p.y - Y0) / S, (p.z - Z0) / S
        elif ax == 1: s, t = (p.x - X0) / S, (p.z - Z0) / S
        else: s, t = (p.x - X0) / S, (p.y - Y0) / S
        l[uv].uv = (u0 + 0.5 * min(max(s, 0.002), 0.998), min(max(t, 0.002), 0.998))
    f.material_index = 0
bm.to_mesh(me); bm.free()
me.materials.clear(); me.materials.append(m)
for name in old:
    if name in bpy.data.materials and bpy.data.materials[name].users == 0: bpy.data.materials.remove(bpy.data.materials[name])
for mm in bpy.data.materials: mm.use_backface_culling = False

tri = sum(len(p.vertices) - 2 for o in bpy.context.scene.objects if o.type == 'MESH' for p in o.data.polygons)
bpy.ops.export_scene.gltf(filepath=a[1], export_format='GLB', export_yup=True, export_image_format='AUTO')
print('WB5TEX cage tris', sum(len(p.vertices) - 2 for p in me.polygons), 'total', tri, 'mats', [mm.name for mm in me.materials],
      'empties', sorted(o.name for o in bpy.context.scene.objects if o.type == 'EMPTY'))
