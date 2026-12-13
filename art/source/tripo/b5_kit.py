"""Общее для пачки 5 (жилы, катушки, контейнеры лута), скрипты <id>_fix.py.

Вход art/concept/tripo/<id>/<id>.glb (выход finish.py, не меняется), выход art/export/<id>.glb.
Запуск: art/source/lib/brun.sh art/source/tripo/<id>_fix.py
Оси: перед −Y, право +X, верх Z. Подвижные части вырезаются плоскостями из передней (или верхней) оболочки,
изнанка и полость достраиваются, их краска — картинка-атлас из цветов модели или кусков concept.png.
"""
import bpy, bmesh, math, os, sys, tempfile
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from batch2_kit import start, done, empty, fit_all, surface, face_rgb, take, node, set_body
from fix56_kit import remember
import loot_kit as lk

ART = os.path.dirname(os.path.dirname(H))
SIZE = {'vein_lead': (2.7, 1.8, 1.6), 'vein_quartz': (2.7, 1.8, 1.6), 'vein_titanium': (2.7, 1.8, 1.6),
        'vein_tungsten': (2.7, 1.8, 1.6), 'vein_nickel': (2.5, 1, 1), 'vein_neodymium': (1.2, 0.8, 1),
        'transformer_coils': (1.8, 0.8, 1.4), 'loot_nightstand': (0.45, 0.4, 0.55), 'loot_dresser': (0.95, 0.45, 0.85),
        'loot_fridge': (0.6, 0.65, 1.75), 'loot_kitchen_cupboard': (0.8, 0.6, 0.85), 'loot_cellar': (1.2, 1, 0.3),
        'loot_tool_shelf': (1.2, 0.5, 1.8), 'loot_control_cabinet': (1.2, 0.5, 1.9), 'loot_medbox': (0.45, 0.18, 0.5),
        'loot_pallet': (1.2, 0.8, 1.2), 'loot_mil_weapon': (1.3, 0.45, 0.4)}


def prep(ident, straight=True, shear=False):
    """(root, body, материал): модель выровнена, растянута к size_m, низ на нуле; старые точки убраны"""
    root, body, bm, mat = start(ident)
    bm.free()
    if straight:
        lk.straighten(body, shear=shear)
    lk.ground(body)
    fit_all(body, SIZE[ident])
    body.data.update()
    bpy.context.view_layer.update()
    remember(body)
    for o in [o for o in bpy.data.objects if o.type == 'EMPTY' and o is not root]:
        bpy.data.objects.remove(o)
    return root, body, mat


def newbm(body):
    bm = bmesh.new()
    bm.from_mesh(body.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    return bm


def points(root, **pts):
    for n, p in pts.items():
        empty(n, root, p)


def ray(o, origin, d):
    """точка первой поверхности объекта (или bmesh) по лучу"""
    if isinstance(o, bmesh.types.BMesh):
        return BVHTree.FromBMesh(o).ray_cast(Vector(origin), Vector(d))[0]
    M = o.matrix_world
    ok, p, _n, _i = o.ray_cast(M.inverted() @ Vector(origin), Vector(d))
    return M @ p if ok else None


# --- атлас новых деталей ----------------------------------------------------------------------------------------------
def solid(rgb, amp=0.22, seed=7):
    rng = np.random.default_rng(seed)
    blot = np.kron(rng.random((8, 8)), np.ones((32, 32)))
    blot = (blot + np.roll(blot, 11, 0) + np.roll(blot, 19, 1) + np.roll(blot, 15, (0, 1))) / 4
    return np.clip(np.array(rgb, np.float32) * (1 + (blot[..., None] - 0.5) * amp), 0, 1)


_CONCEPT = {}


def crop(ident, quad, size=256, gain=1.0):
    """четырёхугольник картинки (верх-лево, верх-право, низ-право, низ-лево; в точках картинки 600×600) → плитка"""
    if ident not in _CONCEPT:
        im = bpy.data.images.load(f'{ART}/concept/tripo/{ident}/concept.png')
        W, Hh = im.size
        _CONCEPT[ident] = np.array(im.pixels[:], np.float32).reshape(Hh, W, 4)[::-1, :, :3]
        bpy.data.images.remove(im)
    a = _CONCEPT[ident]
    k = a.shape[1] / 600
    tl, tr, br, bl = (np.array(p, np.float32) * k for p in quad)
    u = np.linspace(0, 1, size)[None, :, None]
    v = np.linspace(0, 1, size)[:, None, None]
    p = (tl * (1 - u) + tr * u) * (1 - v) + (bl * (1 - u) + br * u) * v
    return np.clip(a[p[..., 1].astype(int), p[..., 0].astype(int)] * gain, 0, 1)


class Atlas:
    """плитки 256×256 в ряд по четыре; uv(имя, a, b) — a, b от 0 до 1 внутри плитки (b вверх)"""

    def __init__(self, ident, tiles, roughness=0.75):
        self.names = list(tiles)
        rows = (len(self.names) + 3) // 4
        self.size = (1024, 256 * rows)
        px = np.ones((256 * rows, 1024, 4), np.float32)
        for i, n in enumerate(self.names):
            r, c = divmod(i, 4)
            t = tiles[n] if isinstance(tiles[n], np.ndarray) else solid(tiles[n], 0.1)
            px[r * 256:r * 256 + 256, c * 256:c * 256 + 256, :3] = t[::-1]
        img = bpy.data.images.new(f'{ident}_paint', 1024, 256 * rows)
        img.pixels.foreach_set(px.ravel())
        img.file_format = 'PNG'
        img.pack()
        self.mat = bpy.data.materials.new(f'{ident}_paint')
        self.mat.use_nodes = True
        self.mat.use_backface_culling = False
        nt = self.mat.node_tree
        tex = nt.nodes.new('ShaderNodeTexImage')
        tex.image = img
        bsdf = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
        bsdf.inputs['Roughness'].default_value = roughness
        nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])

    def uv(self, name, a, b):
        r, c = divmod(self.names.index(name), 4)
        a, b = min(max(a, 0), 1), min(max(b, 0), 1)
        return ((c * 256 + 4 + 248 * a) / self.size[0], (r * 256 + 4 + 248 * b) / self.size[1])


def paint_faces(bm, faces, atlas, tile, mi=1, box=None):
    """плоская развёртка граней в плитку: по преобладающей оси нормали, растяжка на габарит box (lo, hi)"""
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    faces = list(faces)
    if box is None:
        P = [v.co for f in faces for v in f.verts]
        box = ([min(p[i] for p in P) for i in range(3)], [max(p[i] for p in P) for i in range(3)])
    lo, hi = box
    for f in faces:
        f.normal_update()
        n = [abs(c) for c in f.normal]
        ax = n.index(max(n))
        u, v = [(1, 2), (0, 2), (0, 1)][ax]
        f.material_index = mi
        f.smooth = False
        for l in f.loops:
            p = l.vert.co
            l[uvl].uv = atlas.uv(tile, (p[u] - lo[u]) / max(hi[u] - lo[u], 1e-4), (p[v] - lo[v]) / max(hi[v] - lo[v], 1e-4))


def add_box(bm, atlas, tile, lo, hi, mi=1, bevel=0.0, rot=None):
    """брусок lo..hi в bm со скошенными рёбрами; rot — (матрица вокруг центра)"""
    lo, hi = Vector(lo), Vector(hi)
    tmp = bmesh.new()
    bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.scale(tmp, vec=hi - lo, verts=tmp.verts)
    if bevel:
        bmesh.ops.bevel(tmp, geom=tmp.edges[:], offset=bevel, segments=1, affect='EDGES', profile=0.5)
    tmp.loops.layers.uv.new('UVMap')
    tmp.normal_update()
    h = (hi - lo) / 2
    paint_faces(tmp, tmp.faces, atlas, tile, mi, (list(-h), list(h)))
    c = (lo + hi) / 2
    tmp.transform(Matrix.Translation(c) @ (rot or Matrix()))
    add_bm(bm, tmp)
    tmp.free()


def add_bm(bm, other):
    """перенести грани другого bmesh в bm (с UV и номерами материалов)"""
    uvl = bm.loops.layers.uv.active or bm.loops.layers.uv.new('UVMap')
    ouv = other.loops.layers.uv.active
    vs = {v: bm.verts.new(v.co) for v in other.verts}
    out = []
    for f in other.faces:
        g = bm.faces.new([vs[v] for v in f.verts])
        g.material_index = f.material_index
        g.smooth = f.smooth
        for a, b in zip(g.loops, f.loops):
            a[uvl].uv = b[ouv].uv
        out.append(g)
    return out


# --- вырезание дверец, ящиков, крышек ----------------------------------------------------------------------------------
def bisect_where(bm, sel, co, no):
    faces = [f for f in bm.faces if sel(f)]
    if not faces:
        return
    geom = list({v for f in faces for v in f.verts}) + list({e for f in faces for e in f.edges}) + faces
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-6, plane_co=Vector(co), plane_no=Vector(no))


def open_edges(bm, near=None):
    return [e for e in bm.edges if len(e.link_faces) == 1 and (near is None or all(near(v.co) for v in e.verts))]


def extrude(bm, edges, move):
    """вытянуть открытые рёбра: move(старая точка) → новая. Возвращает (боковые грани, новые рёбра)"""
    res = bmesh.ops.extrude_edge_only(bm, edges=edges)['geom']
    verts = [g for g in res if isinstance(g, bmesh.types.BMVert)]
    for v in verts:
        v.co = move(v.co.copy())
    new_edges = [g for g in res if isinstance(g, bmesh.types.BMEdge)]
    return [g for g in res if isinstance(g, bmesh.types.BMFace)], new_edges


def fill(bm, edges, plate=True):
    """крышка по кромке; если плоская кромка не залилась (самопересечения), ставит плиту по её габариту"""
    edges = [e for e in edges if e.is_valid]
    res = bmesh.ops.triangle_fill(bm, edges=edges, use_beauty=True, use_dissolve=False)['geom']
    faces = [g for g in res if isinstance(g, bmesh.types.BMFace)]
    left = sum(1 for e in edges if e.is_valid and len(e.link_faces) < 2)
    if plate and left > 0:
        P = [v.co for e in edges if e.is_valid for v in e.verts]
        lo = [min(p[i] for p in P) for i in range(3)]
        hi = [max(p[i] for p in P) for i in range(3)]
        ax = min(range(3), key=lambda i: hi[i] - lo[i])
        if hi[ax] - lo[ax] < 0.003 and ax:
            at = (lo[ax] + hi[ax]) / 2 + (0.001 if ax == 1 else -0.001)
            u = 0
            w = 3 - ax
            quad = []
            for a, b in ((lo[u], lo[w]), (hi[u], lo[w]), (hi[u], hi[w]), (lo[u], hi[w])):
                q = [0.0, 0.0, 0.0]; q[u], q[w], q[ax] = a, b, at
                quad.append(bm.verts.new(q))
            faces.append(bm.faces.new(quad))
            print('  plate: fill left', left, 'axis', ax, 'at', round(at, 3))
    return faces


def carve_front(bm, atlas, name, x0, x1, z0, z1, ylim, cavity=None, back_tile='back', in_tile='inside'):
    """Часть передней оболочки (всё в прямоугольнике x0..x1, z0..z1 ближе ylim) → новый bmesh, сзади закрыт.
    cavity — глубина задней стенки полости (y). Возвращает bmesh части."""
    over = lambda f: (min(v.co.x for v in f.verts) < x1 + 0.008 and max(v.co.x for v in f.verts) > x0 - 0.008
                      and min(v.co.z for v in f.verts) < z1 + 0.008 and max(v.co.z for v in f.verts) > z0 - 0.008
                      and min(v.co.y for v in f.verts) < ylim + 0.008)
    for co, no in (((x0, 0, 0), (1, 0, 0)), ((x1, 0, 0), (1, 0, 0)), ((0, 0, z0), (0, 0, 1)),
                   ((0, 0, z1), (0, 0, 1)), ((0, ylim, 0), (0, 1, 0))):
        bisect_where(bm, over, co, no)
    inside = lambda c: x0 < c.x < x1 and z0 < c.z < z1 and c.y < ylim
    before = set(open_edges(bm))
    part = take(bm, lambda c, f: inside(c))
    assert part.faces, f'пустая часть {name}'
    print('PART', name, 'faces', len(part.faces))
    near = lambda p: x0 - 0.02 < p.x < x1 + 0.02 and z0 - 0.02 < p.z < z1 + 0.02 and p.y < ylim + 0.02
    # изнанка части: от кромки назад и крышка
    edges = open_edges(part)
    if edges:
        back = max(ylim, max(v.co.y for e in edges for v in e.verts) + 0.006)
        side, new = extrude(part, edges, lambda p: Vector((p.x, back, p.z)))
        cap_ = fill(part, new, plate=False)
        paint_faces(part, side + cap_, atlas, back_tile)
        bmesh.ops.recalc_face_normals(part, faces=part.faces[:])
        if len(open_edges(part)) > 12:
            # кромка с самопересечениями (защёлка, петли) не заливается: сзади восьмиугольная стенка по габариту
            P = [v.co for e in new if e.is_valid for v in e.verts]
            ax, bx = max(min(p.x for p in P), x0) + 0.004, min(max(p.x for p in P), x1) - 0.004
            az, bz = max(min(p.z for p in P), z0) + 0.004, min(max(p.z for p in P), z1) - 0.004
            c = 0.07 * min(bx - ax, bz - az)
            ring = [(ax + c, az), (bx - c, az), (bx, az + c), (bx, bz - c), (bx - c, bz), (ax + c, bz), (ax, bz - c), (ax, az + c)]
            f = part.faces.new([part.verts.new((x, back - 0.0005, z)) for x, z in ring])
            paint_faces(part, [f], atlas, back_tile)
            print('  back plate', name)
    hole = [e for e in open_edges(bm, near) if e not in before]
    if cavity is not None and hole:
        side, new = extrude(bm, hole, lambda p: Vector((p.x, cavity, p.z)))
        cap_ = fill(bm, new)
        paint_faces(bm, side + cap_, atlas, in_tile)
        bmesh.ops.recalc_face_normals(bm, faces=list({*side, *cap_, *(f for e in hole if e.is_valid for f in e.link_faces)}))
    print('  open', name, len(open_edges(part)), 'body near', len(open_edges(bm, near)))
    return part


def hollow(bm, atlas, depth, move=None, tile='inside'):
    """общая полость: все открытые кромки проёмов вытянуты до y = depth и закрыты задней стенкой"""
    hole = open_edges(bm)
    side, new = extrude(bm, hole, move or (lambda p: Vector((p.x, depth, p.z))))
    cap_ = fill(bm, new)
    paint_faces(bm, side + cap_, atlas, tile)
    bmesh.ops.recalc_face_normals(bm, faces=list({*side, *cap_, *(f for e in hole if e.is_valid for f in e.link_faces)}))
    print('HOLLOW edges', len(hole), 'left', len(open_edges(bm)))


def front_y(body, x, z):
    p = ray(body, (x, -10, z), (0, 1, 0))
    return p.y if p else None


def add_part(root, mats, bm, name, pivot):
    o = node(bm, name, mats, root, pivot)
    print('NODE', name, [round(v, 3) for v in pivot])
    return o


# --- трафарет и картинки на поверхности --------------------------------------------------------------------------------
def on_front(tree, x, z, lift):
    p = tree.ray_cast(Vector((x, -10, z)), Vector((0, 1, 0)))[0]
    return None if p is None else Vector((x, p.y - lift, z))


def stencil(bm, atlas, tile, text, size, x, z, mi=1):
    """белые буквы, прижатые к передней поверхности bm"""
    tree = BVHTree.FromBMesh(bm)
    cu = bpy.data.curves.new('t', 'FONT')
    cu.body, cu.size, cu.align_x, cu.align_y, cu.resolution_u = text, size, 'CENTER', 'CENTER', 1
    t = bpy.data.objects.new('t', cu)
    bpy.context.scene.collection.objects.link(t)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(t)
    tm = bmesh.new()
    tm.from_mesh(me)
    bpy.data.meshes.remove(me)
    R = Matrix.Rotation(math.radians(90), 4, 'X')
    for v in tm.verts:
        p = R @ v.co
        q = on_front(tree, x + p.x, z + p.z, 0.0025)
        v.co = q if q else Vector((x + p.x, -10, z + p.z))
    if not tm.loops.layers.uv.active:
        tm.loops.layers.uv.new('UVMap')
    tm.normal_update()
    paint_faces(tm, tm.faces, atlas, tile, mi)
    bmesh.ops.reverse_faces(tm, faces=[f for f in tm.faces if f.normal.y > 0])
    add_bm(bm, tm)
    print('STENCIL', text, len(tm.faces))
    tm.free()


# --- фактура атласа Tripo ----------------------------------------------------------------------------------------------
def repaint(mat, fn):
    """fn(rgb HxWx3) → rgb: переписать атлас модели (jpeg)"""
    tex = next(t for t in mat.node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
    img = tex.image
    W, Hh = img.size
    px = np.array(img.pixels[:], np.float32).reshape(Hh, W, 4)
    px[..., :3] = np.clip(fn(px[..., :3].copy()), 0, 1)
    im = bpy.data.images.new(img.name + '_t', W, Hh)
    im.pixels.foreach_set(px.ravel())
    path = os.path.join(tempfile.mkdtemp(), 'tone.jpg')
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = 'Standard'
    im.save_render(path, scene=sc)
    tex.image = bpy.data.images.load(path)
    tex.image.pack()
    bpy.data.images.remove(im)


def lum(c):
    return (c * np.array((0.299, 0.587, 0.114), np.float32)).sum(-1, keepdims=True)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


# --- жилы --------------------------------------------------------------------------------------------------------------
def vein(ident, ore=None, x0=0.0, zs=(1.1, 1.05, 1.15, 1.0, 1.2), hit=None, recolor=None, after=None):
    """жила к size_m; точка hit — на руде спереди (ore(rgb)) или на поверхности в (x, z) = hit; recolor — атлас"""
    root, body, mat = prep(ident, straight=False)
    if hit is None:
        best = None
        for z in zs:
            for x in np.arange(-1.0, 1.01, 0.03):
                S = [surface(x + dx, z + dz) for dx, dz in ((0, 0), (0.05, 0), (-0.05, 0), (0, 0.04), (0, -0.04))]
                if S[0][0] is None:
                    continue
                score = sum(1 for p, c in S if p is not None and ore(c)) - abs(z - zs[0]) * 4 - abs(x - x0) * 0.4
                if best is None or score > best[0]:
                    best = (score, S[0][0])
        print('HIT score', round(best[0], 2))
        at = best[1]
    else:
        x, z, zray = hit
        at = Vector((x, ray(body, (x, -10, zray), (0, 1, 0)).y, z))
    empty('hit', root, at)
    print('HIT', [round(v, 3) for v in at])
    if recolor:
        repaint(mat, recolor)
    if after:
        after(body, mat)
    done(ident)


def copy(ident):
    """принята без правок: файл переносится байт в байт"""
    from fix56_kit import raw
    with open(raw(ident), 'rb') as f:
        data = f.read()
    with open(f'{ART}/export/{ident}.glb', 'wb') as f:
        f.write(data)
    print('EXPORTED', ident, 'copy', len(data))
