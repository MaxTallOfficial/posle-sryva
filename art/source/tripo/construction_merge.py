#!/usr/bin/env python3
"""Задача 8 ревизии (2026-12-13): игра берёт леса из общего construction.glb, поэтому секция construction_scaffold
в нём заменяется новой из construction_scaffold.glb (её делает construction_scaffold_fix.py). Куча и тент не меняются.
Повторяемо; export_construction.py вызывает это после выгрузки: python3 construction_merge.py"""
import json, struct, pathlib

EXPORT = pathlib.Path(__file__).resolve().parents[2] / 'export'
NODE = 'construction_scaffold.base'


def read(path):
    raw = path.read_bytes()
    size = struct.unpack('<I', raw[12:16])[0]
    return json.loads(raw[20:20 + size]), raw[20 + size + 8:]


def view_bytes(j, data, i):
    v = j['bufferViews'][i]
    return data[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]


dst, dbin = read(EXPORT / 'construction.glb')
src, sbin = read(EXPORT / 'construction_scaffold.glb')
# всё из новой секции дописываем в конец списков, потом выкидываем то, на что никто не ссылается
blobs = {('d', i): view_bytes(dst, dbin, i) for i in range(len(dst['bufferViews']))}
views = [dict(v, _k=('d', i)) for i, v in enumerate(dst['bufferViews'])]
base = {k: len(dst.get(k, [])) for k in ('bufferViews', 'accessors', 'images', 'samplers', 'textures', 'materials')}
for i, v in enumerate(src['bufferViews']):
    blobs[('s', i)] = view_bytes(src, sbin, i)
    views.append(dict(v, _k=('s', i)))
dst['bufferViews'] = views
for a in src['accessors']:
    dst['accessors'].append(dict(a, bufferView=a['bufferView'] + base['bufferViews']))
for im in src['images']:
    dst['images'].append(dict(im, bufferView=im['bufferView'] + base['bufferViews']))
dst.setdefault('samplers', []).extend(src.get('samplers', []))
for t in src['textures']:
    t = dict(t, source=t['source'] + base['images'])
    if 'sampler' in t:
        t['sampler'] += base['samplers']
    dst['textures'].append(t)


def textures_of(material):
    """Все ссылки на текстуры в материале."""
    if isinstance(material, dict):
        for k, v in material.items():
            if k.endswith('Texture') and isinstance(v, dict):
                yield v
            yield from textures_of(v)


for m in src['materials']:
    m = json.loads(json.dumps(m))
    for t in textures_of(m):
        t['index'] += base['textures']
    dst['materials'].append(m)

old = next(n for n in dst['nodes'] if n.get('name') == NODE)
new = next(n for n in src['nodes'] if n.get('name') == NODE)
mesh = json.loads(json.dumps(src['meshes'][new['mesh']]))
for p in mesh['primitives']:
    p['attributes'] = {k: v + base['accessors'] for k, v in p['attributes'].items()}
    p['indices'] += base['accessors']
    p['material'] += base['materials']
dst['meshes'][old['mesh']] = mesh


def compact(name, used):
    """Оставить только used; вернуть старый номер -> новый."""
    order = sorted(used)
    dst[name] = [dst[name][i] for i in order]
    return {o: n for n, o in enumerate(order)}


prims = [p for m in dst['meshes'] for p in m['primitives']]
mats = compact('materials', {p['material'] for p in prims})
for p in prims:
    p['material'] = mats[p['material']]
accs = compact('accessors', {i for p in prims for i in [p['indices'], *p['attributes'].values()]})
for p in prims:
    p['indices'] = accs[p['indices']]
    p['attributes'] = {k: accs[v] for k, v in p['attributes'].items()}
refs = [t for m in dst['materials'] for t in textures_of(m)]
texs = compact('textures', {t['index'] for t in refs})
for t in refs:
    t['index'] = texs[t['index']]
imgs = compact('images', {t['source'] for t in dst['textures']})
smps = compact('samplers', {t['sampler'] for t in dst['textures'] if 'sampler' in t})
for t in dst['textures']:
    t['source'] = imgs[t['source']]
    if 'sampler' in t:
        t['sampler'] = smps[t['sampler']]
used = compact('bufferViews', {x['bufferView'] for x in dst['accessors'] + dst['images']})
out = bytearray()
for v in dst['bufferViews']:
    data = blobs[v.pop('_k')]
    out += b'\0' * (-len(out) % 4)
    v['buffer'], v['byteOffset'], v['byteLength'] = 0, len(out), len(data)
    out += data
for x in dst['accessors'] + dst['images']:
    x['bufferView'] = used[x['bufferView']]
out += b'\0' * (-len(out) % 4)
dst['buffers'] = [{'byteLength': len(out)}]
body = json.dumps(dst, ensure_ascii=False, separators=(',', ':')).encode()
body += b' ' * (-len(body) % 4)
total = 12 + 8 + len(body) + 8 + len(out)
(EXPORT / 'construction.glb').write_bytes(struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<I4s', len(body), b'JSON')
                                          + body + struct.pack('<I4s', len(out), b'BIN\0') + bytes(out))
print('construction.glb', total, 'материалы', [m['name'] for m in dst['materials']])
