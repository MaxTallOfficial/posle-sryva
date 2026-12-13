"""Жила никеля: глубина 1 м; корка по краю корыта — серебристо-жёлтый металл (цвет атласа и metallic 0,6), форма та же.
art/source/lib/brun.sh art/source/tripo/vein_nickel_fix.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from b5_kit import *

def is_crust(c):
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    return smooth(0.74, 0.80, g / (r + 1e-5)) * smooth(0.27, 0.36, c.max(-1)) * smooth(0.08, 0.16, (r - b) / (r + 1e-5))


def silver(c):
    w = is_crust(c)[..., None]
    L = lum(c)
    m = np.clip((L + (c - L) * 0.55) * 1.22 * np.array((0.99, 1.0, 0.98), np.float32), 0, 1)
    return c * (1 - w) + m * w


def metal(body, mat):
    bm = newbm(body)
    rgb = face_rgb(bm, mat)
    m2 = mat.copy()
    m2.name = 'nickel_crust'
    b = next(n for n in m2.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    for sock, v in (('Metallic', 0.6), ('Roughness', 0.38)):
        for l in list(b.inputs[sock].links):
            m2.node_tree.links.remove(l)
        b.inputs[sock].default_value = v
    body.data.materials.append(m2)
    bm.faces.index_update()
    n = 0
    for f in bm.faces:
        c = f.calc_center_median()
        r, g, bl = rgb[f.index]
        # корка: выше середины корыта, желтовато-серебристая после перекраски
        if c.z > 0.36 and g / (r + 1e-5) > 0.86 and max(r, g, bl) > 0.42:
            f.material_index = 1
            n += 1
    print('CRUST faces', n, 'of', len(bm.faces))
    bm.to_mesh(body.data)
    bm.free()


vein('vein_nickel', hit=(0.0, 0.9, 0.88), recolor=silver, after=metal)
