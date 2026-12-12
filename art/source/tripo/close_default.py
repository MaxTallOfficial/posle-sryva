#!/usr/bin/env python3
"""Задача 8 ревизии (2026-12-13): в файле дверцы и крышки закрыты, открывает их игра. Повторяемая правка готовых GLB
(та же стоит в stash_kit.finish и wardrobe_*_fix.py): python3 close_default.py
- wardrobe_1..3: поворот узлов door_* убран (правая створка была приоткрыта);
- stash_box_1..3: поворот узла lid убран; цепь lid_chain и стойка lid_stay натянуты под открытую крышку, у закрытого
  ящика спрятаны масштабом 0,001 — открывая крышку, игра возвращает масштаб 1."""
import json, struct, pathlib

EXPORT = pathlib.Path(__file__).resolve().parents[2] / 'export'
HIDDEN = ('lid_chain', 'lid_stay')

for key in ('wardrobe_1', 'wardrobe_2', 'wardrobe_3', 'stash_box_1', 'stash_box_2', 'stash_box_3'):
    path = EXPORT / f'{key}.glb'
    raw = path.read_bytes()
    size = struct.unpack('<I', raw[12:16])[0]
    j, rest = json.loads(raw[20:20 + size]), raw[20 + size:]
    done = []
    for n in j['nodes']:
        name = n.get('name', '').split('.')[-1]
        if (name.startswith('door_') and 'mesh' in n or name == 'lid') and n.pop('rotation', None):
            done.append(name)
        if name in HIDDEN and n.get('scale') != [0.001] * 3:
            n['scale'] = [0.001] * 3
            done.append(name)
    if not done:
        continue
    body = json.dumps(j, ensure_ascii=False, separators=(',', ':')).encode()
    body += b' ' * (-len(body) % 4)
    total = 12 + 8 + len(body) + len(rest)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<I4s', len(body), b'JSON') + body + rest)
    print(key, done)
