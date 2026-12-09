"""Сборка сайта ассетов «После Срыва» (артефакт claude.ai) в tools/assets_site/site/ (не в git; кэш — ~/Library/Caches/farm-assets-site).

python3 tools/assets_site/build.py              — собрать; печатает, какие файлы изменились с прошлой публикации
python3 tools/assets_site/build.py --published SLUG VERSION — после publish_files запомнить, что опубликовано
python3 tools/assets_site/build.py --assets FILE — после upload_asset записать [[хеш, url, id], …] (модели из upload.json)
Запускать без -I: нужен Pillow из пакетов пользователя.

Источники: записи art/source/tripo/objects/*.json, картинки art/concept/tripo/<id>/concept.png и brak/,
модели 2.0 там же (<id>.glb, <id>_parts.glb, rigged.glb — готовая; raw.glb, model_meshopt.glb — сырая; на диске ярлыки LFS,
сами файлы качаются с GitHub в кэш), значки 1.0 art/export/icons, промпты design/Промпты моделей/Nano Banana,
баллы art/source/tripo/scores.json, кредиты ledger.json, брак brak.json, переделка — REDO в remaining.py.
"""
import base64, ast, glob, hashlib, io, json, os, re, shutil, ssl, struct, subprocess, sys, urllib.request, datetime
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'art', 'source', 'tripo'))
from cut_views import views  # noqa: E402
from faces import face_limit, plan  # noqa: E402  больше объектов — больше полигонов (правило 2026-12-09)
from icon2d import icon2d  # noqa: E402  значок 2D без 3D-модели (решение 2026-12-10)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
TRIPO = os.path.join(ROOT, 'art', 'source', 'tripo')
CONCEPT = os.path.join(ROOT, 'art', 'concept', 'tripo')
ICONS = os.path.join(ROOT, 'art', 'export', 'icons')
NANO = os.path.join(ROOT, 'design', 'Промпты моделей', 'Nano Banana')
CACHE = os.path.expanduser('~/Library/Caches/farm-assets-site')
SITE = os.path.join(HERE, 'site')  # в .gitignore; после публикации можно удалить — сборка создаёт заново из кэша
STATE = os.path.join(HERE, 'published.json')
ASSETS = os.path.join(HERE, 'assets.json')  # хеш модели → вложение артефакта (.glb страница не отдаёт, только upload_asset)
API = 'https://github.com/MaxTallOfficial/posle-sryva.git/info/lfs/objects/batch'
CTX = ssl.create_default_context(cafile='/etc/ssl/cert.pem')
SECTIONS = ['Постройки и точки добычи', 'Инструменты, оружие, патроны, гранаты', 'Расходники, находки, снаряжение, транспорт',
            'Машины, боссы, работники', 'Природа, лом, контейнеры, границы убежища', 'Локации, бункеры, декор, коллекции, ресурсы', 'Герои']
HEROES = [dict(id='hero_female', name='Героиня', priority='P0', status='ready', kind='hero', summary_ru='Героиня на выбор игрока: рост 1,75 м, все фаланги костями.'),
          dict(id='hero_male', name='Герой', priority='P0', status='ready', kind='hero', summary_ru='Герой на выбор игрока: рост 1,75 м, короткие ноги оставлены по решению пользователя.')]
FOLDER_ALIAS = {'machete': 'wpn_machete'}  # папка пробы → запись
HD = 40


# ---------- файлы ----------
def is_ptr(p):
    with open(p, 'rb') as f:
        return f.read(30).startswith(b'version https://git-lfs')


def ptr(p):
    t = open(p, encoding='utf-8', errors='ignore').read(300)
    m = re.search(r'oid sha256:(\w+)\nsize (\d+)', t)
    return (m[1], int(m[2])) if m else None


def lfs(oid, size):
    out = os.path.join(CACHE, 'lfs', oid)
    if os.path.exists(out):
        return out
    body = json.dumps({'operation': 'download', 'transfers': ['basic'], 'objects': [{'oid': oid, 'size': size}]}).encode()
    r = urllib.request.Request(API, data=body, headers={'Accept': 'application/vnd.git-lfs+json', 'Content-Type': 'application/vnd.git-lfs+json'})
    a = json.load(urllib.request.urlopen(r, context=CTX, timeout=60))['objects'][0]['actions']['download']
    data = urllib.request.urlopen(urllib.request.Request(a['href'], headers=a.get('header', {})), context=CTX, timeout=300).read()
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, 'wb').write(data)
    return out


def real(p):
    """Путь к содержимому: сам файл или его копия из LFS-кэша."""
    if not is_ptr(p):
        return p
    o = ptr(p)
    return lfs(*o) if o else None


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def webp(src, dst, side, q=80):
    """Уменьшенная копия; кэш по хешу источника и размеру."""
    key = os.path.join(CACHE, 'img', f'{sha(src)[:20]}_{side}.webp')
    if not os.path.exists(key):
        im = Image.open(src)
        im = im.convert('RGBA' if im.mode in ('RGBA', 'LA', 'P') else 'RGB')
        im.thumbnail((side, side), Image.LANCZOS)
        os.makedirs(os.path.dirname(key), exist_ok=True)
        im.save(key, 'WEBP', quality=q, method=5)
    put(key, dst)


def put(src, dst):
    """Файл сайта — копия из кэша (жёсткие ссылки publish_files не принимает)."""
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)


# ---------- модели ----------
def node_ready():
    d = os.path.join(CACHE, 'node')
    if not os.path.isdir(os.path.join(d, 'node_modules', '@gltf-transform', 'core')):
        os.makedirs(d, exist_ok=True)
        subprocess.run(['npm', 'install', '--silent', '--no-audit', '--no-fund', '@gltf-transform/core@4', '@gltf-transform/extensions@4', 'meshoptimizer'], cwd=d, check=True)
    shutil.copyfile(os.path.join(HERE, 'unpack.mjs'), os.path.join(d, 'unpack.mjs'))
    return d


def glb_json(p):
    b = open(p, 'rb').read()
    n = struct.unpack('<I', b[12:16])[0]
    return json.loads(b[20:20 + n])


def tris(p):
    j = glb_json(p)
    acc = j.get('accessors', [])
    t = 0
    for m in j.get('meshes', []):
        for pr in m.get('primitives', []):
            if pr.get('mode', 4) == 4:
                t += (acc[pr['indices']]['count'] if 'indices' in pr else acc[pr['attributes']['POSITION']]['count']) // 3
    return t


def model(path, nd):
    """Ярлык LFS → распакованный .glb в кэше; (файл, треугольники, байты)."""
    src = real(path)
    if not src:
        return None
    key = os.path.join(CACHE, 'unp', sha(src)[:20] + '.glb')
    if not os.path.exists(key):
        os.makedirs(os.path.dirname(key), exist_ok=True)
        if 'EXT_meshopt_compression' in glb_json(src).get('extensionsUsed', []):
            subprocess.run(['node', 'unpack.mjs', src, key], cwd=nd, check=True)
        else:
            shutil.copyfile(src, key)
    return key, tris(key), os.path.getsize(key)


def pick(d, names):
    for n in names:
        for p in sorted(glob.glob(os.path.join(d, n))):
            return p


# ---------- данные проекта ----------
def records():
    out = []
    for k, f in enumerate(sorted(glob.glob(os.path.join(TRIPO, 'objects', '*.json'))), 1):
        for o in json.load(open(f, encoding='utf-8')):
            o['_sec'] = k
            out.append(o)
    for h in HEROES:
        out.append(dict(h, _sec=7))
    return out


def redo():
    tree = ast.parse(open(os.path.join(TRIPO, 'remaining.py'), encoding='utf-8').read())
    for n in tree.body:
        if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'REDO':
            return ast.literal_eval(n.value)
    return {}


def prompts():
    out = {}
    for f in sorted(glob.glob(os.path.join(NANO, '0[1-9]*.md'))):
        t = open(f, encoding='utf-8').read()
        for blk in re.split(r'(?m)^(?=### \d+\. `)', t)[1:]:
            m = re.match(r'### \d+\. `(\w+)` — (.+)', blk)
            p = re.search(r'```text\n(.*?)\n```', blk, re.S)
            if not m or not p:
                continue
            att = [(lab.strip(), path.split('/')[-2]) for lab, path in re.findall(r'^(Картинка \d[^:]*):\s*`([^`]+)`', blk, re.M)]
            out[m[1]] = {'p': p[1], 'a': att}
    return out


def jload(p):
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def root_id(i):
    return re.sub(r'(_s\d+|_\d+|_[a-f]|_lit|_wreck|_ripe|_planted|_harvested|_empty|_full|_broken|_open|_fixed)$', '', i)


def clip(s, n):
    s = (s or '').strip()
    return s if len(s) <= n else s[:n - 1].rstrip() + '…'


# ---------- сборка ----------
def build():
    if os.path.isdir(SITE):
        shutil.rmtree(SITE)
    os.makedirs(SITE)
    nd = node_ready()
    recs = records()
    byid = {o['id']: o for o in recs}
    rd, pr = redo(), prompts()
    rd.update(jload(os.path.join(TRIPO, 'redo.json')))  # «переделать картинку» с сайта
    approved = jload(os.path.join(TRIPO, 'approved.json'))  # «утвердить модель» с сайта
    scores = json.load(open(os.path.join(TRIPO, 'scores.json'), encoding='utf-8')) if os.path.exists(os.path.join(TRIPO, 'scores.json')) else {}
    ledger = json.load(open(os.path.join(TRIPO, 'ledger.json'), encoding='utf-8')) if os.path.exists(os.path.join(TRIPO, 'ledger.json')) else {}
    brak = json.load(open(os.path.join(TRIPO, 'brak.json'), encoding='utf-8')) if os.path.exists(os.path.join(TRIPO, 'brak.json')) else {}
    gen = jload(os.path.join(TRIPO, 'gen.json'))  # с какими параметрами сделана модель (gen.py)
    state = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    prev = state.get('items', {})
    icons = sorted(f[:-4] for f in os.listdir(ICONS) if f.endswith('.png') and not f.endswith('_128.png'))
    for i in icons:
        webp(os.path.join(ICONS, i + '.png'), os.path.join(SITE, 'v1', i + '.webp'), 256, 85)

    items, sig, glbs, uploads = [], {}, {}, {}
    vkf = os.path.join(CACHE, 'views.json')
    vk = json.load(open(vkf)) if os.path.exists(vkf) else {}
    for o in recs:
        i = o['id']
        folder = next((f for f, a in FOLDER_ALIAS.items() if a == i), i)
        d = os.path.join(CONCEPT, folder)
        it = dict(id=i, n=o.get('name', i), s=o['_sec'], p=o.get('priority', '—'), st=o.get('status', ''), k=o.get('kind', ''),
                  f=root_id(i), d=clip(o.get('summary_ru'), 420), no=clip(o.get('note'), 600), sz=o.get('size_m'), fc=o.get('faces'), fl=plan(o)['faces'], p3=dict(c=plan(o)['credits'], h=plan(o)['how']))
        if i in gen: it['gen'] = gen[i]
        i2 = icon2d(o)
        if i2:
            it['i2'] = i2  # 1 — только значок 2D, в Tripo не идёт; 2 — значок 2D + простая модель для руки
            if i2 == 1:
                it['p3'] = dict(c=0, h='')
        s_img = s_mod = ''
        c = os.path.join(d, 'concept.png')
        if os.path.exists(c):
            src = real(c)
            if src:
                s_img = sha(src)[:16]
                webp(src, os.path.join(SITE, 'img', 't', i + '.webp'), 480)
                webp(src, os.path.join(SITE, 'img', 'b', i + '.webp'), 1600, 82)
                it['im'] = 1
                it['iv'] = s_img[:8]  # метка картинки в адресе: браузер не держит старую из кэша
                if s_img not in vk:
                    vk[s_img] = views(src)  # 4 — лист 2 × 2, 1 — один вид в изометрии; от этого путь в Tripo (ПРАВИЛА.md)
                it['vw'] = vk[s_img]
        if i in icons:
            it['v1'] = 1
        if os.path.isdir(d):
            fin = pick(d, [f'{folder}.glb', f'{folder}_parts.glb', 'rigged.glb'])
            raw = pick(d, ['raw.glb', 'model_meshopt.glb', '*_raw.glb'])
            for kind, p in (('m', fin), ('r', raw)):
                if not p:
                    continue
                res = model(p, nd)
                if not res:
                    continue
                key, t, size = res
                h = os.path.basename(key)[:-4]
                glbs[i if kind == 'm' else i + '.raw'] = h
                uploads[h] = key
                it[kind] = {'t': t, 'kb': size // 1024}
                s_mod += os.path.basename(key)
            if folder in FOLDER_ALIAS:
                it['probe'] = 1
            bk = []
            for p in sorted(glob.glob(os.path.join(d, 'brak', '*'))):
                rel = os.path.relpath(p, ROOT)
                src = real(p)
                if not src:
                    continue
                stem = re.sub(r'\W', '_', os.path.splitext(os.path.basename(p))[0])
                webp(src, os.path.join(SITE, 'img', 'k', f'{i}__{stem}.webp'), 480)
                webp(src, os.path.join(SITE, 'img', 'kb', f'{i}__{stem}.webp'), 1400, 80)
                e = brak.get(rel, {})
                bk.append({'f': 'brak/' + os.path.basename(p), 'k': stem, 'r': e.get('reason', ''), 'd': e.get('date', ''), 'o': e.get('from', '')})
            if bk:
                it['bk'] = bk
        if i in rd:
            it['redo'] = rd[i]
        if i in approved:
            it['ok'] = approved[i].get('date') or 1
        if i in scores:
            sc = scores[i]
            it['sc'] = {k: sc.get(k) for k in ('style', 'spec', 'render', 'forms', 'values', 'palette', 'surface', 'presentation', 'missing', 'extra', 'reason')}
            if sc.get('sha') and s_img and not s_img.startswith(sc['sha'][:16]) and sc['sha'] != s_img:
                it['sc']['old'] = 1  # балл от прежней картинки
        cr = ledger.get('items', {}).get(folder)
        if cr:
            it['cr'] = cr['credits']
        if i in pr:
            it['pr'] = 1
        sig[i] = s_img + '|' + s_mod
        if prev and prev.get(i) != sig[i] and (s_img or s_mod):
            it['nw'] = 1
        items.append(it)

    # сводка
    ready = [x for x in items if x['st'] == 'ready']
    has3d = [x for x in items if (x.get('m') or x.get('r')) and not x.get('probe')]
    need3d = [x for x in ready if not (x.get('m') or x.get('r')) and x.get('i2') != 1]  # значкам 2D модель не нужна
    meta = dict(
        built=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), sections=SECTIONS,
        total=len(items), img=sum(1 for x in items if x.get('im')), i2=sum(1 for x in ready if x.get('i2') == 1), i2s=sum(1 for x in ready if x.get('i2') == 2), m3d=len(has3d), ready=len(ready),
        brak=sum(len(x.get('bk', [])) for x in items), v1=icons, v1n=len(icons),
        credits=dict(balance=ledger.get('balance'), spent=ledger.get('spent'), hd=HD,
                     need=len(need3d) * HD, need_n=len(need3d)),
        refs=['tool_axe_1', 'workbench_1'], first=not prev)
    with open(os.path.join(SITE, 'data.json'), 'w', encoding='utf-8') as f:
        f.write('[\n' + ',\n'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in items) + '\n]\n')
    json.dump(meta, open(os.path.join(SITE, 'meta.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    json.dump(pr, open(os.path.join(SITE, 'prompts.json'), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    shutil.copyfile(os.path.join(HERE, 'index.html'), os.path.join(SITE, 'index.html'))
    amap = json.load(open(ASSETS, encoding='utf-8')) if os.path.exists(ASSETS) else {}
    json.dump({n: amap[h]['url'] for n, h in sorted(glbs.items()) if h in amap},
              open(os.path.join(SITE, 'glb.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    up = os.path.join(HERE, 'upload')  # копии для upload_asset (берёт файлы только из папки проекта); в .gitignore
    shutil.rmtree(up, ignore_errors=True)
    need = {}
    for h, p in uploads.items():
        if h not in amap:
            need[h] = os.path.join(up, h + '.glb')
            put(p, need[h])
    # картинки (2026-12-10): в одной версии артефакта не больше 512 файлов.
    # Мелкие (img/t, img/k, v1) — прямо в img.json строкой data:image/… (файлы .bin артефакт не отдаёт);
    # крупные (img/b, img/kb) — вложениями, как модели.
    imgs = {}
    mime = {'.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg'}
    for p in sorted(glob.glob(os.path.join(SITE, 'img', '*', '*')) + glob.glob(os.path.join(SITE, 'v1', '*'))):
        rel = os.path.relpath(p, SITE)
        if rel.startswith(('img/b/', 'img/kb/')):
            h = 'i' + sha(p)[:19]
            if h in amap:
                imgs[rel] = amap[h]['url']
            else:
                need[h] = os.path.join(up, h + os.path.splitext(p)[1]); put(p, need[h])
        else:
            imgs[rel] = 'data:%s;base64,%s' % (mime[os.path.splitext(p)[1]], base64.b64encode(open(p, 'rb').read()).decode())
    json.dump(imgs, open(os.path.join(SITE, 'img.json'), 'w', encoding='utf-8'), separators=(',', ':'))
    for d in ('img', 'v1'):
        shutil.rmtree(os.path.join(SITE, d), ignore_errors=True)   # публикуются только служебные файлы
    json.dump(need, open(os.path.join(CACHE, 'upload.json'), 'w'), indent=0)
    json.dump(sig, open(os.path.join(CACHE, 'sig.json'), 'w'), ensure_ascii=False)
    json.dump(vk, open(vkf, 'w'))

    # что изменилось с прошлой публикации
    files = {}
    for p in glob.glob(os.path.join(SITE, '**', '*'), recursive=True):
        if os.path.isfile(p):
            files[os.path.relpath(p, SITE)] = sha(p)[:16]
    json.dump(files, open(os.path.join(CACHE, 'files.json'), 'w'), ensure_ascii=False)
    old = state.get('files', {})
    changed = sorted(k for k, v in files.items() if old.get(k) != v)
    gone = sorted(k for k in old if k not in files)
    total = sum(os.path.getsize(os.path.join(SITE, k)) for k in changed)
    json.dump({'changed': changed, 'gone': gone}, open(os.path.join(CACHE, 'changes.json'), 'w'), ensure_ascii=False, indent=0)
    print(f'вещей {len(items)}, картинок {meta["img"]}, 3D {meta["m3d"]}, брак {meta["brak"]}, значков 1.0 {len(icons)}')
    print(f'моделей загрузить вложениями: {len(need)} — список: {os.path.join(CACHE, "upload.json")}')
    print(f'изменено файлов {len(changed)} ({total / 1e6:.1f} МБ), удалено {len(gone)} — список: {os.path.join(CACHE, "changes.json")}')
    import check  # дыры отгрузки: не на GitHub, утверждено и не доделано, оплачено и не видно (2026-12-10)
    check.run()


def record_assets(path):
    """После upload_asset: JSON-список [хеш, url, opaque_id] — запомнить, чтобы не грузить снова."""
    amap = json.load(open(ASSETS, encoding='utf-8')) if os.path.exists(ASSETS) else {}
    for h, url, oid in json.load(open(path, encoding='utf-8')):
        amap[h] = {'url': url, 'id': oid}
    json.dump(amap, open(ASSETS, 'w', encoding='utf-8'), indent=0, sort_keys=True)
    print('вложений в учёте:', len(amap))


def published(slug, version):
    state = json.load(open(STATE, encoding='utf-8')) if os.path.exists(STATE) else {}
    state.update(slug=slug, version=version, at=datetime.datetime.now().strftime('%Y-%m-%d %H:%M'),
                 files=json.load(open(os.path.join(CACHE, 'files.json'))), items=json.load(open(os.path.join(CACHE, 'sig.json'))))
    json.dump(state, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False, indent=0, sort_keys=True)
    print('запомнил версию', version)


if __name__ == '__main__':
    if sys.argv[1:2] == ['--published']:
        published(sys.argv[2], sys.argv[3])
    elif sys.argv[1:2] == ['--assets']:
        record_assets(sys.argv[2])
    else:
        build()
