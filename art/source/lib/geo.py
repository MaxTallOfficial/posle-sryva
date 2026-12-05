# Генераторы сеток для моделей «После Срыва»: всё строится кодом, со скосами и скруглениями.
# Слой граней 'edge' (float) = 1 на скруглениях — по нему worn() рисует сколы краски.
# Слой граней 'cull' (int) = 1 — невидимые грани, их удаляет выгрузка до развёртки.
import bpy, bmesh, math
from mathutils import Vector, Matrix

COLL = None  # коллекция, куда кладутся объекты (по умолчанию — коллекция сцены)


def _coll():
    return COLL or bpy.context.scene.collection


def mk_obj(name, bm, mats, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), smooth=True, wnormal=True, props=None):
    me = bpy.data.meshes.new(name)
    if smooth:
        for f in bm.faces:
            f.smooth = True
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    _coll().objects.link(ob)
    for m in (mats if isinstance(mats, (list, tuple)) else [mats]):
        if m:
            me.materials.append(m)
    if parent:
        ob.parent = parent
    ob.location = loc
    ob.rotation_euler = rot
    if wnormal and smooth:
        md = ob.modifiers.new('WN', 'WEIGHTED_NORMAL')
        md.keep_sharp = True
    for k, v in (props or {}).items():
        ob[k] = v
    return ob


def empty(name, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), size=0.05, props=None):
    e = bpy.data.objects.new(name, None)
    _coll().objects.link(e)
    e.empty_display_size = size
    if parent:
        e.parent = parent
    e.location = loc
    e.rotation_euler = rot
    for k, v in (props or {}).items():
        e[k] = v
    return e


def layers(bm):
    e = bm.faces.layers.float.get('edge') or bm.faces.layers.float.new('edge')
    c = bm.faces.layers.int.get('cull') or bm.faces.layers.int.new('cull')
    return e, c


def xform(bm, mat):
    bmesh.ops.transform(bm, matrix=mat, verts=bm.verts[:])
    return bm


def move(bm, v):
    return xform(bm, Matrix.Translation(Vector(v)))


def merge_into(dst, src):
    """Добавить сетку src (bmesh) в dst; src освобождается. Слои 'edge'/'cull' сохраняются."""
    me = bpy.data.meshes.new('_tmp')
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)
    return dst


def mark_edges(bm, thr=0.985):
    lay, _ = layers(bm)
    bm.normal_update()
    for f in bm.faces:
        n = f.normal
        f[lay] = 1.0 if max(abs(n.x), abs(n.y), abs(n.z)) < thr else 0.0
    return bm


# ---------- скруглённая коробка с сеткой ----------
def _axis_coords(h, r, seg, cuts, extra):
    cs = set()
    inner = h - r
    cs.add(round(-h, 6)); cs.add(round(h, 6))
    if r > 0:
        for k in range(0, seg + 1):
            u = inner + r * math.tan(math.radians(45.0 * k / seg))
            cs.add(round(min(u, h), 6)); cs.add(round(-min(u, h), 6))
    for i in range(1, cuts + 1):
        cs.add(round(-inner + 2 * inner * i / (cuts + 1), 6))
    for u in (extra or ()):
        if -h < u < h:
            cs.add(round(u, 6))
    return sorted(cs)


def bm_roundbox(size, r, seg=2, cuts=(0, 0, 0), extra=(None, None, None)):
    """Коробка size со скруглёнными рёбрами радиуса r и ровной сеткой квадов.
    cuts — дополнительные разрезы по осям (для прогиба ткани, вырезов), extra — точные координаты разрезов."""
    hs = [s / 2 for s in size]
    r = min(r, min(hs) * 0.999)
    co = [_axis_coords(hs[i], r, seg, cuts[i], extra[i]) for i in range(3)]
    bm = bmesh.new()
    vmap = {}

    def V(p):
        k = tuple(round(c, 6) for c in p)
        v = vmap.get(k)
        if v is None:
            v = bm.verts.new(p)
            vmap[k] = v
        return v

    for ax in range(3):
        a1, a2 = [i for i in range(3) if i != ax]
        for sgn in (-1, 1):
            for i in range(len(co[a1]) - 1):
                for j in range(len(co[a2]) - 1):
                    quad = []
                    for (ii, jj) in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                        p = [0, 0, 0]
                        p[ax] = sgn * hs[ax]
                        p[a1] = co[a1][ii]
                        p[a2] = co[a2][jj]
                        quad.append(V(p))
                    try:
                        bm.faces.new(quad)
                    except ValueError:
                        pass
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if r > 0:
        inn = [h - r for h in hs]
        for v in bm.verts:
            p = v.co
            c = Vector([max(-inn[i], min(inn[i], p[i])) for i in range(3)])
            d = p - c
            if d.length > 1e-9:
                v.co = c + d.normalized() * r
    mark_edges(bm)
    return bm


def dome(bm, amount, hz=None):
    """Сузить верх: вещь становится «мягче», как корпуса бытовой техники."""
    hz = hz or max(v.co.z for v in bm.verts)
    for v in bm.verts:
        t = max(0.0, v.co.z / hz)
        k = 1 - amount * t * t
        v.co.x *= k
        v.co.y *= k
    return bm


def taper_front(bm, hy, taper):
    """Сузить перёд (−Y)."""
    for v in bm.verts:
        f = max(0.0, -v.co.y / hy)
        v.co.x *= 1 - taper * f * f
    return bm


# ---------- оболочка со скруглённым планом (дека, корпус) ----------
def _rrect(hx_, hy_, rc, seg, nside):
    pts = []
    corners = ((hx_ - rc, hy_ - rc, 0), (-hx_ + rc, hy_ - rc, 90), (-hx_ + rc, -hy_ + rc, 180), (hx_ - rc, -hy_ + rc, 270))
    for ci, (cx, cy, a0) in enumerate(corners):
        for i in range(seg + 1):
            a = math.radians(a0 + 90 * i / seg)
            pts.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
        # прямой участок до следующего угла
        nx, ny, na = corners[(ci + 1) % 4]
        na = math.radians(na)
        p0 = pts[-1]
        p1 = (nx + rc * math.cos(na), ny + rc * math.sin(na))
        n = nside[ci % 2]
        for k in range(1, n):
            t = k / n
            pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))
    return pts


def bm_shell(W, L, rplan, z0, z1, rr, dome_h, taper=0.0, seg=5, rround=4, rtop=5, step=0.06,
             bands=(), niches=(), bottom=False):
    """Оболочка: вертикальная стенка z0..z1, скруглённый верхний край радиуса rr, пологий купол dome_h.
    bands = [(za, zb)] — полосы на стенке, им материал №1 (световая полоса, вровень со стенкой, без ступеньки);
    niches = [(yc, radius, depth, side)] — колёсные ниши (вдавить стенку у колёс, side=±1 — левый/правый борт)."""
    nside = (max(1, int(round((L - 2 * rplan) / step))), max(1, int(round((W - 2 * rplan) / step))))
    rows = [(0.0, z0, 0)]
    for za, zb in bands:
        rows += [(0.0, za, 0), (0.0, zb, 2)]
    rows.append((0.0, z1, 0))
    for k in range(1, rround + 1):
        a = math.radians(90 * k / rround)
        rows.append((rr * (1 - math.cos(a)), z1 + rr * math.sin(a), 1))
    dmax = min(W, L) / 2 - 0.02
    ztop = z1 + rr
    for j in range(1, rtop + 1):
        t = j / rtop
        d = rr + (dmax - rr) * t
        rows.append((d, ztop + dome_h * (1 - (1 - t) ** 2), 0))
    bm = bmesh.new()
    elay, clay = layers(bm)
    rings = []
    for d, z, kind in rows:
        hx_, hy_ = W / 2 - d, L / 2 - d
        rc = min(max(rplan - d, 0.35 * rplan), hx_ - 1e-4, hy_ - 1e-4)
        ring = []
        for x, y in _rrect(hx_, hy_, rc, seg, nside):
            f = max(0.0, -y / (L / 2))
            x *= 1 - taper * f * f
            ring.append(bm.verts.new((x, y, z)))
        rings.append((ring, kind, d, z))
    for (ra, ka, da, za), (rb, kb, db, zb) in zip(rings, rings[1:]):
        n = len(ra)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((ra[i], ra[j], rb[j], rb[i]))
            if kb == 2:
                f.material_index = 1
            if kb == 1 or ka == 1:
                f[elay] = 1.0
    top = bm.faces.new(rings[-1][0])
    if bottom:
        bm.faces.new(list(reversed(rings[0][0])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    push_niches(bm, niches, W / 2 - rr * 1.5, z1 - 0.02, ztop)
    return bm


def push_niches(bm, niches, xmin, z_full, z_zero):
    """Вдавить борт у колёс: вершины с |x| > xmin сдвигаются внутрь на depth (полностью ниже z_full, к z_zero — до нуля)."""
    for yc, rn, depth, side in niches:
        for v in bm.verts:
            if v.co.x * side <= 0 or abs(v.co.x) < xmin or v.co.z >= z_zero:
                continue
            fy = 1 - ((v.co.y - yc) / rn) ** 2
            if fy <= 0:
                continue
            wz = 1.0 if v.co.z <= z_full else max(0.0, (z_zero - v.co.z) / (z_zero - z_full))
            v.co.x -= side * depth * math.sqrt(fy) * wz
    return bm


def bm_band(W, L, rplan, zb, zt, out, thick, taper=0.0, seg=5, step=0.06, zb_fn=None):
    """Полоса вокруг оболочки (резиновая юбка): наружная и внутренняя стенки, верхний кант. Низ — грань 'cull'."""
    nside = (max(1, int(round((L - 2 * rplan) / step))), max(1, int(round((W - 2 * rplan) / step))))
    bm = bmesh.new()
    elay, clay = layers(bm)

    def ring(d, z, zfn=False):
        hx_, hy_ = W / 2 - d, L / 2 - d
        rc = max(rplan - d, 0.01)
        r = []
        for x, y in _rrect(hx_, hy_, rc, seg, nside):
            f = max(0.0, -y / (L / 2))
            x *= 1 - taper * f * f
            zz = zb_fn(x, y) if (zfn and zb_fn) else z
            r.append(bm.verts.new((x, y, zz)))
        return r
    ob = ring(-out, zb, True)
    ot = ring(-out, zt)
    it = ring(-out + thick, zt)
    ib = ring(-out + thick, zb, True)
    seq = [ob, ot, it, ib, ob]
    for a, b in zip(seq, seq[1:]):
        n = len(a)
        for i in range(n):
            j = (i + 1) % n
            f = bm.faces.new((a[i], a[j], b[j], b[i]))
            if a is ib:
                f[clay] = 1
            if a is ot:
                f[elay] = 1.0
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


# ---------- тела вращения ----------
def bm_lathe(profile, seg=24, axis='Z', mats=None, edges=None, cap0=True, cap1=True):
    """profile — [(радиус, высота)] вдоль оси; на концах с радиусом 0 — полюс.
    mats[i] / edges[i] — материал и признак «скругление» для полосы между точками i и i+1."""
    bm = bmesh.new()
    elay, clay = layers(bm)
    rings = []
    for r, h in profile:
        if r <= 1e-6:
            rings.append([bm.verts.new(_ax(axis, 0, 0, h))])
            continue
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring.append(bm.verts.new(_ax(axis, r * math.cos(a), r * math.sin(a), h)))
        rings.append(ring)
    for k, (a, b) in enumerate(zip(rings, rings[1:])):
        fs = []
        if len(a) == 1 and len(b) == 1:
            continue
        if len(a) == 1:
            for i in range(seg):
                fs.append(bm.faces.new((a[0], b[i], b[(i + 1) % seg])))
        elif len(b) == 1:
            for i in range(seg):
                fs.append(bm.faces.new((a[i], a[(i + 1) % seg], b[0])))
        else:
            for i in range(seg):
                j = (i + 1) % seg
                fs.append(bm.faces.new((a[i], a[j], b[j], b[i])))
        for f in fs:
            if mats:
                f.material_index = mats[k]
            if edges and edges[k]:
                f[elay] = 1.0
    if cap0 and len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if cap1 and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def _ax(axis, a, b, h):
    if axis == 'Z':
        return (a, b, h)
    if axis == 'X':
        return (h, a, b)
    return (b, h, a)


def bm_cyl(r, h, seg=16, axis='Z'):
    return bm_lathe([(r, -h / 2), (r, h / 2)], seg, axis)


def bm_ico(r, sub=2, squash=1.0):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r)
    for v in bm.verts:
        v.co.z *= squash
    layers(bm)
    return bm


def bm_torus(R, r, seg=24, rseg=8, arc=360.0, flat=1.0, a0=0.0):
    bm = bmesh.new()
    layers(bm)
    rings = []
    closed = arc >= 360
    n = seg if closed else seg + 1
    for i in range(n):
        a = math.radians(a0 + arc * i / seg)
        ring = []
        for j in range(rseg):
            b = 2 * math.pi * j / rseg
            x = (R + r * math.cos(b)) * math.cos(a)
            y = (R + r * math.cos(b)) * math.sin(a)
            z = r * math.sin(b) * flat
            ring.append(bm.verts.new((x, y, z)))
        rings.append(ring)
    for i in range(n if closed else n - 1):
        a, b = rings[i], rings[(i + 1) % n]
        for j in range(rseg):
            k = (j + 1) % rseg
            bm.faces.new((a[j], b[j], b[k], a[k]))
    if not closed:
        bm.faces.new(list(reversed(rings[0])))
        bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def bm_tube(points, r, seg=10):
    """Труба по ломаной (концы закрыты). Возвращает bmesh в мировых координатах точек."""
    bm = bmesh.new()
    layers(bm)
    pts = [Vector(p) for p in points]
    rings = []
    for i, p in enumerate(pts):
        if i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == len(pts) - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = ((pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()).normalized()
        up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
        a = t.cross(up).normalized()
        b = t.cross(a).normalized()
        rings.append([bm.verts.new(p + (a * math.cos(2 * math.pi * k / seg) + b * math.sin(2 * math.pi * k / seg)) * r)
                      for k in range(seg)])
    for ra, rb in zip(rings, rings[1:]):
        for k in range(seg):
            j = (k + 1) % seg
            bm.faces.new((ra[k], ra[j], rb[j], rb[k]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    return bm


def surface_z(obj, x, y, default=0.0):
    """Высота верхней поверхности объекта (в его локальных координатах) над точкой x, y."""
    ok, loc, nrm, idx = obj.ray_cast(Vector((x, y, 5.0)), Vector((0, 0, -1)))
    return (loc.z, nrm) if ok else (default, Vector((0, 0, 1)))


def mark_cull_rect(bm, xmin, xmax, ymin, ymax, zmin=-1e9, nz_min=-2.0):
    """Пометить 'cull' грани, чей центр внутри прямоугольника в плане (например, площадка под мотором)."""
    _, clay = layers(bm)
    bm.normal_update()
    n = 0
    for f in bm.faces:
        c = f.calc_center_median()
        if xmin < c.x < xmax and ymin < c.y < ymax and c.z > zmin and f.normal.z > nz_min:
            if all(xmin < v.co.x < xmax and ymin < v.co.y < ymax for v in f.verts):
                f[clay] = 1
                n += 1
    return n
