"""Обзорный лист партии: картинка и модель с четырёх сторон и под игровым углом.
art/source/lib/brun.sh art/source/tripo/batch_sheet.py ПАПКА_КАДРОВ raw|final ID…   — кадры
python3 art/source/tripo/batch_sheet.py ПАПКА_КАДРОВ ВЫХОД.png ID…                     — склейка"""
import json, math, os, sys
T = os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + '/../../concept/tripo')
AZ = [(0, 12), (90, 12), (180, 12), (270, 12), (40, 40)]
if '--' in sys.argv:
    import bpy
    from mathutils import Vector
    out, kind, *ids = sys.argv[sys.argv.index('--') + 1:]
    for n in ids:
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=f'{T}/{n}/{"raw" if kind == "raw" else n}.glb'); sc = bpy.context.scene; bpy.context.view_layer.update()
        ms = [o for o in sc.objects if o.type == 'MESH' and not o.name.startswith('Icosphere')]; P = [o.matrix_world @ v.co for o in ms for v in o.data.vertices]
        lo = Vector([min(p[i] for p in P) for i in range(3)]); hi = Vector([max(p[i] for p in P) for i in range(3)]); c = (lo + hi) / 2; L = (hi - lo).length; tr = 0
        for o in ms: o.data.calc_loop_triangles(); tr += len(o.data.loop_triangles)
        print('MODEL', json.dumps([n, [round(v, 3) for v in lo], [round(v, 3) for v in hi], tr]))
        cam = bpy.data.cameras.new('c'); cam.type = 'ORTHO'; cam.ortho_scale = L * 1.02; cam.clip_end = L * 10; cam.clip_start = L * .01; co = bpy.data.objects.new('c', cam); sc.collection.objects.link(co); sc.camera = co
        sc.render.engine = 'BLENDER_WORKBENCH'; sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.background_type = 'VIEWPORT'; sh.background_color = (.3, .3, .29)
        sc.render.resolution_x = sc.render.resolution_y = 420; sc.view_settings.view_transform = 'Standard'; sc.view_settings.exposure = 1
        for k, (a, e) in enumerate(AZ):
            a, e = math.radians(a), math.radians(e); v = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
            co.location = c + v * L * 3; co.rotation_euler = (-v).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = f'{out}/{n}_{k}.png'; bpy.ops.render.render(write_still=True)
else:
    from PIL import Image, ImageDraw, ImageFont
    d, out, *ids = sys.argv[1:]; N = 300; names = {o['id']: o['name'] for f in os.listdir(os.path.dirname(os.path.abspath(__file__)) + '/objects') for o in json.load(open(os.path.dirname(os.path.abspath(__file__)) + '/objects/' + f))}
    f = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf', 22); s = Image.new('RGB', (6 * N, len(ids) * (N + 30)), 'white'); dr = ImageDraw.Draw(s)
    for r, n in enumerate(ids):
        y = r * (N + 30); dr.text((6, y + 3), names[n] + ': слева картинка, дальше модель', fill='black', font=f)
        for k, p in enumerate([f'{T}/{n}/concept.png'] + [f'{d}/{n}_{i}.png' for i in range(5)]): s.paste(Image.open(p).convert('RGB').resize((N, N)), (k * N, y + 30))
    s.save(out)
