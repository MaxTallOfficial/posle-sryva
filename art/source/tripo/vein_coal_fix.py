"""Жила угля: растянута до size_m (ширина ×1.0826, глубина ×1.0368, высота не меняется), точка hit на передней стенке 0.91.
Правится прямо GLB (вершины и нормали), сетка, развёртка и фактура остаются как в модели.
python3 art/source/tripo/vein_coal_fix.py"""
import json, os, struct
import numpy as np

ART = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
S = np.array((1.0826, 1.0, 1.0368), np.float32)      # оси glTF: x — ширина, y — высота, z — глубина (перед +z)

data = open(f'{ART}/concept/tripo/vein_coal/vein_coal.glb', 'rb').read()
n = struct.unpack('<I', data[12:16])[0]
j = json.loads(data[20:20 + n])
blob = bytearray(data[28 + n:])
for mesh in j['meshes']:
    for prim in mesh['primitives']:
        for name in ('POSITION', 'NORMAL'):
            acc = j['accessors'][prim['attributes'][name]]
            view = j['bufferViews'][acc['bufferView']]
            assert acc['componentType'] == 5126 and view.get('byteStride', 12) == 12
            at = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
            v = np.frombuffer(blob, np.float32, acc['count'] * 3, at).reshape(-1, 3).copy()
            if name == 'POSITION':
                v *= S
                acc['min'], acc['max'] = [float(x) for x in v.min(0)], [float(x) for x in v.max(0)]
                print('SIZE', (v.max(0) - v.min(0)).round(3).tolist())
            else:
                v /= S
                v /= np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-9)
            blob[at:at + v.nbytes] = v.astype(np.float32).tobytes()
hit = next(nd for nd in j['nodes'] if nd.get('name') == 'hit')
hit['translation'] = [0, 0.7, 0.91]
head = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode()
head += b' ' * (-len(head) % 4)
out = struct.pack('<4sII', b'glTF', 2, 28 + len(head) + len(blob)) + struct.pack('<I4s', len(head), b'JSON') + head + struct.pack('<I4s', len(blob), b'BIN\0') + blob
open(f'{ART}/export/vein_coal.glb', 'wb').write(out)
print('EXPORTED vein_coal', len(out))
