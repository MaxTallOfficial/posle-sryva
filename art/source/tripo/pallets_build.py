"""Стопка поддонов собрана заново: сетка Tripo — мятые осколки, сквозь щели видна каша, лаги исчезали.

Два европоддона 1,2 × 0,8 м один на другом (по 0,15 м): снизу три доски вдоль x, девять шашек 3 × 3, три поперечные
доски вдоль y, сверху семь досок настила вдоль x со щелями. Торцы шашек к длинным сторонам (±y) — синие, как в концепте.
Текстура — вырезки из concept.png (pallets_tex/atlas.png: четыре доски настила, синий торец, деревянный бок шашки).
Доски настила со скосом кромок; верхний поддон чуть сдвинут и повёрнут. Точка use — у длинной стороны спереди.
brun.sh pallets_build.py OUT.glb
"""
import bpy, bmesh, sys, random, math
from mathutils import Vector, Matrix

OUT = sys.argv[sys.argv.index('--') + 1]
ATLAS = '/Users/maxtall/Farm/art/source/tripo/pallets_tex/atlas.png'
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
bm = bmesh.new(); uv = bm.loops.layers.uv.new('UV')

def box(c, s, kind, rot=0.0, bevel=0.0):
    """kind: ('board', полоса 0..3, ось длины 'x'/'y') или ('block',)."""
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    R = Matrix.Rotation(rot, 3, 'Z')
    vs = [bm.verts.new(Vector(c) + R @ Vector((x * hx, y * hy, z * hz))) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    idx = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    fs = [bm.faces.new([vs[i] for i in q]) for q in idx]
    bm.normal_update()
    for f in fs:
        n = R.inverted() @ f.normal
        for l in f.loops:
            p = R.inverted() @ (l.vert.co - Vector(c))
            u = lambda t, h: (t / h + 1) / 2
            if kind[0] == 'board':
                band, ax = kind[1], kind[2]
                L, W = (p.x, hx) if ax == 'x' else (p.y, hy)
                Wc, Ww = (p.y, hy) if ax == 'x' else (p.x, hx)
                if abs(n.z) > 0.5: tv = u(Wc, Ww)
                elif abs(n.x if ax == 'y' else n.y) > 0.5: tv = 0.15 + 0.2 * u(p.z, hz)
                else: tv = u(Wc, Ww); L = (p.z / hz) * W * 0.1
                l[uv].uv = (0.02 + 0.96 * u(L, W) if abs(n.x if ax == 'x' else n.y) < 0.5 else 0.03 + 0.05 * u(p.z, hz),
                            1 - (band + 0.08 + 0.84 * tv) / 8)
            else:
                blue = abs(n.y) > 0.5
                a, b = (u(p.x, hx), u(p.z, hz)) if abs(n.y) > 0.5 else (u(p.y, hy), u(p.z, hz)) if abs(n.x) > 0.5 else (u(p.x, hx), u(p.y, hy))
                l[uv].uv = ((0.02 + 0.46 * a) + (0 if blue else 0.5), 0.02 + 0.46 * b)
    if bevel:
        bmesh.ops.bevel(bm, geom=[e for e in bm.edges if all(v in vs for v in e.verts)], offset=bevel, segments=1, affect='EDGES')
    return fs

def pallet(z0, dx=0.0, dy=0.0, rot=0.0):
    R = Matrix.Rotation(rot, 3, 'Z'); P = lambda x, y, z: tuple(Vector((dx, dy, z0)) + R @ Vector((x, y, z)))
    j = lambda a=0.006: random.uniform(-a, a)
    for y in (-0.35, 0.0, 0.35):                                  # нижние доски вдоль x
        box(P(j(), y + j(), 0.011), (1.2, 0.10, 0.022), ('board', random.randrange(4), 'x'), rot + j(0.01))
    for x in (-0.55, 0.0, 0.55):                                  # шашки
        for y in (-0.35, 0.0, 0.35):
            box(P(x + j(0.004), y + j(0.004), 0.061), (0.12 if x else 0.10, 0.10, 0.078), ('block',), rot + j(0.02))
    for x in (-0.55, 0.0, 0.55):                                  # поперечные доски вдоль y
        box(P(x + j(), j(), 0.111), (0.12, 0.8, 0.022), ('board', random.randrange(4), 'y'), rot + j(0.01))
    for k in range(7):                                            # настил
        y = -0.345 + k * 0.115
        box(P(j(0.01), y + j(0.003), 0.133 + j(0.002)), (1.2, 0.10, 0.022), ('board', random.randrange(4), 'x'), rot + j(0.012), bevel=0.004)

pallet(0.0)
pallet(0.144, 0.012, -0.008, math.radians(1.2))
bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])

me = bpy.data.meshes.new('Body'); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = False
m = bpy.data.materials.new('pallets'); m.use_backface_culling = False
nt = m.node_tree; b = [n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'][0]
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = bpy.data.images.load(ATLAS)
nt.links.new(tex.outputs['Color'], b.inputs['Base Color']); b.inputs['Roughness'].default_value = 0.85
me.materials.append(m)
root = bpy.data.objects.new('pallets', None); bpy.context.scene.collection.objects.link(root)
o = bpy.data.objects.new('Body', me); bpy.context.scene.collection.objects.link(o); o.parent = root
e = bpy.data.objects.new('use', None); bpy.context.scene.collection.objects.link(e); e.parent = root; e.location = (0, -0.85, 0)
print('PALLETS tris', sum(len(p.vertices) - 2 for p in me.polygons))
for x in bpy.data.objects: x.select_set(True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB', export_yup=True, export_image_format='AUTO')
