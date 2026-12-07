"""Общее для скриптов героев: пути, импорт мастер-модели (FBX пользователя, не меняется), нормировка, кадры осмотра."""
import bpy, os, sys, math
import numpy as np
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
LIB = os.path.join(ROOT, 'art', 'source', 'lib')
TMP = os.environ.get('HERO_TMP', '/private/tmp/claude-501/s/632521664588/scratchpad')
HEIGHT = 1.75
WHO = {'female': 'hero_female', 'male': 'hero_male'}


def args():
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []


def wipe():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def verts_np(me):
    a = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', a); return a.reshape(-1, 3)


def import_master(who):
    """FBX → один объект: рост 1,75 м, начало между ступнями на земле, лицом в −Y, трансформы применены."""
    bpy.ops.import_scene.fbx(filepath=os.path.join(HERE, WHO[who] + '_master.fbx'), use_anim=False)
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert len(ms) == 1, [o.name for o in ms]
    ob = ms[0]; me = ob.data
    w = ob.matrix_world.copy(); ob.parent = None
    me.transform(w); ob.matrix_world = Matrix.Identity(4)
    c = verts_np(me); lo, hi = c.min(0), c.max(0)
    print('MASTER raw', who, 'lo', lo.round(4), 'hi', hi.round(4), 'height', round(float(hi[2] - lo[2]), 4))
    s = HEIGHT / float(hi[2] - lo[2])
    # начало: середина между ступнями (всё ниже 4% роста), отдельно левая и правая
    foot = c[c[:, 2] < lo[2] + 0.04 * (hi[2] - lo[2])]
    mx = foot[:, 0].mean(); L, R = foot[foot[:, 0] > mx], foot[foot[:, 0] <= mx]
    mid = lambda p: (p.min(0) + p.max(0)) / 2
    o = (mid(L) + mid(R)) / 2
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-o[0], -o[1], -lo[2])))
    me.update(); ob.name = me.name = WHO[who] + '_master'
    c = verts_np(me); print('MASTER norm scale', round(s, 4), 'lo', c.min(0).round(4), 'hi', c.max(0).round(4))
    return ob


def look(cam, loc, target, ortho):
    cam.location = loc; cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cam.data.type = 'ORTHO'; cam.data.ortho_scale = ortho


def simple_stage(res=(700, 900), bg=(0.72, 0.74, 0.70)):
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_EEVEE'; sc.eevee.taa_render_samples = 16
    sc.view_settings.view_transform = 'Standard'
    sc.render.resolution_x, sc.render.resolution_y = res
    w = bpy.data.worlds.new('w'); sc.world = w
    b = next(n for n in w.node_tree.nodes if n.bl_idname == 'ShaderNodeBackground')
    b.inputs[0].default_value = (*bg, 1); b.inputs[1].default_value = 0.7
    l = bpy.data.lights.new('sun', 'SUN'); l.energy = 2.2; l.angle = 0.05
    so = bpy.data.objects.new('sun', l); sc.collection.objects.link(so); so.rotation_euler = (math.radians(50), 0, math.radians(-35))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    return cam


def shot(cam, path, direction, target, ortho):
    d = Vector(direction).normalized()
    look(cam, Vector(target) + d * 5, target, ortho)
    bpy.context.scene.render.filepath = path; bpy.ops.render.render(write_still=True); return path


def montage(paths, cols, dst):
    sys.path.insert(0, LIB)
    ims = []
    for p in paths:
        im = bpy.data.images.load(p); a = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(a)
        ims.append(a.reshape(im.size[1], im.size[0], 4)[::-1]); bpy.data.images.remove(im)
    h, w = ims[0].shape[:2]; rows = -(-len(ims) // cols)
    out = np.ones((rows * h, cols * w, 4), np.float32)
    for i, a in enumerate(ims): out[(i // cols) * h:(i // cols + 1) * h, (i % cols) * w:(i % cols + 1) * w] = a
    im = bpy.data.images.new('m', cols * w, rows * h, alpha=True); im.pixels.foreach_set(out[::-1].ravel())
    im.filepath_raw = dst; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im); print('SHOT', dst)
