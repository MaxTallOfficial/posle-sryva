# Клипы движений Tripo (glb только со скелетом mixamo) → motion/<кто>.npz: повороты костей от стойки покоя в осях мира, 30 к/с.
#   art/source/lib/brun.sh art/source/hero/mocap_read.py female ПАПКА_С_GLB
# Скелет Tripo построен по нашей же сетке в той же стойке, поэтому поворот «от покоя» переносится на наши кости как есть.
import bpy, sys, os, glob
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hero_common import args, HERE
MAP = {'hips': 'Hips', 'spine': 'Spine1', 'chest': 'Spine2', 'neck': 'Neck', 'head': 'Head'}
for s, S in (('L', 'Left'), ('R', 'Right')):
    MAP.update({f'{a}.{s}': S + b for a, b in (('shoulder', 'Shoulder'), ('upper_arm', 'Arm'), ('forearm', 'ForeArm'), ('hand', 'Hand'), ('thigh', 'UpLeg'), ('shin', 'Leg'), ('foot', 'Foot'), ('toe', 'ToeBase'))})
who, src = args()[:2]; out = {}
for path in sorted(glob.glob(os.path.join(src, '*.glb'))):
    n = os.path.basename(path)[:-4]
    if n.startswith('rig'): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; bpy.ops.import_scene.gltf(filepath=path)
    a = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); ac = bpy.data.actions[0]; f0, f1 = (int(round(x)) for x in ac.frame_range); W = a.matrix_world
    bn = {b.name.split(':')[-1]: b.name for b in a.data.bones}; rest = {k: np.array((W @ a.data.bones[bn[v]].matrix_local).to_3x3().normalized()) for k, v in MAP.items()}
    R = np.zeros((f1 - f0 + 1, len(MAP), 3, 3)); P = np.zeros((f1 - f0 + 1, len(MAP), 3))
    for i, f in enumerate(range(f0, f1 + 1)):
        sc.frame_set(f)
        for j, (k, v) in enumerate(MAP.items()): m = W @ a.pose.bones[bn[v]].matrix; R[i, j] = np.array(m.to_3x3().normalized()) @ rest[k].T; P[i, j] = m.translation
    out[n + '/R'] = R.astype(np.float32); out[n + '/P'] = P.astype(np.float32); print('CLIP', who, n, len(R), 'кадров')
    out['rest'] = np.array([W @ a.data.bones[bn[v]].head_local for v in MAP.values()], np.float32)
out['bones'] = np.array(list(MAP)); d = os.path.join(HERE, 'motion'); os.makedirs(d, exist_ok=True); np.savez_compressed(os.path.join(d, who + '.npz'), **out); print('SAVED', os.path.getsize(os.path.join(d, who + '.npz')))
