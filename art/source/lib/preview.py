# Сцена превью для проверки моделей: земля окраины, болванка героя 1,75 м с фонарём, солнце спереди-слева,
# игровая камера (наклон 55°, угол обзора 25°), контур как в игре (внешний 3 px по маске вещи,
# внутренние линии 1,4 px — Freestyle только для крупных деталей), свечение, день и ночь, силуэт,
# кадрирование и монтаж нескольких кадров в одну картинку.
import bpy, math, os
import numpy as np
from mathutils import Vector
from .nodes import hx, S, fm, mixc, maprange, noise, sepxyz, texco
from . import toon, geo

FOV = math.radians(25)
PITCH = math.radians(55)
ST = {'night_lights': []}   # ссылки на свет, камеру, фон


# ---------- сцена ----------
def setup_scene(res=(1920, 1080), samples=32):
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.eevee.taa_render_samples = samples
    sc.eevee.use_shadows = True
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    vl = bpy.context.view_layer
    names = [a.name for a in vl.aovs]
    for n in ('m1', 'm2', 'm3'):
        if n not in names:
            a = vl.aovs.add()
            a.name = n
            a.type = 'VALUE'
    toon.get_toon()
    make_world()
    make_sun()
    make_camera()
    setup_compositor()
    return sc


def make_world():
    sc = bpy.context.scene
    world = bpy.data.worlds.new('World')
    sc.world = world
    nt = world.node_tree
    bg = nt.nodes.get('Background') or nt.nodes.new('ShaderNodeBackground')
    bg.inputs['Color'].default_value = hx('#9DB6CF')
    bg.inputs['Strength'].default_value = 0.55
    out = [n for n in nt.nodes if n.type == 'OUTPUT_WORLD'] or [nt.nodes.new('ShaderNodeOutputWorld')]
    nt.links.new(bg.outputs[0], out[0].inputs['Surface'])
    ST['bg'] = bg


def make_sun():
    d = bpy.data.lights.new('Sun', 'SUN')
    d.energy = 2.85
    d.angle = math.radians(1.2)
    d.use_shadow = True
    o = bpy.data.objects.new('Sun', d)
    bpy.context.scene.collection.objects.link(o)
    o.rotation_euler = Vector((0.55, 0.38, -0.75)).normalized().to_track_quat('-Z', 'Y').to_euler()
    ST['sun'] = d


def make_camera():
    d = bpy.data.cameras.new('Cam')
    d.sensor_width = 36
    d.lens = 18 / math.tan(FOV / 2)
    d.clip_end = 500
    o = bpy.data.objects.new('Cam', d)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.scene.camera = o
    ST['cam'] = o


def frame(width, target=(0, 0, 0)):
    """Игровая камера: смотрит на target сверху под 55°, в кадре width метров по ширине."""
    cam = ST['cam']
    cam.data.type = 'PERSP'
    cam.data.lens = 18 / math.tan(FOV / 2)
    dist = width / (2 * math.tan(FOV / 2))
    cam.location = Vector(target) + Vector((0, -dist * math.cos(PITCH), dist * math.sin(PITCH)))
    cam.rotation_euler = (math.pi / 2 - PITCH, 0, 0)


def look_at(loc, target, fov_deg=30):
    cam = ST['cam']
    cam.data.type = 'PERSP'
    cam.data.lens = 18 / math.tan(math.radians(fov_deg) / 2)
    cam.location = Vector(loc)
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()


# ---------- земля окраины ----------
def make_ground(size=60):
    def build(nt, g):
        p = texco(nt).outputs['Object']
        xyz = sepxyz(nt, p)
        x, y = xyz[0], xyz[1]
        big = noise(nt, p, 0.16, 1.0)
        mid = noise(nt, p, 0.7, 1.0, (7, 3, 0))
        grass = mixc(nt, maprange(nt, big, 0.4, 0.62, 0.0, 1.0), hx('#8A9A5B'), hx('#9AA864'))
        dry = noise(nt, p, 0.22, 1.0, (11, 5, 0))
        grass = mixc(nt, maprange(nt, dry, 0.58, 0.64, 0.0, 1.0), grass, hx('#BFAE7E'))
        grass = mixc(nt, fm(nt, 'MULTIPLY', maprange(nt, mid, 0.55, 0.7, 0.0, 1.0), 0.4), grass, hx('#A9A86E'))
        # тропа поперёк кадра позади модели
        cy = fm(nt, 'ADD', 2.2, fm(nt, 'MULTIPLY', 0.5, fm(nt, 'SINE', fm(nt, 'ADD', fm(nt, 'MULTIPLY', x, 0.3), 0.4))))
        dist = fm(nt, 'ABSOLUTE', fm(nt, 'SUBTRACT', y, cy))
        dist = fm(nt, 'ADD', dist, fm(nt, 'MULTIPLY', fm(nt, 'SUBTRACT', mid, 0.5), 0.35))
        path = maprange(nt, dist, 0.36, 0.48, 1.0, 0.0)
        trod = maprange(nt, dist, 0.45, 0.75, 1.0, 0.0)
        grass = mixc(nt, fm(nt, 'MULTIPLY', trod, 0.5), grass, hx('#A39A6C'))
        dirt = mixc(nt, maprange(nt, big, 0.35, 0.65, 0.0, 1.0), hx('#9A8466'), hx('#8B7458'))
        return mixc(nt, path, grass, dirt)
    m = toon.toon_mat('PreviewGround', build=build)
    bm = __import__('bmesh').new()
    __import__('bmesh').ops.create_grid(bm, x_segments=2, y_segments=2, size=size / 2)
    g = geo.mk_obj('PreviewGround', bm, m, smooth=False)
    g.pass_index = 0
    ST['ground'] = g
    return g


# ---------- болванка героя 1,75 м с фонарём ----------
def make_hero(loc, look_pt, height=1.75):
    loc = Vector(loc)
    m = toon.toon_mat('HeroDummy', color=hx('#8D9196'), rim=1.0)
    root = geo.empty('HeroDummy', loc=loc)
    d = (Vector(look_pt) - loc)
    d.z = 0
    d.normalize()
    root.rotation_euler = (0, 0, math.atan2(d.x, -d.y))   # перёд болванки — её −Y, рюкзак сзади
    k = height / 1.75
    parts = [
        geo.mk_obj('HeroLegs', geo.bm_roundbox((0.34 * k, 0.22 * k, 0.86 * k), 0.08 * k), m, root, (0, 0, 0.43 * k)),
        geo.mk_obj('HeroTorso', geo.bm_roundbox((0.44 * k, 0.26 * k, 0.62 * k), 0.10 * k), m, root, (0, 0, 1.13 * k)),
        geo.mk_obj('HeroHead', geo.bm_ico(0.125 * k, 3), m, root, (0, 0, 1.625 * k), wnormal=False),
        geo.mk_obj('HeroPack', geo.bm_roundbox((0.32 * k, 0.16 * k, 0.40 * k), 0.05 * k), m, root, (0, 0.2 * k, 1.12 * k)),
    ]
    for p in parts:
        p.pass_index = 2
    # фонарь (ночью): конус вперёд-вниз и мягкий круг вокруг героя
    lamp_d = bpy.data.lights.new('Lantern', 'SPOT')
    lamp_d.spot_size = math.radians(62)
    lamp_d.spot_blend = 0.45
    lamp_d.color = (1.0, 0.7, 0.4)
    lamp_d.energy = 0.0
    lamp = bpy.data.objects.new('Lantern', lamp_d)
    bpy.context.scene.collection.objects.link(lamp)
    lp = loc + Vector((0, 0, 1.25 * k)) + d * 0.25
    lamp.location = lp
    lamp.rotation_euler = ((loc + d * 4.0) - lp).to_track_quat('-Z', 'Y').to_euler()
    aura_d = bpy.data.lights.new('Aura', 'POINT')
    aura_d.color = (1.0, 0.75, 0.48)
    aura_d.energy = 0.0
    aura_d.use_shadow = False
    aura = bpy.data.objects.new('Aura', aura_d)
    bpy.context.scene.collection.objects.link(aura)
    aura.location = loc + Vector((0, 0, 1.4 * k))
    add_night_light(lamp_d, 450.0)
    add_night_light(aura_d, 55.0)
    ST['hero'] = root
    return root


def add_night_light(light_data, night_energy, day_energy=0.0):
    ST['night_lights'].append((light_data, day_energy, night_energy))


# ---------- свечение и контур ----------
def setup_compositor():
    from . import look
    if look.OUTLINE.get(look.LOOK) is not None:
        return setup_compositor_look(*look.OUTLINE[look.LOOK])
    sc = bpy.context.scene
    ct = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    sc.compositing_node_group = ct
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ct.nodes.new('CompositorNodeRLayers')
    gl = ct.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Bloom'
    S(gl, 'Highlights Threshold').default_value = 1.0
    S(gl, 'Strength').default_value = 0.7
    S(gl, 'Size').default_value = 0.5
    go = ct.nodes.new('NodeGroupOutput')
    ct.links.new(rl.outputs['Image'], gl.inputs['Image'])
    total = None
    for i in (1, 2, 3):
        out = rl.outputs.get('m%d' % i)
        dil = ct.nodes.new('CompositorNodeDilateErode')
        dil.inputs['Size'].default_value = 3
        ct.links.new(out, dil.inputs['Mask'])
        ring = ct.nodes.new('ShaderNodeMath')
        ring.operation = 'SUBTRACT'
        ring.use_clamp = True
        ct.links.new(dil.outputs[0], ring.inputs[0])
        ct.links.new(out, ring.inputs[1])
        if total is None:
            total = ring.outputs[0]
        else:
            mx = ct.nodes.new('ShaderNodeMath')
            mx.operation = 'MAXIMUM'
            ct.links.new(total, mx.inputs[0])
            ct.links.new(ring.outputs[0], mx.inputs[1])
            total = mx.outputs[0]
    mix = ct.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    ct.links.new(total, mix.inputs[0])
    ct.links.new(gl.outputs[0], S(mix, 'A_Color'))
    S(mix, 'B_Color').default_value = (0.07, 0.06, 0.05, 1)
    ct.links.new(S(mix, 'Result_Color', True), go.inputs[0])


def setup_compositor_look(draw, blur_px, gain, dark):
    """Стиль «фактуры» (look.py): контур мягкий (без лесенок), ~1,5 px, цвет — тёмный тон самой вещи (средний цвет
    вещи у края × dark), только по внешнему силуэту. draw=False — без контура."""
    sc = bpy.context.scene
    ct = bpy.data.node_groups.new('Comp', 'CompositorNodeTree')
    sc.compositing_node_group = ct
    ct.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    rl = ct.nodes.new('CompositorNodeRLayers')
    gl = ct.nodes.new('CompositorNodeGlare')
    gl.inputs['Type'].default_value = 'Bloom'
    S(gl, 'Highlights Threshold').default_value = 1.0
    S(gl, 'Strength').default_value = 0.7
    S(gl, 'Size').default_value = 0.5
    go = ct.nodes.new('NodeGroupOutput')
    ct.links.new(rl.outputs['Image'], gl.inputs['Image'])
    img = gl.outputs[0]
    if not draw:
        ct.links.new(img, go.inputs[0])
        return

    def blur(sock, px):
        b = ct.nodes.new('CompositorNodeBlur')
        S(b, 'Size').default_value = (px, px)
        ct.links.new(sock, b.inputs['Image'])
        return b.outputs[0]

    def math(op, a, b, clamp=False):
        n = ct.nodes.new('ShaderNodeMath')
        n.operation = op
        n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                ct.links.new(v, n.inputs[i])
        return n.outputs[0]

    def mixrgb(fac, a, b, blend='MIX'):
        n = ct.nodes.new('ShaderNodeMix')
        n.data_type = 'RGBA'
        n.blend_type = blend
        for sock, v in ((n.inputs[0], fac), (S(n, 'A_Color'), a), (S(n, 'B_Color'), b)):
            if isinstance(v, (int, float)):
                sock.default_value = v
            elif isinstance(v, tuple):
                sock.default_value = v
            else:
                ct.links.new(v, sock)
        return S(n, 'Result_Color', True)

    def bw(sock):
        n = ct.nodes.new('CompositorNodeSeparateColor')
        ct.links.new(sock, n.inputs[0])
        return n.outputs['Red']

    out = img
    # одна линия на стыке двух вещей: кольцо предмета (m1) рисуется и поверх героя/верстака, а кольцо героя (m2)
    # и верстака (m3) поверх предмета — нет (иначе на стыке две линии разного тона и разрыв у кисти)
    above = []
    for i in (1, 3, 2):
        m = rl.outputs.get('m%d' % i)
        if m is None:
            continue
        bm_ = bw(blur(m, blur_px))
        ring = math('MULTIPLY', math('SUBTRACT', bm_, m, True), gain, True)
        for mj in above:
            ring = math('MULTIPLY', ring, math('SUBTRACT', 1.0, mj, True))
        above.append(m)
        # средний цвет вещи у края: размытое (цвет × маска) / размытая маска
        cm = mixrgb(1.0, rl.outputs['Image'], m, 'MULTIPLY')
        bc = blur(cm, 5.0)
        bmask = math('MAXIMUM', bw(blur(m, 5.0)), 0.02)
        avg = mixrgb(1.0, bc, bmask, 'DIVIDE')
        col = mixrgb(1.0, avg, (dark, dark, dark, 1.0), 'MULTIPLY')
        out = mixrgb(ring, out, col)
    ct.links.new(out, go.inputs[0])


def setup_outline(groups):
    """groups = [(объекты, номер вещи, внутренние_линии: bool)].
    Внешний контур — по маске номера (pass_index); внутренние линии 1,4 px — Freestyle, только для крупных деталей
    (мелочи, узел Details, остаются без них — как в игре)."""
    sc = bpy.context.scene
    coll = bpy.data.collections.get('Outlined') or bpy.data.collections.new('Outlined')
    if coll.name not in sc.collection.children:
        sc.collection.children.link(coll)
    for objs, idx, inner in groups:
        for o in objs:
            if o.type != 'MESH':
                continue
            o.pass_index = idx
            if inner and o.name not in coll.objects:
                coll.objects.link(o)
    from . import look
    inner = look.INNER.get(look.LOOK)
    if inner is not None and inner <= 0:
        sc.render.use_freestyle = False
        bpy.context.view_layer.use_freestyle = False
        return
    sc.render.use_freestyle = True
    sc.render.line_thickness_mode = 'ABSOLUTE'
    sc.render.line_thickness = 1.0
    vl = bpy.context.view_layer
    vl.use_freestyle = True
    fs = vl.freestyle_settings
    fs.crease_angle = math.radians(128)
    ls = fs.linesets[0] if len(fs.linesets) else fs.linesets.new('Inner')
    ls.select_by_visibility = True
    ls.visibility = 'VISIBLE'
    ls.select_by_edge_types = True
    ls.select_silhouette = True
    ls.select_border = True
    ls.select_crease = True
    ls.select_contour = True
    ls.select_external_contour = False
    ls.select_by_collection = True
    ls.collection = coll
    ls.linestyle.color = (0.10, 0.085, 0.075)
    ls.linestyle.thickness = 1.4
    if inner is not None:
        # только внутренние изломы и края, без силуэта (иначе по краю двойной контур), тоньше и прозрачнее
        ls.select_silhouette = False
        ls.select_contour = False
        ls.select_border = False
        ls.linestyle.thickness = inner
        ls.linestyle.alpha = 0.55
        ls.linestyle.color = (0.16, 0.12, 0.09)


# ---------- режимы ----------
def set_mode(night):
    toon.set_toon_mode(night)
    sun, bg = ST['sun'], ST['bg']
    if night:
        sun.energy, sun.color = 0.6, (0.85, 0.9, 1.0)
        bg.inputs['Strength'].default_value = 0.09
    else:
        sun.energy, sun.color = 2.85, (1, 1, 1)
        bg.inputs['Strength'].default_value = 0.55
    bg.inputs['Color'].default_value = hx('#9DB6CF')
    for d, e_day, e_night in ST['night_lights']:
        d.energy = e_night if night else e_day


def render(path, res=None):
    sc = bpy.context.scene
    if res:
        sc.render.resolution_x, sc.render.resolution_y = res
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    print('RENDERED', path)


_BLACK = None


def silhouette(on, keep=()):
    """Силуэт: модель чёрная на белом, всё остальное спрятано."""
    global _BLACK
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    if _BLACK is None:
        _BLACK = bpy.data.materials.new('SilhouetteBlack')
        nt = _BLACK.node_tree
        nt.nodes.clear()
        e = nt.nodes.new('ShaderNodeEmission')
        e.inputs['Color'].default_value = (0, 0, 0, 1)
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(e.outputs[0], o.inputs['Surface'])
    if on:
        keep = set(keep)
        ST['sil_hidden'] = [o for o in bpy.data.objects
                            if o.type == 'MESH' and o not in keep and not o.hide_render]
        for o in ST['sil_hidden']:
            o.hide_render = True
        vl.material_override = _BLACK
        ST['bg'].inputs['Color'].default_value = (1, 1, 1, 1)
        ST['bg'].inputs['Strength'].default_value = 1.0
        sc.render.use_compositing = False
        sc.render.use_freestyle = False
    else:
        for o in ST.get('sil_hidden', []):
            o.hide_render = False
        vl.material_override = None
        sc.render.use_compositing = True
        sc.render.use_freestyle = True
        set_mode(False)


# ---------- кадрирование и монтаж ----------
def _load(path):
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    bpy.data.images.remove(img)
    return buf.reshape(h, w, 4)[::-1]   # строка 0 — верх


def _save(arr, path):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=True)
    img.colorspace_settings.name = 'sRGB'
    img.pixels.foreach_set(np.ascontiguousarray(arr[::-1]).astype(np.float32).ravel())
    img.filepath_raw = path
    img.file_format = 'PNG'
    img.save()
    bpy.data.images.remove(img)
    print('SAVED', path)


def crop(src, dst, box, scale=1):
    """box = (x0, y0, x1, y1) в пикселях от левого верхнего угла; scale — увеличение без сглаживания."""
    a = _load(src)
    x0, y0, x1, y1 = box
    a = a[y0:y1, x0:x1]
    if scale > 1:
        a = np.repeat(np.repeat(a, scale, axis=0), scale, axis=1)
    _save(a, dst)


def montage(paths, cols, dst, pad=6, bg=(1, 1, 1, 1)):
    tiles = [_load(p) for p in paths]
    th = max(t.shape[0] for t in tiles)
    tw = max(t.shape[1] for t in tiles)
    rows = (len(tiles) + cols - 1) // cols
    out = np.ones((rows * th + (rows + 1) * pad, cols * tw + (cols + 1) * pad, 4), dtype=np.float32)
    out[:] = bg
    for i, t in enumerate(tiles):
        r, c = divmod(i, cols)
        y = pad + r * (th + pad)
        x = pad + c * (tw + pad)
        out[y:y + t.shape[0], x:x + t.shape[1]] = t
    _save(out, dst)


def to_pixels(world_pt):
    """Где точка мира окажется в кадре (x, y в пикселях от левого верхнего угла)."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = bpy.context.scene
    co = world_to_camera_view(sc, ST['cam'], Vector(world_pt))
    return int(co.x * sc.render.resolution_x), int((1 - co.y) * sc.render.resolution_y)
