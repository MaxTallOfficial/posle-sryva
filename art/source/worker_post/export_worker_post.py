# Запекание и выгрузка worker_post → art/export/worker_post.glb (атлас 2048, нормали 1024 — круг качества 2026-12-06). Фонарик — отдельный материал PostLamp (янтарь «дышит», задаёт игра).
# Запуск (из корня репозитория):
#   $T/brun.sh -f art/source/worker_post/worker_post.blend art/source/worker_post/export_worker_post.py   (T — см. build_worker_post.py)
import bpy, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for _k in [k for k in sys.modules if k.split('.')[0] == 'lib']:
    del sys.modules[_k]
sys.path.insert(0, os.path.join(HERE, '..'))
from lib import build_kit as K
if not bpy.data.filepath.endswith('worker_post.blend'):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, 'worker_post.blend'))
K.export_hq('worker_post', '/private/tmp/claude-501/s/218699006980/scratchpad/bld0/worker_post/maps', glow={'PostLamp': 'PostLamp'})
