# Быстрый взгляд на собранную .blend до запекания (поток 1): игровая орто-камера и вид сзади, процедурные материалы.
# Запуск: python3 art/source/lib/blender_run.py art/source/lib/peek_blend.py -- файл.blend out=папка width=8
import bpy, sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
a = sys.argv[sys.argv.index('--') + 1:]
OPT = dict(x.split('=', 1) for x in a if '=' in x)
src = [x for x in a if '=' not in x][0]
bpy.ops.wm.open_mainfile(filepath=os.path.abspath(src))
from lib import preview as P
from mathutils import Vector
ISO = json.load(open(os.path.join(HERE, 'camera_iso.json')))
sc = bpy.context.scene
sc.render.engine = 'BLENDER_EEVEE'
sc.render.resolution_x, sc.render.resolution_y = 1000, 800
sc.view_settings.view_transform = 'Standard'
w = bpy.data.worlds.new('pk'); sc.world = w
bg = w.node_tree.nodes.get('Background') or next(n for n in w.node_tree.nodes if n.bl_idname == 'ShaderNodeBackground')
bg.inputs['Color'].default_value = (0.35, 0.5, 0.25, 1); bg.inputs['Strength'].default_value = 0.8
sun = bpy.data.objects.new('pk_sun', bpy.data.lights.new('pk_sun', 'SUN')); sc.collection.objects.link(sun)
sun.data.energy = 2.85
d = Vector(ISO['sun_dir_blender']).normalized()
sun.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
cam = bpy.data.objects.new('pk_cam', bpy.data.cameras.new('pk_cam')); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = 'ORTHO'; cam.data.ortho_scale = float(OPT.get('width', 8))
out = OPT.get('out', '/private/tmp/claude-501/s/085864068538/scratchpad/stream1/peek')
os.makedirs(out, exist_ok=True)
name = os.path.splitext(os.path.basename(src))[0]
zc = float(OPT.get('z', 1.0))
for tag, azd in (('front', ISO['azimuth_deg']), ('back', ISO['azimuth_deg'] + 180)):
    e, az = math.radians(45), math.radians(azd)
    v = Vector((math.cos(e) * math.sin(az), -math.cos(e) * math.cos(az), math.sin(e)))
    cam.location = Vector((0, 0, zc)) + v * 60
    cam.rotation_euler = (math.radians(45), 0, az)
    sc.render.filepath = os.path.join(out, '%s_%s.png' % (name, tag))
    bpy.ops.render.render(write_still=True)
print('PEEK', out)
