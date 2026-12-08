"""Общее для скриптов героев: пути, импорт мастер-модели (сырая модель Tripo) и её починка, нормировка, кадры осмотра."""
import bpy, bmesh, os, sys, math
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


def weld(ob, d=1e-5):
    bm = bmesh.new(); bm.from_mesh(ob.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d); bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6); bmesh.ops.triangulate(bm, faces=bm.faces)
    print('WELD', len(bm.faces), 'дыр', sum(e.is_boundary for e in bm.edges), 'лишних рёбер', sum(len(e.link_faces) > 2 for e in bm.edges)); bm.to_mesh(ob.data); bm.free()


def split_fingers(ob, who):
    """Tripo срастил соседние пальцы тонкими перемычками: прорезаем щели посередине между осями пальцев"""
    from hero_data import JOINTS, WEB
    J = JOINTS[who]; me = ob.data; uvn = me.uv_layers.active.name; c = verts_np(me); F = ('index', 'middle', 'ring', 'pinky')
    d = np.linalg.norm(c - (np.array(J['wrist']) * .4 + np.array(J['middle0']) * .6 + np.array((.03, 0, .02))), axis=1); vi = int(d.argmin())      # тыл кисти: чистая кожа для стенок разреза
    uv0 = next(me.uv_layers.active.data[l.index].uv[:] for l in me.loops if l.vertex_index == vi)
    def at(f, z):
        p = np.array([J[f'{f}{i}'] for i in range(3, -1, -1)]); return np.array([np.interp(z, p[:, 2], p[:, 0]), np.interp(z, p[:, 2], p[:, 1])])
    V, Q = [], []
    for k in (1, -1):
        for (a, b), web in zip(zip(F, F[1:]), WEB[who]):
            base = len(V); zs = np.linspace(web, min(J[a + '3'][2], J[b + '3'][2]) - .02, 14)
            for i, z in enumerate(zs):
                A, B = at(a, z), at(b, z); u = (B - A) / np.linalg.norm(B - A); q = np.array([-u[1], u[0]]); m = (A + B) / 2; t = .0004 + .0005 * min(i / 4, 1)
                for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)): p = m + u * t * x + q * .019 * y; V.append((p[0] * k, p[1], z))
            n = len(zs); R = [(base + 3, base + 2, base + 1, base), tuple(base + (n - 1) * 4 + j for j in range(4))]
            for i in range(n - 1):
                for j in range(4): o = base + i * 4; R.append((o + j, o + (j + 1) % 4, o + 4 + (j + 1) % 4, o + 4 + j))
            Q += R
    cm = bpy.data.meshes.new('cut'); cm.from_pydata(V, [], Q); bm = bmesh.new(); bm.from_mesh(cm); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(cm); bm.free()
    cm.materials.append(me.materials[0]); L = cm.uv_layers.new(name=uvn)
    for x in L.data: x.uv = uv0
    co = bpy.data.objects.new('cut', cm); bpy.context.scene.collection.objects.link(co); md = ob.modifiers.new('cut', 'BOOLEAN'); md.operation = 'DIFFERENCE'; md.solver = 'EXACT'; md.object = co
    bpy.context.view_layer.update(); new = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get())); ob.modifiers.clear(); ob.data = new; bpy.data.objects.remove(co); weld(ob)


def smooth_tips(ob, who):
    """бугорки на кончиках пальцев"""
    from hero_data import JOINTS
    J = JOINTS[who]; bm = bmesh.new(); bm.from_mesh(ob.data); T = [Vector(J[f + '3']) for f in ('thumb', 'index', 'middle', 'ring', 'pinky')]
    S = [(Vector(J[f'{f}{i}']), Vector(J[f'{f}{i + 1}'])) for f in ('index', 'middle', 'ring', 'pinky') for i in range(1, 3)]
    def near(p): return min((p - t).length for t in T) < .017 or min((p - a - (b - a) * min(max((p - a).dot(b - a) / (b - a).length_squared, 0), 1)).length for a, b in S) < .016      # и рваные края разреза вдоль пальцев
    vs = [v for v in bm.verts if v.co.z < J['index0'][2] and near(Vector((abs(v.co.x), v.co.y, v.co.z)))]
    for i in range(16):      # Таубин: гладит, не сжимая
        k = .5 if i % 2 == 0 else -.52; new = {v: v.co + (sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges) - v.co) * k for v in vs}
        for v, c in new.items(): v.co = c
    bm.to_mesh(ob.data); bm.free()


def drop_strand(ob, box):
    """убрать тонкую прядь перед лбом: вершины в коробке, у которых тело тоньше 6 мм"""
    from mathutils.bvhtree import BVHTree
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.normal_update(); T = BVHTree.FromBMesh(bm); dele = []
    for v in bm.verts:
        if all(a <= x <= b for x, (a, b) in zip(v.co, box)):
            h = T.ray_cast(v.co - v.normal * 1e-5, -v.normal)
            if h[0] is not None and h[3] < .006: dele.append(v)
    n = len(dele); bmesh.ops.delete(bm, geom=dele, context='VERTS'); bd = [e for e in bm.edges if e.is_boundary]; r = bmesh.ops.holes_fill(bm, edges=bd, sides=0); bmesh.ops.triangulate(bm, faces=r['faces'])
    seen, best, parts = set(), None, []      # обрывки прочь
    for v in bm.verts:
        if v in seen: continue
        st, c = [v], []; seen.add(v)
        while st:
            x = st.pop(); c.append(x)
            for e in x.link_edges:
                y = e.other_vert(x)
                if y not in seen: seen.add(y); st.append(y)
        parts.append(c)
    parts.sort(key=len, reverse=True); bmesh.ops.delete(bm, geom=[v for c in parts[1:] for v in c], context='VERTS'); print('STRAND убрано', n, 'обрывков', [len(c) for c in parts[1:]]); bm.to_mesh(ob.data); bm.free(); weld(ob)


def import_master(who):
    """сырая модель Tripo (art/concept/tripo/hero_*/raw.glb, python3 art/source/tripo/offload.py get) → один объект: рост 1,75 м, начало между ступнями на земле, лицом в −Y"""
    src = os.environ.get('HERO_RAW_' + who.upper()) or os.path.join(ROOT, 'art', 'concept', 'tripo', WHO[who], 'raw.glb')
    bpy.ops.import_scene.gltf(filepath=src)
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH']; assert len(ms) == 1, [o.name for o in ms]
    ob = ms[0]; me = ob.data; w = ob.matrix_world.copy(); ob.parent = None; me.transform(Matrix.Rotation(-math.pi / 2, 4, 'Z') @ w); ob.matrix_world = Matrix.Identity(4); weld(ob)
    for o in list(bpy.context.scene.objects):
        if o != ob: bpy.data.objects.remove(o)
    if me.has_custom_normals: me.attributes.remove(me.attributes['custom_normal'])
    c = verts_np(me); lo, hi = c.min(0), c.max(0); s = HEIGHT / float(hi[2] - lo[2])
    # начало: середина между ступнями (всё ниже 4% роста), отдельно левая и правая
    foot = c[c[:, 2] < lo[2] + 0.04 * (hi[2] - lo[2])]; mx = foot[:, 0].mean(); mid = lambda p: (p.min(0) + p.max(0)) / 2
    o = (mid(foot[foot[:, 0] > mx]) + mid(foot[foot[:, 0] <= mx])) / 2
    me.transform(Matrix.Scale(s, 4) @ Matrix.Translation((-o[0], -o[1], -lo[2])))
    split_fingers(ob, who); smooth_tips(ob, who)
    if who == 'female': drop_strand(ob, ((-.004, .0335), (-.2, -.09), (1.585, 1.672)))
    me = ob.data; me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool)); me.update(); ob.name = me.name = WHO[who] + '_master'
    c = verts_np(me); print('MASTER', who, len(me.polygons), 'lo', c.min(0).round(4), 'hi', c.max(0).round(4)); return ob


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
