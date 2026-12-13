"""Приёмники карт 2 и 3 уровня: ящик 0,4 × 0,2 × 0,6 строится заново ровным (сырой перекошен; у 3 уровня щель
продублирована на спине), краска — вырезки из concept.png. Точки card_slot и use, как у card_reader_1."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from batch3_kit import *
from b6_kit import concept, rect

BY0, BY1 = -0.075, 0.1                  # передняя стенка ящика и плоская спина


def begin(ident):
    root, body, bm, _ = start(ident)
    bm.free()
    for o in list(bpy.data.objects):
        if o is not root:
            bpy.data.objects.remove(o)
    return root, concept(ident)


def body_atlas(C, side_quad, k=1.0):
    """атлас 1024 с краской ящика (боковая грань картинки, TL TR BL BR) и светлой кромкой"""
    A = Atlas(1024)
    paint = np.clip(rect(C, *side_quad, 512, 768) * k, 0, 1)
    A.put('paint', (0, 0, 512, 768), paint)
    A.put('edge', (512, 0, 768, 256), np.clip(paint[100:420, 100:420] * 1.38, 0, 1))
    return A


def body(bm, A):
    slab(bm, A, (-0.2, BY0, 0.0), (0.2, BY1, 0.6), 0.024, 'paint', edge='edge')


def finish_reader(ident, root, bm, mat, slot_z, front=-0.1):
    part(bm, 'Body', mat, root)
    empty('card_slot', root, (0, front, slot_z))
    empty('use', root, (0, -0.6, 0))
    save(ident)
