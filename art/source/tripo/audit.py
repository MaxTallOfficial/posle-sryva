"""Сверка аккаунта Tripo с репозиторием: какие модели Tripo ещё не скачаны.

python3 -I audit.py ОТВЕТ.json
  ОТВЕТ.json — сохранённый ответ tripo_list_model_assets (page_size 50, все страницы склеить в один {"models": [...]}).
  Ссылки в ответе подписаны и живут сутки: запускать сразу после запроса. Сами ссылки не печатаются.

Размер каждой модели на сервере Tripo сравнивается с размером файлов art/concept/tripo/** (ярлык LFS хранит размер).
Совпало — скачано. Итог пишется в tripo_models.json рядом (model_id → вещь), его читают ledger и сайт ассетов.
Картинки Tripo Studio так не сверить (их нет в API): их смотрит браузер, см. ПРАВИЛА.md, раздел «3D».
"""
import glob, json, os, re, ssl, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CONCEPT = os.path.join(ROOT, 'art', 'concept', 'tripo')
OUT = os.path.join(HERE, 'tripo_models.json')
# Отброшено пользователем: не качать и не считать недокачанным.
REJECTED = {
    '01a253d4-92a6-7490-bae2-82200c2633e8': 'топор из текста (text_to_model v3.5): не прошёл проверку, выкинут 2026-12-08',
}
CTX = ssl.create_default_context(cafile='/etc/ssl/cert.pem')


def local_sizes():
    out = {}
    for p in [q for e in ('glb', 'fbx') for q in glob.glob(os.path.join(CONCEPT, '**', '*.' + e), recursive=True)]:
        with open(p, 'rb') as f:
            head = f.read(200)
        m = re.search(rb'size (\d+)', head) if head.startswith(b'version https://git-lfs') else None
        size = int(m[1]) if m else os.path.getsize(p)
        out.setdefault(size, []).append(os.path.relpath(p, CONCEPT))
    return out


def remote_size(url):
    r = urllib.request.Request(url, headers={'Range': 'bytes=0-0', 'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(r, context=CTX, timeout=30) as resp:
        cr = resp.headers.get('Content-Range', '')
        return int(cr.split('/')[-1]) if '/' in cr else int(resp.headers.get('Content-Length', 0))


def main(path):
    data = json.load(open(path, encoding='utf-8'))
    models = data['models'] if isinstance(data, dict) else data
    old = {m['model_id']: m for m in json.load(open(OUT))} if os.path.exists(OUT) else {}
    loc = local_sizes()
    rows, missing = [], []
    for m in sorted(models, key=lambda m: m['create_time']):
        mid = m['model_id']
        try:
            size = remote_size(m['model_url'])
        except Exception as e:  # ссылка истекла или сеть
            size = old.get(mid, {}).get('size', -1)
            print('нет размера:', mid, type(e).__name__)
        files = loc.get(size, [])
        status = 'rejected' if mid in REJECTED else ('ok' if files else 'missing')
        item = files[0].split('/')[0] if files else old.get(mid, {}).get('item')
        rows.append(dict(model_id=mid, created=m['create_time'][:19], task=m['source_task_type'], task_id=m['source_task_id'],
                         version=m.get('model_version'), size=size, item=item, files=files, status=status,
                         note=REJECTED.get(mid, '')))
        if status == 'missing':
            missing.append(rows[-1])
    json.dump(rows, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'моделей в Tripo: {len(rows)}, скачано: {sum(r["status"] == "ok" for r in rows)}, '
          f'отброшено: {sum(r["status"] == "rejected" for r in rows)}, не скачано: {len(missing)}')
    for r in missing:
        print('  не скачано:', r['model_id'], r['created'], r['task'], r['size'], 'байт')


if __name__ == '__main__':
    main(sys.argv[1])
