"""workbench_5: винт тисков — узел vise_screw (nodes_check.json, anim.md).

python3 -I art/source/tripo/workbench_5_fix.py

Правится только JSON-чанк art/export/workbench_5.glb, без Blender и перезапекания: сетка узла vise (это и есть
винт с воротком, корпус тисков в base) уходит в дочерний vise_screw, vise остаётся пустышкой на оси винта —
имя из записи не теряется. Ось вращения — локальная Z glTF, как у workbench_1. То же задано в
workbench_5/build_workbench_5.py, так что после пересборки скрипт ничего не делает."""
import json, os, struct

GLB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'export', 'workbench_5.glb')

data = open(GLB, 'rb').read()
assert data[:4] == b'glTF', 'не glb (ярлык LFS?)'
n = struct.unpack('<I', data[12:16])[0]
gltf, rest = json.loads(data[20:20 + n]), data[20 + n:]
nodes = gltf['nodes']
vise = next(x for x in nodes if x.get('name', '').endswith('.vise'))
if 'mesh' not in vise:
    print('vise_screw уже отделён')
else:
    screw = {'name': 'workbench_5.vise_screw', 'mesh': vise.pop('mesh')}
    gltf['meshes'][screw['mesh']]['name'] = screw['name']
    vise.setdefault('children', []).append(len(nodes))
    nodes.append(screw)
    chunk = json.dumps(gltf, separators=(',', ':'), ensure_ascii=False).encode()
    chunk += b' ' * (-len(chunk) % 4)
    body = struct.pack('<I4s', len(chunk), b'JSON') + chunk + rest
    open(GLB, 'wb').write(struct.pack('<4sII', b'glTF', 2, 12 + len(body)) + body)
    print('vise_screw отделён')
