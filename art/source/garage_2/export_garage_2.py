# Запекание и выгрузка garage_2 → art/export/garage_2.glb: круг качества — атлас 2048, нормали 1024,
# дуги и кольца выпрямлены в ленты (garage_1/p2c_uv.py); карты-превью — во временной папке (MAPS ниже или out=…).
# Запуск (из корня репозитория; Blender — только через общую очередь):
#   art/source/lib/brun.sh art/source/garage_2/export_garage_2.py [out=<папка карт>]
#   или: art/source/lib/brun.sh -f art/source/garage_2/garage_2.blend art/source/garage_2/export_garage_2.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] in ('lib', 'p2c_uv')]:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'garage_1'))
import p2c_uv as U
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OPT = dict(x.split('=', 1) for x in a if '=' in x)
MAPS = OPT.get('out', '/private/tmp/claude-501/s/066565979106/scratchpad/bC/maps/garage_2')
if not bpy.data.filepath.endswith('garage_2.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'garage_2.blend'))
U.export('garage_2', MAPS, glow={'Garage2Lamp': 'Garage2Lamp', 'Garage2Mod': 'Garage2Mod'})
