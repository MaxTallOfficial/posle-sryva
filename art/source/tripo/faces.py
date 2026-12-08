"""Сколько полигонов (face_limit) просить у Tripo для вещи.
Правило пользователя 2026-12-09: больше объектов на картинке — чуть больше полигонов.
  база = `faces` из записи, иначе норма по `kind`;
  у каждого `kind` есть обычное число частей; за каждую часть сверх него +10 % базы, не больше +50 %, с округлением до 500 (до 100 у баз меньше 5000), никогда не меньше базы.
  Пример: верстак 1 — 7 частей, 10 000; верстак 2 — 10 частей, 12 000.
python3 art/source/tripo/faces.py            — все вещи с картинкой: id, kind, частей, база, лимит
python3 art/source/tripo/faces.py ID…        — только эти"""
import glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
# kind: (база, обычное число частей)
KIND = {'small': (2000, 4), 'medfood': (2000, 4), 'pack': (2000, 4), 'nature': (4000, 4), 'tool': (4000, 6), 'melee': (4000, 6),
        'prop': (4000, 5), 'gun': (8000, 8), 'building': (10000, 8), 'structure': (10000, 8), 'machine': (10000, 12),
        'vehicle': (20000, 12), 'boss': (20000, 12)}


def face_limit(o):
    base, usual = KIND.get(o.get('kind'), (10000, 8))
    base = o.get('faces') or base
    extra = min(max(0, len(o.get('parts', [])) - usual), 5)
    step = 500 if base >= 5000 else 100
    return max(base, int(round(base * (1 + 0.1 * extra) / step) * step))


def objects():
    return [o for f in sorted(glob.glob(f'{HERE}/objects/*.json')) for o in json.load(open(f, encoding='utf-8'))]


if __name__ == '__main__':
    T = os.path.abspath(f'{HERE}/../../concept/tripo')
    want = set(sys.argv[1:])
    for o in objects():
        if (o['id'] in want) if want else os.path.exists(f"{T}/{o['id']}/concept.png"):
            base = o.get('faces') or KIND.get(o.get('kind'), (10000, 8))[0]
            print(f"{o['id']:28} {o.get('kind', '?'):10} частей {len(o.get('parts', [])):2}  база {base:6}  лимит {face_limit(o):6}")
