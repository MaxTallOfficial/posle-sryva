# Развёртка и выгрузка моделей партии (garage_1…2, ore_incubator_1…3) поверх build_kit.export_hq; общий lib/ не меняем.
# Зачем: smart_project оставляет дуги, кольца и обручи кривыми островами — половина атласа уходит в пустоту внутри дуг
# (garage_2: заполнение 37 %). Здесь каждая гладкая полоса из четырёхугольников (труба, обод, ребро арки, кольцо)
# выпрямляется в прямоугольную ленту и режется на куски не длиннее maxlen м; остальное — как раньше.
#   import p2c_uv as U;  U.export(name, папка карт, glow={…})      — вместо K.export_hq
#   U.unwrap_test(name)                                            — только развёртка, печать заполнения (без запекания)
import math, heapq
import bpy, bmesh
import numpy as np
from mathutils import Vector
from lib import build_kit as K, bake as BK, items_s2 as IT


def _components(bm, lim):
    """гладкие куски сетки: соседние грани с углом меньше lim"""
    seen = set()
    for f0 in bm.faces:
        if f0 in seen:
            continue
        comp, st = [], [f0]
        seen.add(f0)
        while st:
            f = st.pop()
            comp.append(f)
            for e in f.edges:
                if len(e.link_faces) != 2 or e.calc_face_angle(9.0) > lim:
                    continue
                g = e.link_faces[0] if e.link_faces[1] is f else e.link_faces[1]
                if g not in seen:
                    seen.add(g)
                    st.append(g)
        yield comp


def _grid(comp, lim):
    """клетки полосы: грань → (i, j, угол-петля начала). Сначала весь ряд j = 0, потом соседние ряды — шов ровный.
    None, если полоса не складывается в сетку"""
    cs = set(comp)
    f0 = min(comp, key=lambda f: (round(f.calc_center_median().z, 3), f.index))
    # ось i — вдоль которой полоса длиннее: из двух направлений грани берём то, где больше соседей подряд
    def walk(f, l):
        n, start = 0, f
        while n < 4000:
            o = l.link_loop_next.link_loop_next                    # противоположное ребро
            e = o.edge
            if len(e.link_faces) != 2 or e.calc_face_angle(9.0) > lim:
                return n
            g = o.link_loop_radial_next.face
            if g not in cs or g is start:
                return n
            l = o.link_loop_radial_next
            n += 1
        return n
    l0 = f0.loops[0]
    if walk(f0, l0) + walk(f0, l0.link_loop_next.link_loop_next) > walk(f0, l0.link_loop_next) + walk(f0, l0.link_loop_prev):
        l0 = l0.link_loop_next                                  # петля l0 — нижнее ребро клетки (вдоль i)
    cell = {}
    heap = [((0, 0, 0, 0), 0, f0.index, f0, l0, 0, 0)]
    cnt = 1
    while heap:
        _, _, _, f, l, i, j = heapq.heappop(heap)
        if f in cell:
            continue
        cell[f] = (i, j, l)
        L = [l, l.link_loop_next, l.link_loop_next.link_loop_next, l.link_loop_prev]          # низ, право, верх, лево
        for k, (di, dj) in enumerate(((0, -1), (1, 0), (0, 1), (-1, 0))):
            e = L[k].edge
            if len(e.link_faces) != 2 or e.calc_face_angle(9.0) > lim:
                continue
            r = L[k].link_loop_radial_next
            g = r.face
            if g not in cs or g in cell:
                continue
            nl = r                                              # в соседе ребро r — противоположное по смыслу
            for _ in range((k - 2) % 4 and 4 - (k - 2) % 4 or 0):
                nl = nl.link_loop_next
            a, b = i + di, j + dj
            heapq.heappush(heap, ((abs(b), -b, abs(a), -a), cnt, g.index, g, nl, a, b))
            cnt += 1
    if len({(i, j) for i, j, _ in cell.values()}) != len(cell):
        return None
    return cell


def strip_uv(c, dens, maxlen=4.0, lim_deg=35.0, minf=3):
    """выпрямить полосы копии c; dens — UV на метр; → сколько граней выпрямлено"""
    me = c.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    uvl = bm.loops.layers.uv.active
    lim = math.radians(lim_deg)
    done, base = 0, 0.0
    for comp in list(_components(bm, lim)):
        if len(comp) < minf or any(len(f.verts) != 4 for f in comp):
            continue
        cell = _grid(comp, lim)
        if not cell:
            continue
        ni, nj = {}, {}
        for f, (i, j, l) in cell.items():
            q = [x.edge.calc_length() for x in (l, l.link_loop_next, l.link_loop_next.link_loop_next, l.link_loop_prev)]
            ni.setdefault(i, []).append((q[0] + q[2]) / 2)
            nj.setdefault(j, []).append((q[1] + q[3]) / 2)
        if max(ni) - min(ni) + 1 != len(ni) or max(nj) - min(nj) + 1 != len(nj):
            continue

        def cum(d):
            pos, x = {}, 0.0
            for k in sorted(d):
                w = sum(d[k]) / len(d[k])
                pos[k] = (x, x + w)
                x += w
            return pos, x
        pi, Li = cum(ni)
        pj, Lj = cum(nj)
        parts_i = max(1, int(math.ceil(Li / maxlen)))
        parts_j = max(1, int(math.ceil(Lj / maxlen)))
        for f, (i, j, l) in cell.items():
            ci = min(parts_i - 1, int((pi[i][0] + pi[i][1]) / 2 / Li * parts_i))
            cj = min(parts_j - 1, int((pj[j][0] + pj[j][1]) / 2 / Lj * parts_j))
            ox, oy = base + ci * 0.31, cj * 0.31                        # куски раздвинуты — упаковщик видит отдельные острова
            (x0, x1), (y0, y1) = pi[i], pj[j]
            L = [l, l.link_loop_next, l.link_loop_next.link_loop_next, l.link_loop_prev]
            for lp, (x, y) in zip(L, ((x0, y0), (x1, y0), (x1, y1), (x0, y1))):
                lp[uvl].uv = (ox + x * dens, oy + y * dens)
        base += 7.0 + Li * dens
        done += len(cell)
    bm.to_mesh(me)
    bm.free()
    return done


def _uv_area(me):
    uv = me.uv_layers.active.data
    a3 = a2 = 0.0
    for p in me.polygons:
        li = list(p.loop_indices)
        q = uv[li[0]].uv
        a3 += p.area
        for i in range(1, len(li) - 1):
            b, d = uv[li[i]].uv, uv[li[i + 1]].uv
            a2 += abs((b.x - q.x) * (d.y - q.y) - (d.x - q.x) * (b.y - q.y)) / 2
    return a3, a2


def _edit(copies, *ops):
    IT._select(copies)
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.uv.select_all(action='SELECT')
    for op in ops:
        op()
    bpy.ops.object.mode_set(mode='OBJECT')


MAXLENS = (4.0, 2.0, 1.2)


def unwrap(copies, margin=0.0015, angle=62, shape='CONVEX', **kw):
    if shape == 'AABB':                                    # export_group с fast_pack просит AABB; выпуклая на наших островах быстрая
        shape = 'CONVEX'
    for c in copies:
        me = c.data
        while me.uv_layers:
            me.uv_layers.remove(me.uv_layers[0])
        uv = me.uv_layers.new(name='UVMap')
        me.uv_layers.active = uv
        uv.active_render = True
    _edit(copies, lambda: bpy.ops.uv.smart_project(angle_limit=math.radians(angle), island_margin=margin, area_weight=0.0,
                                                   correct_aspect=True, scale_to_bounds=False), bpy.ops.uv.average_islands_scale)
    s3 = s2 = 0.0
    for c in copies:
        a3, a2 = _uv_area(c.data)
        s3, s2 = s3 + a3, s2 + a2
    dens = math.sqrt(s2 / s3)
    _water_placeholder(copies, dens)
    base_uv = [IT._uv_get(c) for c in copies]
    best = None
    for ml in MAXLENS:                                     # длина куска ленты: пробуем несколько, берём плотнейшую упаковку
        for c, uv in zip(copies, base_uv):
            c.data.uv_layers.active.data.foreach_set('uv', uv)
        n = sum(strip_uv(c, dens, maxlen=ml) for c in copies if not c.get('nostrip') and not c.get('scroll'))
        for c in copies:                                   # вес плотности по детали
            w = float(c.get('uvw', 1.0))
            if w != 1.0:
                for l in c.data.uv_layers.active.data:
                    l.uv = l.uv * w
        for shp, mm in ((shape, 'SCALED'), (shape, 'FRACTION')):
            _edit(copies, lambda: bpy.ops.uv.pack_islands(**BK._op_props(bpy.ops.uv.pack_islands, rotate=True, rotate_method='ANY', scale=True,
                                                                         margin_method=mm, margin=margin, shape_method=shp,
                                                                         pin=True, pin_method='ROTATION')))
            f = BK.uv_fill(copies)
            print('STRIPS %d граней, кусок %.1f м, упаковка %s %s: %.1f%%' % (n, ml, shp, mm, f * 100), flush=True)
            if best is None or f > best[0]:
                best = (f, [IT._uv_get(c) for c in copies])
    for c, uv in zip(copies, best[1]):
        c.data.uv_layers.active.data.foreach_set('uv', uv)
    _water_final(copies)
    return best[0]


def export(name, preview_dir, glow=None, size=2048, nsize=1024, water=None):
    """K.export_hq с этой развёрткой"""
    import os
    out = os.path.abspath(os.path.join(K.HERE, '..', '..', 'export', name + '.glb'))
    os.makedirs(preview_dir, exist_ok=True)
    _ua, _be = BK.unwrap_atlas, IT.bake_emit
    BK.unwrap_atlas = unwrap
    WATER.clear()

    def bake_emit(copies, size_, atlas, glow_names, pdir):
        img = _be(copies, size_, atlas, glow_names, pdir)
        _water_paint(copies, atlas, img, size_, pdir, water or {})
        return img
    IT.bake_emit = bake_emit
    try:
        return IT.export_group(name, list(bpy.context.scene.get('items', [name])), out, preview_dir, size=size, nsize=nsize,
                               glow=glow, keep_bottom=False, fast_pack=True, samples=(8, 32))
    finally:
        BK.unwrap_atlas, IT.bake_emit = _ua, _be


def unwrap_test(name, png=None, shape='CONVEX', size=2048):
    parts = [o for o in bpy.data.objects if o.type == 'MESH' and o.get('item') == name and o.get('node')]
    copies = BK.make_copies(parts, coll_name='Test')
    for c in copies:
        BK.cull_hidden(c)
    f = unwrap(copies, margin=3 / size, shape=shape)
    dn = sorted(((round(BK.texel_density(c, size)), c['src']) for c in copies if len(c.data.polygons)), key=lambda t: t[0])
    print('UVTEST', name, '%.1f%%' % (f * 100), 'px/м: от', dn[0], 'медиана', dn[len(dn) // 2])
    if png:
        N = 1024
        a = np.zeros((N, N, 4), np.float32)
        a[..., 3] = 1.0
        for k, c in enumerate(copies):
            col = ((k * 0.37) % 1 * 0.7 + 0.3, (k * 0.61) % 1 * 0.7 + 0.3, (k * 0.83) % 1 * 0.7 + 0.3)
            uv = c.data.uv_layers.active.data
            for p in c.data.polygons:
                q = np.array([uv[i].uv for i in p.loop_indices]) * N
                x0, y0 = np.maximum(np.floor(q.min(0)).astype(int), 0)
                x1, y1 = np.minimum(np.ceil(q.max(0)).astype(int) + 1, N)
                if x1 <= x0 or y1 <= y0:
                    continue
                X, Y = np.meshgrid(np.arange(x0, x1) + 0.5, np.arange(y0, y1) + 0.5)
                pos = np.ones(X.shape, bool)
                neg = pos.copy()
                for i in range(len(q)):
                    b, d = q[i], q[(i + 1) % len(q)]
                    s_ = (d[0] - b[0]) * (Y - b[1]) - (d[1] - b[1]) * (X - b[0])
                    pos &= s_ >= 0
                    neg &= s_ <= 0
                a[y0:y1, x0:x1][pos | neg] = (*col, 1.0)
        im = bpy.data.images.new('uvtest', N, N)
        im.pixels.foreach_set(a.ravel())
        im.filepath_raw, im.file_format = png, 'PNG'
        im.save()



# ---------- вода с бегущими пузырями: свой островок, игра сдвигает V ----------
# Детали со свойством scroll=e (доля запаса по V) получают прямоугольный островок без поворота: видимая часть W×Hv и над
# ней запас P = e·Hv. Свечение островка рисуется заново (numpy): глубина, разводы и пузыри разного размера, рисунок
# повторяется по V с периодом P. Игра двигает vOffset текстуры свечения материала воды по модулю P (PERIOD в отчёте .glb).
WATER = {}


def _xy(c):
    mw = c.matrix_world
    return [(mw @ v.co) for v in c.data.vertices]


def _water_placeholder(copies, dens):
    """до упаковки: островок-заглушка заполняет весь прямоугольник видимой части и запаса (круг — «квадратом»)"""
    for c in copies:
        e = float(c.get('scroll', 0.0))
        if not e:
            continue
        me = c.data
        P3 = _xy(c)
        xs, ys = [p.x for p in P3], [p.y for p in P3]
        x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
        W, H = x1 - x0, y1 - y0
        area = sum(p.area for p in me.polygons)
        disc = area < 0.9 * W * H
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        S3 = max(W, H * (1.0 + e))                      # сторона квадратной рамки: видимая часть W×H и запас ≥ e·H сверху
        uv = me.uv_layers.active.data
        for poly in me.polygons:
            for li in poly.loop_indices:
                p = P3[me.loops[li].vertex_index]
                dx, dy = (p.x - cx) / (W / 2), (p.y - cy) / (H / 2)
                if disc:                                # круг → квадрат: точка на окружности уходит на сторону квадрата
                    r = math.hypot(dx, dy)
                    m_ = max(abs(dx), abs(dy))
                    if m_ > 1e-6:
                        dx, dy = dx * r / m_, dy * r / m_
                u = (dx + 1) / 2 * S3 * dens            # квадрат: поворот упаковщиком на 90° не меняет рамку
                v = (dy + 1) / 2 * S3 * dens
                uv[li].uv = (u + 50.0, v)
        # булавки (pin_method='ROTATION') не ставим: с ними упаковка всего атласа падает на 8–10 %; поворот островка
        # упаковщиком учитывает _water_final (видимая часть сужается, запас остаётся сверху)
        WATER[c.name] = dict(e=e, box=(x0, y0, W, H), disc=disc, S3=S3)


def _water_final(copies):
    """после упаковки: видимая часть — честная проекция сверху в нижние 1/(1+e) островка, сверху запас"""
    for c in copies:
        w = WATER.get(c.name)
        if not w:
            continue
        me = c.data
        uv = me.uv_layers.active.data
        us = [uv[i].uv[0] for i in range(len(me.loops))]
        vs = [uv[i].uv[1] for i in range(len(me.loops))]
        u0, u1, v0, v1 = min(us), max(us), min(vs), max(vs)
        x0, y0, W, H = w['box']
        Hb, Bw = v1 - v0, u1 - u0
        sc = (Hb + Bw) / 2 / w['S3']                    # масштаб упаковки (рамка квадратная при любом повороте)
        Wv, Hv = W * sc, H * sc
        P3 = _xy(c)
        for li in range(len(me.loops)):
            p = P3[me.loops[li].vertex_index]
            uv[li].uv = (u0 + (p.x - x0) / W * Wv, v0 + (p.y - y0) / H * Hv)
        try:
            me.uv_layers.active.pin.foreach_set('value', [False] * len(me.loops))
        except Exception:
            pass
        m = me.materials[0].name if me.materials else ''
        w.update(rect=(u0, v0, u1, v1), Hv=Hv, P=Hb - Hv, mat=(m[4:] if m.startswith('src.') else m).split('.')[0])
        print('WATER %s %s u %.4f..%.4f v %.4f..%.4f видимо %.4f период %.4f' % (c.name, w['mat'], u0, u1, v0, v1, Hv, Hb - Hv))


def _periodic_noise(X, Y, P, rnd, octaves=((2, 1.0), (4, 0.5), (8, 0.25))):
    """гладкий шум, по Y период P (целые частоты), по X — свободный"""
    out = np.zeros_like(X)
    for f, a in octaves:
        for _ in range(3):
            kx = rnd.uniform(0.5, 1.5) * f / max(P, 1e-6)
            ky = rnd.randint(max(1, f // 2), f) * 2 * math.pi / P
            out += a * np.sin(kx * 2 * math.pi * X + ky * Y + rnd.uniform(0, 6.3))
    return out / max(1e-6, np.abs(out).max())


def _water_paint(copies, atlas, img_e, size, pdir, style):
    """перерисовать свечение (и ровный цвет / плоскую нормаль) в прямоугольниках воды"""
    import os, random
    if not any('rect' in w for w in WATER.values()):
        return
    E = np.array(img_e.pixels[:], np.float32).reshape(size, size, 4)
    col = bpy.data.images.get(atlas + '_albedo')
    nrm = bpy.data.images.get(atlas + '_normal')
    A = np.array(col.pixels[:], np.float32).reshape(size, size, 4) if col else None
    ns = nrm.size[0] if nrm else 0
    N = np.array(nrm.pixels[:], np.float32).reshape(ns, ns, 4) if nrm else None
    for k, (nm, w) in enumerate(sorted(WATER.items())):
        if 'rect' not in w:
            continue
        cc = next((c for c in copies if c.name == nm), None)
        if cc is not None:                              # после нашей развёртки export_group мог переупаковать — тогда не рисуем
            uvd = cc.data.uv_layers.active.data
            us = [uvd[i].uv[0] for i in range(len(cc.data.loops))]
            vs = [uvd[i].uv[1] for i in range(len(cc.data.loops))]
            if abs(min(us) - w['rect'][0]) > 1e-4 or abs(min(vs) - w['rect'][1]) > 1e-4:
                print('WATER ПЕРЕУПАКОВАНО %s — островок воды сдвинут, рисунок не перерисован' % nm)
                continue
        st = style.get(w['mat'], {})
        deep, mid, foam = [np.array(st.get(q, d)[:3], np.float32) for q, d in
                           (('deep', (0.07, 0.17, 0.23)), ('mid', (0.18, 0.28, 0.32)), ('foam', (0.34, 0.37, 0.37)))]
        u0, v0, u1, v1 = w['rect']
        P = min(q['P'] for q in WATER.values() if q.get('mat') == w['mat'] and 'rect' in q)   # общий период материала
        i0, i1 = max(0, int(math.floor(u0 * size)) - 2), min(size, int(math.ceil(u1 * size)) + 2)
        j0, j1 = max(0, int(math.floor(v0 * size)) - 2), min(size, int(math.ceil(v1 * size)) + 2)
        X, Y = np.meshgrid((np.arange(i0, i1) + 0.5) / size, (np.arange(j0, j1) + 0.5) / size)
        rnd = random.Random(7 + k)
        n_ = _periodic_noise(X - u0, Y - v0, P, rnd)
        t = np.clip((n_ * 0.5 + 0.5 - 0.3) / 0.45, 0, 1)[..., None]
        C = deep * (1 - t) + mid * t
        # пузыри: крупные редкие, средние, мелкая россыпь; повтор по V с периодом P
        Wd = u1 - u0
        Hv = w['Hv']
        px = 1.0 / size
        for count, r0, r1 in ((int(6 * Wd / Hv) + 3, 0.055, 0.085), (int(16 * Wd / Hv) + 6, 0.028, 0.05), (int(40 * Wd / Hv) + 10, 0.012, 0.024)):
            for _ in range(count):
                r = max(1.6 * px, rnd.uniform(r0, r1) * Hv)
                bx, by = u0 + rnd.uniform(0, Wd), v0 + rnd.uniform(0, P)
                for rep in range(-1, int((v1 - v0) / P) + 2):
                    d = np.hypot(X - bx, Y - (by + rep * P))
                    rim = (np.clip((r - d) / px, 0, 1) * np.clip((d - r * 0.62) / px, 0, 1))[..., None]   # края сглажены
                    core = np.clip((r * 0.62 - d) / px, 0, 1)[..., None]
                    C = C * (1 - 0.35 * core) + foam * (0.35 * core)
                    C = C * (1 - 0.9 * rim) + foam * (0.9 * rim)
        E[j0:j1, i0:i1, :3] = C
        if A is not None:                               # ровный цвет без запечённой тени — вода без «дыр» при сдвиге
            jv0, jv1 = int(v0 * size) + 2, int((v0 + Hv) * size) - 2
            iv0, iv1 = int(u0 * size) + 2, int(u1 * size) - 2
            if jv1 > jv0 and iv1 > iv0:
                A[j0:j1, i0:i1, :3] = np.median(A[jv0:jv1, iv0:iv1, :3].reshape(-1, 3), axis=0)
        if N is not None:
            a0, a1 = int(i0 * ns / size), int(math.ceil(i1 * ns / size))
            b0, b1 = int(j0 * ns / size), int(math.ceil(j1 * ns / size))
            N[b0:b1, a0:a1, :3] = (0.5, 0.5, 1.0)
        print('WATER PAINT %s %s px %d..%d × %d..%d период V %.5f (%.1f px)' % (nm, w['mat'], i0, i1, j0, j1, P, P * size))
    for im, arr, tag in ((img_e, E, 'emit'), (col, A, 'albedo'), (nrm, N, 'normal')):
        if im is None or arr is None:
            continue
        im.pixels.foreach_set(arr.ravel())
        im.update()
        BK.save_png(im, os.path.join(pdir, '%s_%s.png' % (atlas.lower(), tag)))
        im.pack()
    mats = sorted(set(w['mat'] for w in WATER.values() if 'rect' in w))
    for mname in mats:
        per = [w['P'] for w in WATER.values() if w.get('mat') == mname and 'rect' in w]
        print('WATER PERIOD %s %.5f (vOffset эмиссии по модулю этого числа)' % (mname, min(per)))
