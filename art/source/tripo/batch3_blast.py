"""Гермодверь бункера 2 и 3 уровня, 3,0 × 0,8 × 3,0: построена заново по concept.png (сырой Tripo — клин со
скошенным верхом, рама и створка одним бруском глубиной 0,92, проёма нет).

Узлы: Body (рама, шесть упоров, половинки петель), door (ось на левой стойке у передней кромки; открывается
вперёд), в door — wheel (ось вдоль Y), rack (рейка с двумя вертикальными тягами), bolts (три правых ригеля),
bolts_L (три левых: motion.json двигает все части на −X, левым нужно встречное движение). Точка use.
Краска и металл — вырезки из картинки своего уровня.
"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_kit import *
from b6_kit import concept, rect
from mathutils import Matrix
from fix13_kit import extrude_profile
from fix_kit import tube

FY = -0.26                      # перед рамы и створки
LZ0, LZ1, LX = 0.015, 2.705, 1.155
HX, HY = -1.19, -0.305          # ось петель
ZB = (0.6, 1.5, 2.4)            # ригели и упоры
ZH = (1.05, 2.05)               # петли
ZW = 1.5                        # штурвал и рейка
RX = 0.90                       # тяги


def axis_uv(A, bm, faces, name, edge, size):
    """проекция по главной оси грани от середины куска; фаски — светлым краем"""
    uvl = bm.loops.layers.uv.active
    faces = list(faces)
    pts = [l.vert.co for f in faces for l in f.loops]
    c = [(min(p[i] for p in pts) + max(p[i] for p in pts)) / 2 for i in range(3)]
    for f in faces:
        f.normal_update()
        n = f.normal
        a = max(range(3), key=lambda i: abs(n[i]))
        i, j = {0: (1, 2), 1: (0, 2), 2: (0, 1)}[a]
        nm = edge if 0.55 < abs(n[a]) < 0.9 else name
        for l in f.loops:
            p = l.vert.co
            l[uvl].uv = A.uv(nm, 0.5 + (p[i] - c[i]) / size, 0.5 - (p[j] - c[j]) / size)


class Kit:
    def __init__(self, A):
        self.A = A

    def box(self, bm, lo, hi, ch, name='metal', edge='medge', size=1.6):
        f = list(cbox(bm, lo, hi, ch))
        bm.normal_update()
        axis_uv(self.A, bm, f, name, edge, size)
        return f

    def cyl(self, bm, p0, p1, r, n=14, name='metal', size=1.0):
        side, cp, _, _ = tube(bm, [Vector(p0), Vector(p1)], r, n, True, lambda i: r)
        f = list(side) + list(cp)
        bmesh.ops.recalc_face_normals(bm, faces=f)
        axis_uv(self.A, bm, f, name, name, size)
        return f


def rounded(x0, x1, z0, z1, r, n=4):
    pts = []
    for cx, cz, a0 in ((x1 - r, z0 + r, -90), (x1 - r, z1 - r, 0), (x0 + r, z1 - r, 90), (x0 + r, z0 + r, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def merge(dst, src):
    me = bpy.data.meshes.new('_t')
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def build(ident, quads, level):
    """quads: leaf, frame, metal, (stripe) — четырёхугольники concept.png (TL, TR, BL, BR)"""
    root, body, bm0, _ = start(ident)
    bm0.free()
    for o in list(bpy.data.objects):
        if o is not root:
            bpy.data.objects.remove(o)
    C = concept(ident)
    A = Atlas(2048)
    leaf = rect(C, *quads['leaf'], 768, 768)
    frame = rect(C, *quads['frame'], 512, 768)
    metal = np.clip(rect(C, *quads['metal'], 512, 512) * 1.04, 0, 1)
    if 'stripe' in quads:
        rows = int(round(768 * (0.40 - LZ0) / (LZ1 - LZ0)))
        leaf[-rows:] = rect(C, *quads['stripe'], 768, rows)
    A.put('leaf', (0, 0, 768, 768), leaf)
    A.put('frame', (768, 0, 1280, 768), frame)
    A.put('metal', (1280, 0, 1792, 512), metal)
    A.put('medge', (1280, 512, 1536, 768), np.clip(metal[100:400, 100:400] * 1.22, 0, 1))
    A.put('ledge', (1536, 512, 1792, 768), np.clip(leaf[100:400, 100:400] * 1.3, 0, 1))
    A.put('fedge', (1792, 256, 2048, 512), np.clip(frame[200:500, 100:400] * 1.3, 0, 1))
    A.put('dark', (1792, 0, 2048, 256), frame[200:500, 100:400] * 0.35)
    K = Kit(A)
    B = newbm()                                                             # рама
    for lo, hi in (((-1.5, FY, 0), (-1.17, 0.4, 2.72)), ((1.17, FY, 0), (1.5, 0.4, 2.72)),
                   ((-1.5, FY, 2.72), (1.5, 0.4, 3.0))):
        K.box(B, lo, hi, 0.022, 'frame', 'fedge', 3.0)
    K.box(B, (-1.18, 0.33, 0), (1.18, 0.385, 2.73), 0.004, 'frame', 'fedge', 3.0)      # задняя стенка
    K.box(B, (-1.175, 0.02, 0), (1.175, 0.04, 2.725), 0.002, 'dark', 'dark', 3.0)      # тёмная глубина проёма
    for sx in (-1, 1):                                                      # упоры на стойках
        for z in ZB:
            x0, x1 = sorted((sx * 1.235, sx * 1.375))
            K.box(B, (x0, -0.38, z - 0.125), (x1, FY + 0.005, z + 0.125), 0.016)
            for dz in (-0.075, 0.075):
                K.cyl(B, (sx * 1.325, -0.375, z + dz), (sx * 1.325, -0.397, z + dz), 0.024, 8)
    for z in ZH:                                                            # петли: крайние звенья на раме
        for dz0, dz1 in ((0.06, 0.155), (-0.155, -0.06)):
            K.cyl(B, (HX, HY, z + dz0), (HX, HY, z + dz1), 0.052, 14)
            K.box(B, (-1.25, FY - 0.028, z + dz0), (HX, FY + 0.004, z + dz1), 0.005)
        K.cyl(B, (HX, HY, z + 0.155), (HX, HY, z + 0.175), 0.028, 10)

    D = newbm()                                                             # створка
    L = extrude_profile(rounded(-LX, LX, LZ0, LZ1, 0.11), 1, FY, FY + 0.22)
    if not L.loops.layers.uv:
        L.loops.layers.uv.new('UVMap')
    caps = [f for f in L.faces if len(f.verts) > 4]
    bmesh.ops.bevel(L, geom=[e for f in caps for e in f.edges], offset=0.022, segments=1, affect='EDGES',
                    profile=0.5, clamp_overlap=True)
    bmesh.ops.recalc_face_normals(L, faces=L.faces[:])
    L.normal_update()
    uvl = L.loops.layers.uv.active
    for f in L.faces:
        if abs(f.normal.y) > 0.9:
            for l in f.loops:
                p = l.vert.co
                l[uvl].uv = A.uv('leaf', (p.x + LX) / (2 * LX), (LZ1 - p.z) / (LZ1 - LZ0))
        else:
            for l in f.loops:
                p = l.vert.co
                nm = 'leaf' if abs(f.normal.y) < 0.1 else 'ledge'
                l[uvl].uv = A.uv(nm, (p.y - FY) / 0.22, (LZ1 - p.z) / (LZ1 - LZ0))
    merge(D, L)
    for z in ZH:                                                            # петли: среднее звено и пластина
        K.cyl(D, (HX, HY, z - 0.058), (HX, HY, z + 0.058), 0.052, 14)
        K.box(D, (HX, FY - 0.03, z - 0.058), (-1.14, FY + 0.004, z + 0.058), 0.004)
        K.box(D, (-1.15, FY - 0.028, z - 0.135), (-1.0, FY + 0.004, z + 0.135), 0.008)
        for dz in (-0.075, 0.075):
            K.cyl(D, (-1.045, FY - 0.02, z + dz), (-1.045, FY - 0.044, z + dz), 0.026, 8)

    W = newbm()                                                             # штурвал
    prof = [(0.355, -0.355), (0.355, -0.385), (0.372, -0.40), (0.438, -0.40), (0.455, -0.385), (0.455, -0.355),
            (0.438, -0.34), (0.372, -0.34)]
    N, M = 36, len(prof)
    rings = [[W.verts.new((r * math.cos(math.tau * i / N), y, ZW + r * math.sin(math.tau * i / N))) for r, y in prof]
             for i in range(N)]
    wf = []
    for i in range(N):
        for k in range(M):
            wf.append(W.faces.new((rings[i][k], rings[(i + 1) % N][k], rings[(i + 1) % N][(k + 1) % M],
                                   rings[i][(k + 1) % M])))
    bmesh.ops.recalc_face_normals(W, faces=wf)
    axis_uv(A, W, wf, 'metal', 'medge', 1.0)
    for k in range(4):
        sp = newbm()
        K.box(sp, (0.07, -0.388, ZW - 0.04), (0.37, -0.35, ZW + 0.04), 0.01)
        bmesh.ops.rotate(sp, verts=sp.verts, cent=Vector((0, 0, ZW)),
                         matrix=Matrix.Rotation(math.radians(45 + 90 * k), 3, 'Y'))
        merge(W, sp)
    K.cyl(W, (0, -0.335, ZW), (0, -0.397, ZW), 0.115, 24)
    K.cyl(W, (0, FY + 0.005, ZW), (0, -0.335, ZW), 0.05, 14)
    if level == 2:
        for dx, dz in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            K.cyl(W, (dx * 0.05, -0.39, ZW + dz * 0.05), (dx * 0.05, -0.40, ZW + dz * 0.05), 0.022, 8)
    else:
        K.cyl(W, (0, -0.39, ZW), (0, -0.40, ZW), 0.06, 20)

    R = newbm()                                                             # рейка с тягами
    K.box(R, (-RX, -0.325, ZW - 0.045), (RX, -0.29, ZW + 0.045), 0.006)
    for i in range(-9, 10):
        x = i * 0.085
        K.box(R, (x - 0.022, -0.322, ZW - 0.085), (x + 0.022, -0.293, ZW - 0.043), 0.004)
    for sx in (-1, 1):
        x = sx * RX
        K.box(R, (x - 0.055, -0.355, ZB[0] - 0.11), (x + 0.055, -0.31, ZB[2] + 0.11), 0.014)
        K.box(R, (x - 0.02, -0.31, 1.0), (x + 0.02, FY + 0.005, 1.06), 0.004)          # направляющие к створке
        K.box(R, (x - 0.02, -0.31, 1.95), (x + 0.02, FY + 0.005, 2.01), 0.004)
        for z in ZB:
            if level == 2:
                K.cyl(R, (x, -0.34, z), (x, -0.375, z), 0.088, 18)
            else:
                K.box(R, (x - 0.085, -0.375, z - 0.085), (x + 0.085, -0.335, z + 0.085), 0.014)
            K.cyl(R, (x, -0.37, z), (x, -0.397, z), 0.045, 14)

    bolts = {}
    for name, sx in (('bolts', 1), ('bolts_L', -1)):
        Bm = bolts[name] = newbm()
        for z in ZB:
            K.cyl(Bm, (sx * (RX + 0.03), -0.335, z), (sx * 1.30, -0.335, z), 0.044, 14)
            if level == 3:
                K.cyl(Bm, (sx * 1.19, -0.335, z), (sx * 1.228, -0.335, z), 0.066, 14)

    mat = atlas_mat(ident, A, 0.55, 0.1)
    part(B, 'Body', mat, root)
    door = part(D, 'door', mat, root, (HX, HY, 0))
    part(W, 'wheel', mat, door, (0, -0.37, ZW))
    part(R, 'rack', mat, door, (0, -0.31, ZW))
    part(bolts['bolts'], 'bolts', mat, door, (1.1, -0.335, ZW))
    part(bolts['bolts_L'], 'bolts_L', mat, door, (-1.1, -0.335, ZW))
    empty('use', root, (0, -1.0, 0))
    save(ident)
