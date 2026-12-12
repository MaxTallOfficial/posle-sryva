#!/usr/bin/env python3
"""Задача 8 ревизии (2026-12-13): в пакете items_p1b точка «нижняя кромка диска» называлась так же, как узел диска
(disc), и игра могла взять пустышку вместо сетки. Точка теперь disc_edge. Повторяемо, правится только JSON внутри GLB;
export_items_p1b.py вызывает это после выгрузки: python3 tool_cutter_1_fix.py"""
import json, struct, pathlib

path = pathlib.Path(__file__).resolve().parents[2] / 'export' / 'items_p1b.glb'
raw = path.read_bytes()
size = struct.unpack('<I', raw[12:16])[0]
j, rest = json.loads(raw[20:20 + size]), raw[20 + size:]
done = [n for n in j['nodes'] if n.get('name', '').startswith('tool_cutter_1.disc') and 'mesh' not in n
        and n['name'] != 'tool_cutter_1.disc_edge']
for n in done:
    n['name'] = 'tool_cutter_1.disc_edge'
if done:
    body = json.dumps(j, ensure_ascii=False, separators=(',', ':')).encode()
    body += b' ' * (-len(body) % 4)
    total = 12 + 8 + len(body) + len(rest)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<I4s', len(body), b'JSON') + body + rest)
    print('tool_cutter_1: disc (точка) -> disc_edge')
