"""Лист для проверки модели.
python3 art/source/tripo/review_sheet.py ID МОДЕЛЬ.glb ВЫХОД.png
Верхний ряд: концепт | модель теми же четырьмя видами (перед, правый бок / зад, левый бок) | игровая камера.
Нижний ряд: справа-сзади | слева-спереди | слева-сзади, чёрно-белое, цвет текстуры без света, размер в игре (128, 64, 40 точек).
Печатает размеры против size_m, треугольники против бюджета, узлы, точки и карты."""
import glob, json, os, subprocess, sys, tempfile
from faces import face_limit

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(f'{HERE}/../../..')
FACES = {'building': 11000, 'structure': 10000, 'tool': 4000, 'melee': 4000, 'gun': 8000, 'small': 2000, 'medfood': 3000, 'pack': 4000,
         'vehicle': 18000, 'machine': 10000, 'boss': 30000, 'prop': 4000, 'nature': 3000}
BL = r'''
import bpy, sys, math, json
from mathutils import Vector
glb, out, el0 = sys.argv[sys.argv.index('--')+1:][:3]; el0 = float(el0)
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=glb)
sc = bpy.context.scene; bpy.context.view_layer.update()
ms = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]
P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo+hi)/2; L = (hi-lo).length
tr = 0
for o in ms: o.data.calc_loop_triangles(); tr += len(o.data.loop_triangles)
print('INFO ' + json.dumps(dict(size=[round(v, 3) for v in hi-lo], low=round(lo.z, 3), tris=tr, meshes=[o.name for o in ms],
      empties=[o.name for o in sc.objects if o.type == 'EMPTY'], clips=[a.name for a in bpy.data.actions],
      images=[[i.name[:24], *i.size] for i in bpy.data.images if i.size[0]])))
cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = L*1.02; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
cam.clip_end = L*10
sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.background_type = 'VIEWPORT'; sh.background_color = (.3, .3, .29)
sc.render.resolution_x = sc.render.resolution_y = 720; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 1
for k, (az, el) in enumerate([(0, el0), (90, el0), (180, el0), (270, el0), (45, 45), (135, 45), (315, 45), (225, 45), (45, 45)]):
    if k == 8: sh.light = 'FLAT'; sc.view_settings.exposure = 0; sh.background_color = (.6, .6, .58)
    a, e = math.radians(az), math.radians(el); v = Vector((math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)))
    co.location = c + v*L*3; co.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{out}/{k}.png'; bpy.ops.render.render(write_still=True)
'''


def main():
    from PIL import Image, ImageDraw
    ident, model, out = sys.argv[1], os.path.abspath(sys.argv[2]), os.path.abspath(sys.argv[3])
    o = next(o for f in glob.glob(f'{HERE}/objects/*.json') for o in json.load(open(f, encoding='utf-8')) if o['id'] == ident)
    if os.path.getsize(model) < 1000: sys.exit('Это ярлык LFS: сначала offload.py get ' + sys.argv[2])
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/b.py', 'w').write(BL)
        r = subprocess.run([f'{ROOT}/art/source/lib/brun.sh', f'{t}/b.py', model, t, '0' if o['kind'] in ('tool', 'melee', 'gun') else '25'], capture_output=True, text=True)
        line = next((x for x in r.stdout.splitlines() if x.startswith('INFO ')), None)
        if not line: sys.exit(r.stdout[-1500:] + r.stderr[-1500:])
        i = json.loads(line[5:]); v = [Image.open(f'{t}/{k}.png').convert('RGB') for k in range(9)]
    W = Image.new('RGB', (2160, 1440), (153, 153, 148)); d = ImageDraw.Draw(W)
    cp = f'{ROOT}/art/concept/tripo/{ident}/concept.png'
    if os.path.exists(cp) and os.path.getsize(cp) > 1000:
        c = Image.open(cp).convert('RGB'); c.thumbnail((720, 720)); W.paste(c, (0, 0))
    else: d.text((20, 20), 'no concept.png', fill='black')
    for k in range(4): W.paste(v[k].resize((360, 360)), (720 + k % 2 * 360, k // 2 * 360))
    W.paste(v[4], (1440, 0)); W.paste(v[5], (0, 720)); W.paste(v[6], (720, 720))
    g = v[4].resize((360, 360)); W.paste(v[7].resize((360, 360)), (1440, 720)); W.paste(g.convert('L').convert('RGB'), (1800, 720)); W.paste(v[8].resize((360, 360)), (1440, 1080))
    for k, px in enumerate((128, 64, 40)): W.paste(v[4].resize((px, px), Image.LANCZOS), (1840 + [0, 150, 236][k], 1190))
    W.save(out)
    want, b = o.get('size_m'), face_limit(o)
    print('размер модели', i['size'], '| нужен', want)
    if want and all(want):
        m = max(range(3), key=lambda k: want[k]); k = i['size'][m] / want[m] or 1
        print('доли (модель / нужно):', [f"{i['size'][n] / k:.2f} / {want[n]:g} м" for n in range(3)], '| при сырой модели оси X и Y могут быть переставлены')
    print('низ модели по высоте', i['low'], '| треугольников', i['tris'], 'из', b, '— ПЕРЕБОР' if i['tris'] > b * 1.2 else '')
    print('узлы', i['meshes']); print('точки', i['empties']); print('клипы', i['clips']); print('карты', i['images'])
    print('нужны узлы', [m['node'] for m in o.get('moving', [])], '| точки', o.get('points', [])); print('лист', out)


main()
