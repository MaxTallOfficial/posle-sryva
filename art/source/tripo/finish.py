"""Сырая модель Tripo → игровая: поворот, размер, начало координат, точки, GLB. Настройки вещей — finish.json.
art/source/lib/brun.sh art/source/tripo/finish.py ID…     raw.glb → <id>.glb в art/concept/tripo/<id>/"""
import bpy, json, math, os, sys
import subprocess, tempfile
from mathutils import Matrix, Vector
def local(path):
    """Выгруженная модель (ярлык git-lfs) разворачивается копией во временную папку."""
    with open(path, 'rb') as f:
        head = f.read(200)
    if not head.startswith(b'version https://git-lfs'):
        return path
    full = os.path.join(tempfile.mkdtemp(), os.path.basename(path))
    with open(full, 'wb') as f:
        subprocess.run(['git', '-C', os.path.dirname(path), 'lfs', 'smudge'], input=head, stdout=f, check=True)
    return full


H = os.path.dirname(os.path.abspath(__file__)); T = os.path.abspath(H + '/../../concept/tripo'); CFG = json.load(open(H + '/finish.json'))
for ident in sys.argv[sys.argv.index('--') + 1:]:
    c = CFG[ident]; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=local(f'{T}/{ident}/raw.glb')); bpy.context.view_layer.update()
    ms = [o for o in bpy.context.scene.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
    W = {o: o.matrix_world.copy() for o in ms}; R = Matrix.Rotation(math.radians(c['rot']), 4, 'Z')
    if 'down' in c: R = R @ Vector(c['down']).rotation_difference(Vector((0, 0, -1))).to_matrix().to_4x4()   # выровнять наклон сырой модели
    for o in ms: o.parent = None; o.matrix_world = Matrix(); o.data.transform(R @ W[o])
    V = lambda: [v.co.copy() for o in ms for v in o.data.vertices]
    def box(P): return Vector([min(p[i] for p in P) for i in range(3)]), Vector([max(p[i] for p in P) for i in range(3)])
    lo, hi = box(V()); a, m = c['size']; i = 'xyz'.index(a); k = m / (hi[i] - lo[i])
    for o in ms: o.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))))
    P = V(); lo, hi = box(P); pts = {n: Vector(p) for n, p in c.get('xyz', {}).items()}
    E = [(o.data.vertices[e.vertices[0]].co.copy(), o.data.vertices[e.vertices[1]].co.copy()) for o in ms for e in o.data.edges]
    for n, s in c.get('points', {}).items():
        if s == 'min_y': pts[n] = min(P, key=lambda p: p.y)
        elif s == 'max_z': pts[n] = max(P, key=lambda p: p.z)
        else:  # центр сечения на этой высоте
            z = hi.z * s; Q = [p.lerp(q, (z - p.z) / (q.z - p.z)) for p, q in E if (p.z - z) * (q.z - z) < 0]; l, h = box(Q); pts[n] = (l + h) / 2
    if c.get('origin'):
        s = pts[c['origin']].copy()
        for o in ms: o.data.transform(Matrix.Translation(-s))
        pts = {n: p - s for n, p in pts.items()}
    for o in list(bpy.context.scene.objects):
        if o not in ms: bpy.data.objects.remove(o)
    link = bpy.context.scene.collection.objects.link; root = bpy.data.objects.new(ident, None); link(root)
    for j, o in enumerate(ms): o.name = 'Body' if len(ms) == 1 else f'Body_{j}'; o.parent = root
    for n, p in pts.items(): e = bpy.data.objects.new(n, None); link(e); e.parent = root; e.location = p
    for m in bpy.data.materials: m.use_backface_culling = False   # двусторонние: сквозь тонкие оболочки Tripo не просвечивает
    bpy.ops.export_scene.gltf(filepath=f'{T}/{ident}/{ident}.glb', export_format='GLB', export_yup=True, export_image_format='AUTO')
    print('FINISHED', ident, [round(v, 3) for v in hi - lo], {n: [round(v, 3) for v in p] for n, p in pts.items()})
