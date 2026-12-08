"""Влить правки раскладки для изометрии в записи объектов.
python3 -I art/source/tripo/iso_merge.py PATCH.json [...]

PATCH: {"id": {"function_en": ..., "layout_en": ..., "iso_en": ..., "camera_en": ..., "parts": [...], "proportions": ..., "forbid": [...], "fix_ru": ...}}
Поля, которых нет в правке, не меняются."""
import json, os, sys, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), 'objects'))
OK = {'function_en', 'layout_en', 'iso_en', 'camera_en', 'parts', 'proportions', 'forbid', 'fix_ru', 'tones', 'note', 'size_m', 'views', 'separate', 'moving'}
patch = {}
for f in sys.argv[1:]:
    for k, v in json.load(open(f, encoding='utf-8')).items():
        bad = set(v) - OK
        if bad: sys.exit(f'{f} {k}: лишние поля {bad}')
        patch[k] = v
left = set(patch)
for f in sorted(glob.glob(os.path.join(ROOT, '*.json'))):
    d = json.load(open(f, encoding='utf-8')); n = 0
    for o in d:
        if o['id'] in patch:
            o.update(patch[o['id']]); left.discard(o['id']); n += 1
    if n: open(f, 'w', encoding='utf-8').write(json.dumps(d, ensure_ascii=False, indent=1)); print(os.path.basename(f), n)
if left: print('не найдены:', sorted(left))
