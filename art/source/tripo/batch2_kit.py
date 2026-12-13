"""Общие куски пачки 2 (жилы, насадки, терминал и мелочь двора), скрипты <id>_fix.py.

Вход всегда art/concept/tripo/<id>/<id>.glb (выход finish.py, не меняется), выход — art/export/<id>.glb.
Запуск: art/source/lib/brun.sh art/source/tripo/<id>_fix.py
Оси: перед — −Y, право — +X, верх — Z.
"""
import bpy, bmesh, math, os, sys, tempfile
import numpy as np
from mathutils import Matrix, Vector

H = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, H)
from fix56_kit import start, done, empty, scale_all, restore_normals, bounds, V, cut, take, cap, node, set_body


def open_down(bm, depth):
    """открытый низ части вытянуть вниз: долото не отрывается от корпуса, когда ходит"""
    edges = [e for e in bm.edges if len(e.link_faces) == 1]
    new = bmesh.ops.extrude_edge_only(bm, edges=edges)['geom']
    bmesh.ops.translate(bm, verts=[v for v in new if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, -depth))


def axis_at(bm, z):
    """центр сечения на высоте z"""
    P = []
    for e in bm.edges:
        a, b = e.verts[0].co, e.verts[1].co
        if (a.z - z) * (b.z - z) < 0:
            P.append(a.lerp(b, (z - a.z) / (b.z - a.z)))
    return Vector(((min(p.x for p in P) + max(p.x for p in P)) / 2, (min(p.y for p in P) + max(p.y for p in P)) / 2, z))


def split_tool(ident, zc, name, sxy=1.0, axis_z=None, down=0.0, rmax=None):
    """насадка: всё выше z = zc — подвижный узел name (начало на оси в плоскости реза), Tip переезжает к нему.
    sxy — поперечный размер (к записи), down — хвост внутрь корпуса (долото), rmax — не брать грани дальше от оси."""
    root, body, bm, mat = start(ident)
    tip = bpy.data.objects['Tip'].matrix_world.translation.copy()
    A = axis_at(bm, zc - 0.03 if axis_z is None else axis_z)
    A.z = zc
    inr = lambda c: rmax is None or math.hypot(c.x - A.x, c.y - A.y) < rmax
    cut(bm, (0, 0, zc), (0, 0, 1), inr)
    part = take(bm, lambda c, f: c.z > zc and inr(c))
    print('PART', name, 'faces', len(part.faces), 'axis', [round(v, 3) for v in A])
    assert part.faces
    cap(bm, name='body')
    if down:
        open_down(part, down)
    cap(part, name=name)
    set_body(body, bm)
    ob = node(part, name, [mat], root, A)
    empty('Tip', ob, tip)
    if sxy != 1.0:
        scale_all(sx=sxy, sy=sxy)
    done(ident)


# --- природа ----------------------------------------------------------------------------------------------------------
def fit_all(body, size):
    """растянуть сетку к size_m (низ на нуле, центр в плане); точки-пустышки переезжают вместе с ней"""
    lo = Vector([min(v.co[i] for v in body.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in body.data.vertices) for i in range(3)])
    k = [size[i] / (hi[i] - lo[i]) for i in range(3)]
    print('FIT', [round(x, 3) for x in k])
    scale_all(*k)


def surface(x, z):
    """(точка, цвет) первой поверхности Body по лучу спереди (из −Y)"""
    body = bpy.data.objects['Body']
    me = body.data
    ok, loc, n, i = body.ray_cast(body.matrix_world.inverted() @ Vector((x, -10, z)), (0, 1, 0))
    if not ok:
        return None, None
    from mathutils.interpolate import poly_3d_calc
    p = me.polygons[i]
    w = poly_3d_calc([me.vertices[v].co for v in p.vertices], loc)
    uv = sum((me.uv_layers.active.data[l].uv.to_3d() * k for l, k in zip(p.loop_indices, w)), Vector())
    img = next(t.image for t in me.materials[0].node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
    W, Hh = img.size
    if img.name not in _PX:
        _PX[img.name] = np.array(img.pixels[:], np.float32).reshape(Hh, W, 4)[..., :3]
    px = _PX[img.name][int(uv.y % 1 * (Hh - 1)), int(uv.x % 1 * (W - 1))]
    return body.matrix_world @ loc, px


_PX = {}


def vein(ident, size, ore, x0):
    """жила: к размеру записи, точка hit — на полосе руды на передней грани (ore(rgb) → True), высота 1,0–1,2 м"""
    root, body, bm, mat = start(ident)
    bm.free()
    fit_all(body, size)
    bpy.context.view_layer.update()
    best = None
    for z in (1.1, 1.05, 1.15, 1.0, 1.2):
        for x in np.arange(-1.0, 1.01, 0.03):
            # окрестность целиком в руде: точка не на самом краю полосы
            S = [surface(x + dx, z + dz) for dx, dz in ((0, 0), (0.05, 0), (-0.05, 0), (0, 0.04), (0, -0.04))]
            if S[0][0] is None:
                continue
            score = sum(1 for p, c in S if p is not None and ore(c)) - abs(z - 1.1) * 4 - abs(x - x0) * 0.4
            if best is None or score > best[0]:
                best = (score, S[0][0])
    empty('hit', root, best[1])
    print('HIT', [round(v, 3) for v in best[1]], 'score', round(best[0], 2))
    done(ident)


# --- фактура ----------------------------------------------------------------------------------------------------------
def face_rgb(bm, mat):
    """цвет текстуры в середине каждой грани (индекс грани → rgb)"""
    img = next(t.image for t in mat.node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
    W, Hh = img.size
    px = np.array(img.pixels[:], np.float32).reshape(Hh, W, 4)[..., :3]
    lay = bm.loops.layers.uv.active
    bm.faces.index_update()
    out = {}
    for f in bm.faces:
        uv = sum((l[lay].uv for l in f.loops), Vector((0, 0))) / len(f.loops)
        out[f.index] = px[int(uv.y % 1 * (Hh - 1)), int(uv.x % 1 * (W - 1))]
    return out


def retone(mat, sat=1.0, gain=1.0):
    """насыщенность и яркость всего атласа модели"""
    tex = next(t for t in mat.node_tree.nodes if t.bl_idname == 'ShaderNodeTexImage')
    img = tex.image
    W, Hh = img.size
    px = np.array(img.pixels[:], np.float32).reshape(Hh, W, 4)
    lum = (px[..., :3] * np.array((0.299, 0.587, 0.114), np.float32)).sum(-1, keepdims=True)
    px[..., :3] = np.clip((lum + (px[..., :3] - lum) * sat) * gain, 0, 1)
    im = bpy.data.images.new(img.name + '_t', W, Hh)
    im.pixels.foreach_set(px.ravel())
    path = os.path.join(tempfile.mkdtemp(), 'tone.jpg')
    sc = bpy.context.scene
    sc.render.image_settings.file_format = 'JPEG'
    sc.render.image_settings.quality = 90
    sc.view_settings.view_transform = 'Standard'
    im.save_render(path, scene=sc)
    tex.image = bpy.data.images.load(path)
    bpy.data.images.remove(im)
