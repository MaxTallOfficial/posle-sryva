# Запекание и выгрузка garage_1 → art/export/garage_1.glb: круг качества — атлас 2048, нормали 1024,
# дуги и кольца выпрямлены в ленты (garage_1/p2c_uv.py); карты-превью — во временной папке (MAPS ниже или out=…).
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/garage_1/export_garage_1.py [out=<папка карт>]
#   или: art/source/lib/brun.sh -f art/source/garage_1/garage_1.blend art/source/garage_1/export_garage_1.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_uv')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'garage_1'))
import p2c_uv as U
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(x.split('=', 1) for x in a if '=' in x)
MAPS = OPT.get('out', '/private/tmp/claude-501/s/066565979106/scratchpad/bC/maps/garage_1')
if not bpy.data.filepath.endswith('garage_1.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'garage_1.blend'))
U.export('garage_1', MAPS, glow={'GarageLamp': 'GarageLamp'})
