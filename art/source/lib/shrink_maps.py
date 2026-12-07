"""Ужать в готовых .glb то, что почти пусто: нормали до 512, свечение до 512 (1024, если горит больше 3 % карты).
Цвет не трогается, перезапекания нет. Запуск (обычный Python с PIL и numpy):
    python3 art/source/lib/shrink_maps.py art/export/<модель>.glb [...]"""
import io, json, struct, sys
import numpy as np
from PIL import Image

NSIZE, ESIZE, ESIZE_BIG, LIT_BIG = 512, 512, 1024, 0.03


def read(p):
    d = open(p, 'rb').read()
    n = struct.unpack('<I', d[12:16])[0]
    j = json.loads(d[20:20 + n])
    o = 20 + n
    bl = struct.unpack('<I', d[o:o + 4])[0]
    return j, d[o + 8:o + 8 + bl]


def write(p, j, b):
    js = json.dumps(j, separators=(',', ':'), ensure_ascii=False).encode()
    js += b' ' * (-len(js) % 4)
    b += b'\0' * (-len(b) % 4)
    open(p, 'wb').write(b'glTF' + struct.pack('<II', 2, 28 + len(js) + len(b)) + struct.pack('<I', len(js)) + b'JSON' + js
                        + struct.pack('<I', len(b)) + b'BIN\0' + b)


def shrink(p):
    j, b = read(p)
    role = {}
    for m in j.get('materials', []):
        for k, t in (('n', m.get('normalTexture')), ('e', m.get('emissiveTexture'))):
            if t:
                role[j['textures'][t['index']]['source']] = k
    new = {}
    for i, k in role.items():
        img = j['images'][i]
        bv = j['bufferViews'][img['bufferView']]
        raw = b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']]
        im = Image.open(io.BytesIO(raw)).convert('RGB')
        if k == 'n':
            size = NSIZE
        else:
            size = ESIZE_BIG if np.mean(np.asarray(im).max(axis=2) > 12) > LIT_BIG else ESIZE
        if im.width <= size:
            continue
        sm = im.resize((size, size * im.height // im.width), Image.BOX)
        if k == 'n':                                    # после усреднения вернуть единичную длину нормали
            a = np.asarray(sm).astype(np.float64) / 127.5 - 1
            a /= np.maximum(np.linalg.norm(a, axis=2, keepdims=True), 1e-6)
            sm = Image.fromarray(np.clip((a + 1) * 127.5 + 0.5, 0, 255).astype(np.uint8))
        out = io.BytesIO()
        sm.save(out, 'PNG', optimize=True)
        new[img['bufferView']] = out.getvalue()
        img['mimeType'] = 'image/png'
        print('  %s: %s %d → %d' % (p.split('/')[-1], 'нормали' if k == 'n' else 'свечение', im.width, sm.width))
    if not new:
        return False
    buf = bytearray()
    for idx, bv in enumerate(j['bufferViews']):          # буфер собирается заново: длины картинок изменились
        data = new.get(idx, b[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + bv['byteLength']])
        buf += b'\0' * (-len(buf) % 4)
        bv['byteOffset'], bv['byteLength'] = len(buf), len(data)
        buf += data
    buf += b'\0' * (-len(buf) % 4)
    j['buffers'][0]['byteLength'] = len(buf)
    write(p, j, bytes(buf))
    return True


if __name__ == '__main__':
    for path in sys.argv[1:]:
        shrink(path)
