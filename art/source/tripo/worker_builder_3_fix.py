"""worker_builder_3: всё одним куском и на 15–16 % крупнее. Гусеницы Track_L/R, стрела Arm_1 → рукоять Arm_2 →
ковш Bucket (цилиндры едут со своими звеньями), голова HeadPivot; гнездо батареи (у модели его не было) построено
на задней стенке ящика; BucketTip; габарит 1,3 × 2,4 × 2,0.
art/source/lib/brun.sh art/source/tripo/worker_builder_3_fix.py"""
import os, sys
import bpy, bmesh
from mathutils import Matrix, Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fix56_workers as W
from fix56_kit import node, scale_all
from worker_kit import slot_box, strays

ID = 'worker_builder_3'
start, done = W.start, W.done
SLOT = Vector((-0.02, 1.2, 0.9))


def centred(ident):
    """сырая модель смещена вбок на 7 см — гусеницы должны стоять симметрично"""
    root, body, bm, mat = start(ident)
    bm.transform(Matrix.Translation((-0.07, 0, 0)))
    return root, body, bm, mat


def finish(ident):
    def uvat(name, p):
        me = bpy.data.objects[name].data
        lp = min(range(len(me.loops)), key=lambda i: (me.vertices[me.loops[i].vertex_index].co
                                                     + bpy.data.objects[name].location - Vector(p)).length)
        return me.uv_layers.active.data[lp].uv.copy()

    like = bmesh.new()
    like.from_mesh(bpy.data.objects['Body'].data)
    steel, dark = uvat('Track_L', (-0.6, 0.0, 0.5)), uvat('Track_L', (-0.45, -0.3, 0.1))
    B = slot_box(like, SLOT + Vector((-0.12, -0.03, -0.11)), SLOT + Vector((0.12, 0.055, 0.11)), 0.028, '+y',
                 steel, dark)
    bmesh.ops.triangulate(B, faces=B.faces[:])
    node(B, 'Details', [bpy.data.objects['Body'].data.materials[0]], bpy.data.objects[ID], SLOT)
    bpy.context.view_layer.update()
    scale_all(sx=0.866, sy=0.871)
    done(ident)


box_split = W.bsplit


def split_part(bm, lo, hi, sides, name=''):
    """гусеницы выше 0,53 (грунтозацепы) не коробкой: сзади на этой высоте уже ящик шасси"""
    if not name.startswith('Track'):
        return box_split(bm, lo, hi, sides, name)
    s = -1 if name == 'Track_L' else 1
    near = lambda c: s * c.x > 0.25
    planes = [((s * 0.335, 0, 0), (1, 0, 0), lambda c: near(c) and c.z < 0.65 and abs(c.x - s * 0.335) < 0.07),
              ((0, 0, 0.59), (0, 0, 1), lambda c: near(c) and abs(c.z - 0.59) < 0.05 and c.y < 1.2),
              ((0, 1.15, 0), (0, 1, 0), lambda c: near(c) and 0.45 < c.z < 0.65 and abs(c.y - 1.15) < 0.07),
              ((0, 0, 0.50), (0, 0, 1), lambda c: near(c) and abs(c.z - 0.50) < 0.05 and c.y > 1.08)]
    return W.split(bm, lambda c: s * c.x > 0.335 and c.z < 0.59 and (c.z < 0.50 or c.y < 1.15), planes, name)


plane_split = W.split


def split_bucket(bm, pred, planes=(), name=''):
    """у ковша нижняя граница отбора — тоже ровным резом, иначе на рукояти остаётся незакрытая петля"""
    if name == 'Bucket':
        planes = [((0, 0, 0.68), (0, 0, 1), lambda c: c.y < -0.5 and abs(c.z - 0.68) < 0.08)] + list(planes)
    return plane_split(bm, pred, planes, name)


cap_all = W.capall


def cap_parts(parts):
    strays(parts, 60)                       # обрывки по краям резов уходят в соседнюю часть
    cap_all(parts)


W.start, W.done, W.bsplit, W.split, W.capall = centred, finish, split_part, split_bucket, cap_parts
W.builder(ID, track_x=0.335, track_z=0.59, B=(0, 0.15, 0.82), E=(0, 0.06, 1.50), K=(0, -0.93, 0.70),
          arm_box=(-0.45, -0.06, 0.66, 0.30, 0.86, 0.30), head_lo=(-0.45, 0.33, 1.50), head_hi=(0.6, 1.2, 2.1),
          slot=SLOT + Vector((0, 0.02, 0)), tip=(0, -1.39, 0.08))
