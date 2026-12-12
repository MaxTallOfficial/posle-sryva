# Запекание и выгрузка construction → art/export/construction.glb (атлас 1024, нормали 512 — черновой круг).
# Запуск (из корня репозитория):
#   Blender -b art/source/construction/construction.blend --python art/source/construction/export_construction.py
#   (или python3 art/source/lib/blender_run.py art/source/construction/export_construction.py — после сборки в той же сцене)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'construction.blend')) if not bpy.data.filepath.endswith('construction.blend') else None
K.export_hq('construction', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/construction/maps')
# секция лесов — новая модель (задача 8 ревизии), иначе выгрузка вернула бы старую
import runpy
runpy.run_path(os.path.join(HERE, '..', 'tripo', 'construction_merge.py'))
