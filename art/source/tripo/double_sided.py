"""Двусторонние материалы в .glb без пересборки: в JSON-части у каждого материала doubleSided = true.

Сетки Tripo — тонкие оболочки и осколки с перевёрнутыми гранями; при одностороннем материале сквозь них виден фон.
python3 double_sided.py A.glb [B.glb …] — правит файлы на месте, печатает, сколько материалов исправлено.
"""
import json, struct, sys

for p in sys.argv[1:]:
    b = open(p, 'rb').read()
    assert b[:4] == b'glTF', p
    n = struct.unpack_from('<I', b, 12)[0]
    js = json.loads(b[20:20 + n]); rest = b[20 + n:]
    fixed = 0
    for m in js.get('materials', []):
        if not m.get('doubleSided'): m['doubleSided'] = True; fixed += 1
    if not fixed: print('ok', p); continue
    out = json.dumps(js, separators=(',', ':')).encode()
    out += b' ' * (-len(out) % 4)
    body = struct.pack('<II', len(out), 0x4E4F534A) + out + rest
    open(p, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + len(body)) + body)
    print('fixed', fixed, p)
