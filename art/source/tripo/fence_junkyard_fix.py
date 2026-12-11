"""Секция забора свалки fence_junkyard: собрана заново из простых тел, фактуры — с картинки (concept.png);
узлы post_l, post_r (столбы) и Body (рама со скобами); точки snap_l, snap_r.

Что было (2026-12-11, после Tripo и finish.py, fix_ru «Привязка секций», решение q-014): 3,0 × 0,93 × 2,26 м,
504 тр.: столбы и рама перекошены (секция в плане ромбом), столбы толще и выше нужного, всё одной сеткой.
Что сделано (всё заново, сетка Tripo не используется):
- столбы 0,25 × 0,25 × 1,8 м с фаской, оси на ±1,375 м (0,125 м от торцов), шаг секций 2,75 м;
  фактура бетона — с лицевой грани левого столба картинки, верх — с его торца;
- рама из квадратной трубы 6 см между внутренними гранями столбов, низ 0,18 м, верх 1,65 м, по середине глубины;
- по две скобы на внутренней грани каждого столба (0,3 и 1,5 м) с двумя болтами — в узле Body, чтобы скобы правого
  столба оставались на месте, когда post_r скрыт в ряду (там стоит post_l соседней секции);
- точки snap_l, snap_r — на осях крайних столбов, на земле.
brun.sh finish.py fence_junkyard → brun.sh fence_junkyard_fix.py IN.glb OUT.glb (IN — ради корня и материала)
"""
import bpy, bmesh, sys, os, math
import numpy as np
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b6_kit import *
from fix_kit import cbox, cyl, box

ID = 'fence_junkyard'
a = sys.argv[sys.argv.index('--') + 1:]; SRC, OUT = a[0], a[1]
root, body, _ = load(SRC, ID); mat = body.data.materials[0]
C = concept(ID)
PX, PW, H = 1.375, 0.125, 1.8                                  # ось столба, полуширина столба, высота
XI = PX - PW                                                    # внутренняя грань столба
Z0, Z1, TW = 0.18, 1.65, 0.03                                   # рама: низ, верх, полутолщина трубы

A = Atlas(1024)
A.put('post', (0, 0, 256, 1024), crop(C, 70, 260, 180, 900, 256, 1024))
A.put('ptop', (256, 0, 512, 256), crop(C, 75, 175, 185, 225, 256, 256))
A.put('bar', (256, 256, 1024, 320), rect(C, (220, 238), (990, 398), (220, 260), (990, 420), 768, 64))
A.put('brk', (256, 320, 512, 512), crop(C, 135, 305, 232, 365, 256, 192))
A.fill('bolt', (512, 320, 544, 352), np.median(crop(C, 150, 320, 170, 340, 8, 8).reshape(-1, 3), 0) * 0.8)

def post(x):
    b = newbm(); F = cbox(b, (x - PW, -PW, 0), (x + PW, PW, H), 0.015)
    for f in F:
        ax = axis_of(f)
        if ax == 'z+': A.proj(b, [f], 'ptop', lambda p: ((p.x - x + PW) / (2 * PW), (p.y + PW) / (2 * PW)))
        elif ax[0] == 'y': A.proj(b, [f], 'post', lambda p: ((p.x - x + PW) / (2 * PW), 1 - p.z / H))
        else: A.proj(b, [f], 'post', lambda p: ((p.y + PW) / (2 * PW), 1 - p.z / H))
    return b

B = newbm()
def bar(lo, hi, horiz):
    F = box(B, lo, hi)
    if horiz: A.proj(B, F, 'bar', lambda p: ((p.x + XI) / (2 * XI), 0.5 + (p.z + p.y - (lo[2] + hi[2]) / 2) / 0.14))
    else: A.proj(B, F, 'bar', lambda p: (p.z / H, 0.5 + (p.x + p.y - (lo[0] + hi[0]) / 2) / 0.14))
bar((-XI, -TW, Z0 - TW), (XI, TW, Z0 + TW), True)
bar((-XI, -TW, Z1 - TW), (XI, TW, Z1 + TW), True)
for s in (-1, 1):
    x = s * (XI - 0.035)
    bar((x - TW, -TW, Z0 + TW), (x + TW, TW, Z1 - TW), False)
    for zb in (0.3, 1.5):                                       # скоба: пластина на грани столба + хомут вокруг трубы
        x0, x1 = sorted((s * XI, s * (XI - 0.075)))
        F = box(B, (x0, -0.05, zb - 0.06), (x1, -TW, zb + 0.06)) + box(B, (x0, TW, zb - 0.06), (x1, 0.05, zb + 0.06))
        A.proj(B, F, 'brk', lambda p: ((p.x - x0) / (x1 - x0), (zb + 0.06 - p.z) / 0.12))
        for by in (-1, 1):
            r = cyl(B, (s * (XI - 0.055), -0.05, zb + by * 0.03), (s * (XI - 0.055), -0.062, zb + by * 0.03), 0.012, 6)
            F = list(r[0]) + list(r[1])
            A.proj(B, F, 'bolt', lambda p: (0.5, 0.5))
A.save(mat, f'{TRIPO}/{ID}/{ID}_tex.jpg')
build(root, mat, {'Body': (B, (0, 0, 0)), 'post_l': (post(-PX), (-PX, 0, 0)), 'post_r': (post(PX), (PX, 0, 0))},
      {'snap_l': (-PX, 0, 0), 'snap_r': (PX, 0, 0)}, OUT)
