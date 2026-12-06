# Запекание и выгрузка worker_post → art/export/worker_post.glb (атлас 1024, нормали 512 — черновой круг). Фонарик — отдельный материал PostLamp (янтарь «дышит», задаёт игра).
# Запуск (из корня репозитория):
#   python3 art/source/lib/blender_run.py art/source/worker_post/export_worker_post.py
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import kit_p1 as KP
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'worker_post.blend'))
KP.export('worker_post', glow={'PostLamp': 'PostLamp'}, fast_pack=False)
