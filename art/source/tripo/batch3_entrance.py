"""Вход в бункер 2 и 3 уровня, 6 × 4,5 × 3,9: построен заново по concept.png той же раскладкой, что и 1 уровень.

Сырой Tripo: боковые стенки торчат (глубина 8,3 и 7,0 вместо 4,5), в нише мятая дырявая сетка, крыша скошена.
Здесь: блок 3 м, плита крыши 0,4, две стенки на 1,5 м вперёд, проём 3 × 3 глубиной 1 м — закрытый тёмный короб
(задник, пол, бока), фонарь в клетке — узел lamp, точка use между стенками. У 3 уровня коробочки справа от
проёма нет (fix_ru).
"""
import os, sys, math
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_kit import *
from batch3_blast import Kit, axis_uv, merge
from b6_kit import concept, rect
from fix13_kit import extrude_profile, bevel

FY, BY = -0.75, 2.25


def build(ident, quads, level):
    root, body, bm0, _ = start(ident)
    bm0.free()
    for o in list(bpy.data.objects):
        if o is not root:
            bpy.data.objects.remove(o)
    C = concept(ident)
    A = Atlas(2048)
    wall = rect(C, *quads['wall'], 768, 768)
    roof = rect(C, *quads['roof'], 768, 768)
    frame = rect(C, *quads['frame'], 256, 512)
    A.put('wall', (0, 0, 768, 768), wall)
    A.put('roof', (768, 0, 1536, 768), roof)
    A.put('frame', (1536, 0, 1792, 512), frame)
    A.put('fedge', (1792, 0, 2048, 512), np.clip(frame * 1.25, 0, 1))
    A.put('wedge', (0, 768, 384, 1152), np.clip(wall[200:584, 200:584] * 1.3, 0, 1))
    A.put('redge', (384, 768, 768, 1152), np.clip(roof[200:584, 200:584] * 1.3, 0, 1))
    A.put('dark', (768, 768, 1152, 1152), wall[100:484, 100:484] * 0.34)
    A.put('dedge', (1152, 768, 1536, 1152), wall[100:484, 100:484] * 0.55)
    A.put('floor', (1536, 768, 1920, 1152), wall[300:684, 300:684] * 0.5)
    metal = np.clip(wall[250:506, 250:506] * np.array([1.3, 1.28, 1.25], np.float32), 0, 1)
    A.put('metal', (0, 1152, 256, 1408), metal)
    A.put('medge', (256, 1152, 512, 1408), np.clip(metal * 1.25, 0, 1))
    glass = np.zeros((64, 64, 3), np.float32) + np.array([0.86, 0.83, 0.68], np.float32)
    A.put('glass', (512, 1152, 576, 1216), glass)
    K = Kit(A)
    B = newbm()

    def box(lo, hi, ch, name='wall', edge='wedge', size=6.4):
        K.box(B, lo, hi, ch, name, edge, size)

    def rivet(p, d, r=0.035):
        """шляпка на грани, d — наружу"""
        p, d = Vector(p), Vector(d)
        K.cyl(B, p - d * 0.01, p + d * 0.022, r, 8, 'medge')

    def prism_uv(pts, x0, x1, name, edge, ch):
        w = extrude_profile(pts, 0, x0, x1)
        bevel(w, ch, 25)
        bmesh.ops.recalc_face_normals(w, faces=w.faces[:])
        w.normal_update()
        if not w.loops.layers.uv:
            w.loops.layers.uv.new('UVMap')
        axis_uv(A, w, w.faces, name, edge, 3.2)
        merge(B, w)

    # блок вокруг проёма: два простенка, перемычка и задняя часть за нишей
    box((-2.85, FY, 0.0), (-1.5, BY, 3.5), 0.03)
    box((1.5, FY, 0.0), (2.85, BY, 3.5), 0.03)
    box((-1.51, FY, 3.0), (1.51, BY, 3.5), 0.004)
    box((-1.51, 0.3, 0.0), (1.51, BY, 3.01), 0.004)
    # крыша
    box((-3.0, -1.02, 3.45), (3.0, BY, 3.9), 0.085, 'roof', 'redge')
    # ниша: задник, пол, потолок и бока тёмные
    box((-1.5, 0.25, 0.0), (1.5, 0.31, 3.0), 0.003, 'dark', 'dark', 3.2)
    box((-1.5, FY + 0.01, 0.0), (1.5, 0.27, 0.02), 0.003, 'floor', 'floor', 3.2)
    box((-1.5, FY + 0.02, 2.985), (1.5, 0.27, 3.005), 0.003, 'dark', 'dark', 3.2)
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.485, s * 1.505))
        box((x0, FY + 0.02, 0.0), (x1, 0.27, 3.0), 0.003, 'dark', 'dark', 3.2)

    if level == 2:
        # жёлтая рамка проёма
        for lo, hi in (((-1.76, FY - 0.035, 0.0), (-1.5, FY + 0.01, 3.26)), ((1.5, FY - 0.035, 0.0), (1.76, FY + 0.01, 3.26)),
                       ((-1.5, FY - 0.035, 3.0), (1.5, FY + 0.01, 3.26))):
            box(lo, hi, 0.012, 'frame', 'fedge', 3.3)
        # клёпаные листы задника
        for x0, x1 in ((-1.47, -0.02), (0.02, 1.47)):
            for z0, z1 in ((0.04, 1.38), (1.42, 2.96)):
                box((x0, 0.22, z0), (x1, 0.26, z1), 0.012, 'dark', 'dedge', 3.2)
                for x in (x0 + 0.12, x1 - 0.12):
                    for z in (z0 + 0.12, z1 - 0.12):
                        K.cyl(B, (x, 0.225, z), (x, 0.196, z), 0.032, 8, 'dedge')
        # боковые стенки со скатом и клёпаными накладками
        for s in (-1, 1):
            x0, x1 = sorted((s * 2.12, s * 2.68))
            prism_uv([(-2.25, 0.0), (FY + 0.03, 0.0), (FY + 0.03, 2.82), (-1.02, 2.82), (-2.25, 0.92)],
                     x0, x1, 'wall', 'wedge', 0.05)
            for xf, d in ((x0, -1), (x1, 1)):
                a, b = sorted((xf - d * 0.004, xf + d * 0.022))
                box((a, -1.55, 0.08), (b, FY - 0.04, 1.32), 0.008, 'wall', 'wedge', 3.2)
                for y in (-1.47, -0.87):
                    for z in (0.18, 1.22):
                        rivet((xf + d * 0.022, y, z), (d, 0, 0))
                for y, z in ((-2.13, 0.2), (-2.13, 0.78), (-0.9, 2.55), (-0.9, 1.55)):
                    rivet((xf, y, z), (d, 0, 0))
    else:
        # стальная рама проёма с заклёпками
        for lo, hi in (((-1.74, FY - 0.08, 0.0), (-1.5, FY + 0.01, 3.02)), ((1.5, FY - 0.08, 0.0), (1.74, FY + 0.01, 3.02)),
                       ((-1.82, FY - 0.085, 3.0), (1.82, FY + 0.01, 3.24))):
            box(lo, hi, 0.018, 'frame', 'fedge', 3.7)
        for x in (-1.62, 1.62):
            for z in (0.3, 1.2, 2.1, 3.12):
                rivet((x, FY - (0.085 if z > 3 else 0.08), z), (0, -1, 0), 0.05)
        # пилястры и толстые боковые стенки со скатом
        for s in (-1, 1):
            x0, x1 = sorted((s * 2.14, s * 2.74))
            box((x0, FY - 0.1, 0.0), (x1, FY + 0.01, 3.47), 0.035)
            prism_uv([(-2.25, 0.0), (FY - 0.07, 0.0), (FY - 0.07, 2.7), (-1.1, 2.7), (-2.25, 0.86)],
                     x0 + 0.04, x1 - 0.04, 'wall', 'wedge', 0.085)

    # основание фонаря на стене
    LZ, LY = 3.14, FY - (0.04 if level == 2 else 0.09)
    box((-0.27, LY - 0.035, LZ - 0.31), (0.27, FY + 0.01, LZ + 0.29), 0.03, 'metal', 'medge', 1.0)
    for x in (-0.2, 0.2):
        for z in (LZ - 0.24, LZ + 0.22):
            rivet((x, LY - 0.035, z), (0, -1, 0), 0.026)

    # фонарь в клетке (узел lamp)
    L = newbm()
    K.cyl(L, (0, LY - 0.03, LZ), (0, LY - 0.085, LZ), 0.165, 20)
    prof = [(0.125, -0.085), (0.135, -0.14), (0.125, -0.195), (0.095, -0.235), (0.05, -0.26)]
    n = 18
    rings = [[L.verts.new((r * math.cos(math.tau * i / n), LY + y, LZ + 1.1 * r * math.sin(math.tau * i / n)))
              for i in range(n)] for r, y in prof]
    gf = []
    for a, b in zip(rings, rings[1:]):
        for i in range(n):
            gf.append(L.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])))
    gf.append(L.faces.new(rings[-1]))
    bmesh.ops.recalc_face_normals(L, faces=gf)
    for f in gf:
        for loop in f.loops:
            loop[L.loops.layers.uv.active].uv = A.uv('glass', 0.5, 0.5)
    for ang in (90, 210, 330, 30, 150, 270)[:4 if level == 2 else 3]:
        a = math.radians(ang)
        u = Vector((math.cos(a), 0, 1.1 * math.sin(a)))
        pts = [u * (r + 0.014) + Vector((0, LY + y, LZ)) for r, y in prof] + [Vector((0, LY - 0.282, LZ))]
        for p, q in zip(pts, pts[1:]):
            K.cyl(L, p, q, 0.012, 6)
    for r, y in ((0.15, -0.145),):
        ring = [Vector((r * math.cos(math.tau * i / 20), LY + y, LZ + 1.1 * r * math.sin(math.tau * i / 20)))
                for i in range(21)]
        for p, q in zip(ring, ring[1:]):
            K.cyl(L, p, q, 0.013, 6)

    for v in L.verts:                                  # фонарь крупнее: как на картинке, около 0,45 м
        v.co = Vector((v.co.x * 1.35, LY - 0.03 + (v.co.y - LY + 0.03) * 1.2, LZ + (v.co.z - LZ) * 1.35))
    mat = atlas_mat(ident, A, 0.75, 0.05)
    part(B, 'Body', mat, root)
    part(L, 'lamp', mat, root, (0, LY - 0.17, LZ))
    empty('use', root, (0, -1.5, 0))
    save(ident)
