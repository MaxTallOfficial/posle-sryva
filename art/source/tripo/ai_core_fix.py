"""ai_core — ядро ИИ. У Tripo вместо шара сплющенный диск с пустой спиной, поэтому построено заново: две половины
шара 4 м с зазором 0,2 м — узлы half_l, half_r; на левой оранжевая дуга шириной 1 м, на правой красная щель
высотой 1,33 м. Цвета — с модели и картинки."""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch1_kit import *

m = Model('ai_core')
T = Tex(m.ident)
T.solid('shell', (0.165, 0.175, 0.195), 0.022, 512, 512, 14)
T.solid('cut', (0.235, 0.235, 0.245), 0.02, 128, 128)
T.solid('cutin', (0.12, 0.122, 0.135), 0.015, 128, 128)
T.solid('orange', (0.86, 0.55, 0.22), 0.04)
T.solid('red', (0.50, 0.11, 0.09), 0.04)
m.textures(T, rough=0.35)
R, C = 2.0, Vector((0, 0, 2.0))
SEG, RING = 56, 18


def half(side):
    """side −1 — левая: сфера, обрезанная плоскостью x = side·0,1, срез закрыт кольцом и диском"""
    bm = new_bm()
    tmax = math.acos(0.1 / R)
    rings = []
    for i in range(1, RING + 1):
        t = tmax * i / RING
        rings.append([bm.verts.new(C + Vector((side * R * math.cos(t), R * math.sin(t) * math.cos(a), R * math.sin(t) * math.sin(a))))
                      for a in (math.tau * k / SEG for k in range(SEG))])
    pole = bm.verts.new(C + Vector((side * R, 0, 0)))
    for k in range(SEG):
        bm.faces.new((pole, rings[0][k], rings[0][(k + 1) % SEG]))
    for a, b in zip(rings, rings[1:]):
        for k in range(SEG):
            bm.faces.new((a[k], b[k], b[(k + 1) % SEG], a[(k + 1) % SEG]))
    fixn(bm)
    mapuv(bm, m.R, 'shell', lambda co, n: (abs(math.atan2(co.z - 2, co.y)) / math.pi, math.acos(max(-1, min(1, side * co.x / R))) / math.pi * 2))
    m.add(bm, to='half_l' if side < 0 else 'half_r')
    # срез: фаска-кольцо и утопленный диск
    r = R * math.sin(tmax)
    x = side * 0.1
    for name, loop in (('cut', [(x, r), (x, r - 0.16), (x + side * 0.05, r - 0.2)]), ('cutin', [(x + side * 0.05, r - 0.2)])):
        bm = new_bm()
        L = [[bm.verts.new(C + Vector((xx, rr * math.cos(math.tau * k / SEG), rr * math.sin(math.tau * k / SEG))))
              for k in range(SEG)] for xx, rr in loop]
        if len(L) > 1:
            for a, b in zip(L, L[1:]):
                for k in range(SEG):
                    bm.faces.new((a[k], a[(k + 1) % SEG], b[(k + 1) % SEG], b[k]))
        else:
            bm.faces.new(L[0])
        bm.normal_update()
        for f in bm.faces:
            if f.normal.x * -side < 0:
                f.normal_flip()
        bm.normal_update()
        mapuv(bm, m.R, name, lambda co, n: (0.5 + co.y / 4, 0.5 - (co.z - 2) / 4))
        m.add(bm, to='half_l' if side < 0 else 'half_r')


def on_ball(x, z, lift):
    y = -math.sqrt(max(R * R - x * x - (z - 2) ** 2, 0.01))
    n = Vector((x, y, z - 2)).normalized()
    return C + n * (R + lift), n


def strip(pts, w, tex, to):
    S = [on_ball(x, z, 0.0) for x, z in pts]
    bm = sweep([p for p, n in S], [(-w / 2, -0.03), (w / 2, -0.03), (w * 0.36, 0.07), (-w * 0.36, 0.07)], up=lambda i: S[i][1])
    m.add(bm, tex, to=to)


m.node('half_l', (-1.0, 0, 2.0))
m.node('half_r', (1.0, 0, 2.0))
half(-1)
half(1)
cx, cz, r = -1.04, 1.95, 0.43
arc = [(cx - r, cz - 0.1)] + [(cx - r * math.cos(math.pi * k / 16), cz + r * math.sin(math.pi * k / 16)) for k in range(17)] + [(cx + r, cz - 0.1)]
strip(arc, 0.14, 'orange', 'half_l')
strip([(0.66, 1.17 + 1.33 * k / 12) for k in range(13)], 0.13, 'red', 'half_r')
m.export(angle=35)
