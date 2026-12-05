# Плотная развёртка атласа для построек из брусьев и брёвен (новый файл, существующие функции bake.py не меняет).
#
# Почему: smart_project режет каждый брус на 4–6 тонких полос, и поля между ними съедают до 40 % атласа.
# Здесь брусья и брёвна (у копии есть свойство 'beam') разворачиваются одной лентой: швы — по границе торцов,
# вокруг граней 'down' (им потом достаётся мало места) и по одному продольному ребру; остальное — smart_project.
# Упаковка — pack_islands с полем 'ADD' (между островами разных деталей ≥ 3 px при атласе 1024 и margin 0.0025).
#
# Использование (вместо bake.unwrap_atlas):
#   from lib import unwrap_strips as US
#   fill = US.unwrap_atlas_strips(copies, margin=0.0025)
import bpy, bmesh, math
from mathutils import Vector
from . import bake as BK


def mark_strip_seams(obj, tol_deg=8.0, seam_angle_deg=-150.0):
    """Швы бруса/бревна, вытянутого вдоль локальной X: торцы (|n.x| > 0.5), границы граней 'down', одно продольное
    ребро у угла seam_angle (угол вокруг оси X в плоскости YZ; −150° — сзади снизу, там его не видно)."""
    me = obj.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    dl = bm.faces.layers.int.get('down')
    cap = {f: abs(f.normal.x) > 0.5 for f in bm.faces}
    for e in bm.edges:
        e.seam = False
        fs = e.link_faces
        if len(fs) == 2:
            a, b = fs
            if cap[a] != cap[b] or (dl is not None and a[dl] != b[dl]):
                e.seam = True
    lon = []
    for e in bm.edges:
        d = e.verts[1].co - e.verts[0].co
        if d.length < 1e-6 or abs(d.normalized().x) < 0.9:
            continue
        if not any(not cap[f] for f in e.link_faces):
            continue
        m = (e.verts[0].co + e.verts[1].co) / 2
        lon.append((e, math.atan2(m.z, m.y)))

    def adiff(a, b):
        return abs((a - b + math.pi) % (2 * math.pi) - math.pi)
    if lon:
        target = math.radians(seam_angle_deg)
        best = min(lon, key=lambda t: adiff(t[1], target))[1]
        for e, th in lon:
            if adiff(th, best) < math.radians(tol_deg):
                e.seam = True
    bm.to_mesh(me)
    bm.free()


def _apply_weights(copies, down_shrink=0.2):
    """Вес плотности 'uvw' по детали и сжатие граней 'down' (как в bake.unwrap_atlas)."""
    for c in copies:
        w = float(c.get('uvw', 1.0))
        me = c.data
        uvl = me.uv_layers.active.data
        dl = me.attributes.get('down')
        down = [p for p in me.polygons if dl is not None and dl.data[p.index].value]
        dloops = {li for p in down for li in p.loop_indices}
        cen = Vector((0, 0))
        for li in dloops:
            cen += uvl[li].uv
        if dloops:
            cen /= len(dloops)
        for i, l in enumerate(uvl):
            if i in dloops:
                l.uv = cen * w + (l.uv - cen) * (w * down_shrink)
            elif w != 1.0:
                l.uv = l.uv * w


def _select(objs):
    vl = bpy.context.view_layer
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    vl.objects.active = objs[0]


def unwrap_atlas_strips(copies, margin=0.0025, margin_method='ADD', angle=60, shape='CONCAVE', down_shrink=0.2):
    """Развёртка всех копий в один атлас; возвращает заполнение (доля площади UV)."""
    for c in copies:
        me = c.data
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name='UVMap')
        me.uv_layers.active = uv
        uv.active_render = True
        if c.get('beam'):
            mark_strip_seams(c)
    beams = [c for c in copies if c.get('beam')]
    others = [c for c in copies if not c.get('beam')]
    for group, how in ((beams, 'unwrap'), (others, 'smart')):
        if not group:
            continue
        _select(group)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        if how == 'unwrap':
            bpy.ops.uv.unwrap(method='CONFORMAL', margin=0.0)
        else:
            bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=0.0, area_weight=0.0,
                                     correct_aspect=True, scale_to_bounds=False)
        bpy.ops.object.mode_set(mode='OBJECT')
    _select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode='OBJECT')
    _apply_weights(copies, down_shrink)
    _select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.pack_islands(**BK._op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method='ANY', scale=True,
                                           margin_method=margin_method, margin=margin, shape_method=shape))
    bpy.ops.object.mode_set(mode='OBJECT')
    for c in copies:                          # швы в .glb не нужны
        for e in c.data.edges:
            e.use_seam = False
    return BK.uv_fill(copies)
