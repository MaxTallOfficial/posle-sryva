"""Общие куски правок оружия пачки 2026-12-12 (gun_army_rifle, gun_smg_homemade, gun_assault_rifle, gun_ti_sniper,
wpn_w_breaker, gun_railgun): свободные места атласа Tripo, лофт по кольцам, закрытие срезов, перенос по длине.

FreeAtlas(mat, [bm…]) — свободные клетки 32 × 32 атласа Tripo (куда не попадает ни одна грань оставшейся сетки);
  alloc(имя, клеток_по_x, клеток_по_y), put(имя, кусок сверху вниз), fill(имя, цвет), uv(имя, s, t) — t сверху вниз;
  save(mat, путь) — новая карта (JPEG) вместо старой во всех узлах материала.
loft(bm, кольца, uvfn, caps) — грани между кольцами вершин (списки Vector одной длины); uvfn(co, i, k) → (u, v).
close(bm, имя) — сварка, крышки на плоских срезах, остальные дыры заливкой (UV — от соседей).
remap(bm, keys, axis=1, sel) — кусочно-линейный перенос координаты (d → d') по парам keys [(d, d'), …].
Подключение: sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from guns6_kit import *
"""
import bpy, bmesh, math, os, tempfile
import numpy as np
from mathutils import Vector
from split_kit import cap
from tools8a_kit import raster, tex_image, tex_pixels, save_tex
from b6_kit import crop, blur


class FreeAtlas:
    def __init__(self, mat, bms, cell=32):
        self.px = tex_pixels(tex_image(mat)).copy(); self.H, self.W = self.px.shape[:2]; self.c = cell
        fm = np.zeros((self.H, self.W), bool)
        for b in bms: fm |= raster(b, list(b.faces), self.W, self.H)
        self.occ = fm.reshape(self.H // cell, cell, self.W // cell, cell).any(axis=(1, 3)); self.R = {}
        print('ATLAS free cells', int((~self.occ).sum()), 'of', self.occ.size)

    def alloc(self, name, cw, ch):
        o = self.occ
        for j in range(o.shape[0] - ch + 1):
            for i in range(o.shape[1] - cw + 1):
                if not o[j:j + ch, i:i + cw].any():
                    o[max(j - 1, 0):j + ch + 1, max(i - 1, 0):i + cw + 1] = True
                    self.R[name] = (i * self.c, j * self.c, cw * self.c, ch * self.c); return self.R[name]
        raise SystemExit(f'нет свободного места в атласе: {name} {cw}x{ch}')

    def put(self, name, tile):
        x0, y0, w, h = self.R[name]
        t = crop(np.asarray(tile, np.float32)[..., :3], 0, 0, tile.shape[1], tile.shape[0], w, h)
        self.px[y0:y0 + h, x0:x0 + w, :3] = t[::-1]; self.px[y0:y0 + h, x0:x0 + w, 3] = 1

    def fill(self, name, rgb):
        x0, y0, w, h = self.R[name]; self.px[y0:y0 + h, x0:x0 + w, :3] = rgb

    def uv(self, name, s, t, pad=3):
        x0, y0, w, h = self.R[name]; s = min(max(s, 0.0), 1.0); t = min(max(t, 0.0), 1.0)
        return ((x0 + pad + s * (w - 2 * pad)) / self.W, (y0 + pad + (1 - t) * (h - 2 * pad)) / self.H)

    def save(self, mat, ident):
        return save_tex(mat, self.px, os.path.join(tempfile.gettempdir(), f'{ident}_tex.jpg'))


def newbm():
    b = bmesh.new(); b.loops.layers.uv.new('UVMap'); return b


def loft(bm, rings, uvfn, caps=True, closed=True, cap_uv=None):
    """rings — список колец (Vector); грани между соседними кольцами, крышки по краям; нормали наружу по объёму"""
    R = [[bm.verts.new(p) for p in r] for r in rings]; n = len(R[0]); F = []
    uvl = bm.loops.layers.uv.active
    idx = {v: (i, k) for i, r in enumerate(R) for k, v in enumerate(r)}
    for i in range(len(R) - 1):
        for k in range(n if closed else n - 1):
            j = (k + 1) % n; f = bm.faces.new((R[i][k], R[i][j], R[i + 1][j], R[i + 1][k])); F.append(f)
            for l in f.loops:
                ii, kk = idx[l.vert]
                if kk == 0 and j == 0 and k == n - 1: kk = n                     # шов окружности
                l[uvl].uv = uvfn(l.vert.co, ii, kk)
    C = []
    if caps:
        C = [bm.faces.new(list(reversed(R[0]))), bm.faces.new(R[-1])]
        for f in C:
            for l in f.loops: l[uvl].uv = cap_uv(l.vert.co) if cap_uv else uvfn(l.vert.co, idx[l.vert][0], idx[l.vert][1])
    vol = 0.0
    for f in F + C:
        P = [l.vert.co for l in f.loops]
        for i in range(1, len(P) - 1): vol += P[0].dot(P[i].cross(P[i + 1]))
    if caps and vol < 0: bmesh.ops.reverse_faces(bm, faces=F + C)
    return F, C, R


def ring_y(d_to_y, d, xc, zc, rx, rz, n, a0=0.0, pw=2.0):
    """кольцо поперёк оси Y: эллипс/суперэллипс (pw) с центром (xc, zc); k = 0 — сверху, далее к +X"""
    out = []
    for k in range(n):
        a = a0 + 2 * math.pi * k / n; s, c = math.sin(a), math.cos(a)
        e = 2.0 / pw
        out.append(Vector((xc + rx * math.copysign(abs(s) ** e, s), d_to_y(d), zc + rz * math.copysign(abs(c) ** e, c))))
    return out


def close(b, name, flat=True):
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=2e-4)
    if flat: cap(b, name=name)
    uvl = b.loops.layers.uv.active
    E = [e for e in b.edges if len(e.link_faces) == 1]
    new = bmesh.ops.holes_fill(b, edges=E, sides=0)['faces'] if E else []
    new = bmesh.ops.triangulate(b, faces=new)['faces'] if new else []
    for f in new:
        for l in f.loops:
            o = [x for x in l.vert.link_loops if x.face not in new]
            if o: l[uvl].uv = o[0][uvl].uv
    bmesh.ops.dissolve_degenerate(b, edges=b.edges[:], dist=1e-5)
    left = sum(1 for e in b.edges if len(e.link_faces) == 1)
    print('CLOSE', name, 'left open', left)
    return left


def remap(bm, keys, axis=1, sel=lambda v: True):
    xs = [k[0] for k in keys]; ys = [k[1] for k in keys]
    for v in bm.verts:
        if sel(v): v.co[axis] = float(np.interp(v.co[axis], xs, ys))


def clean(p, m):
    """пиксели вне маски m заливаются цветом маски изнутри (наращиванием) — убирает тёмный контур картинки"""
    p = p.copy(); m = m.astype(np.float32)
    for _ in range(200):
        if m.min() > 0.5: break
        s = blur(p * m[..., None], 2); w = blur(np.repeat(m[..., None], 3, 2), 2)[..., 0]
        nw = (m < 0.5) & (w > 0.05)
        p[nw] = s[nw] / w[nw, None]; m[nw] = 1.0
    return p


def lum(p): return p[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)


def islands_of(bm, faces):
    """связные куски множества граней (по рёбрам)"""
    S = set(faces); out = []
    while S:
        f0 = S.pop(); st = [f0]; isl = [f0]
        while st:
            f = st.pop()
            for e in f.edges:
                for g in e.link_faces:
                    if g in S: S.remove(g); st.append(g); isl.append(g)
        out.append(isl)
    return out
