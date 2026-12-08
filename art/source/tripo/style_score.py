"""Баллы картинкам вещей: насколько попали в стиль игры и в ТЗ. Пишет scores.json рядом, его читает сайт ассетов.

python3 style_score.py --estimate      — сколько будет стоить прогон (count_tokens, бесплатно)
python3 style_score.py                 — оценить новые и изменённые картинки (art/concept/tripo/<id>/concept.png)
python3 style_score.py --only id1,id2  — только эти вещи (заново)

Запускать без -I: нужны пакеты пользователя (anthropic, Pillow). Ключ — ~/Documents/_anthropic.env, в вывод не попадает.
Модель смотрит эталоны стиля (топор и верстак 1, как в инструкции для Gemini) и запись вещи из objects/*.json.
"""
import base64, concurrent.futures as cf, datetime, glob, hashlib, io, json, os, sys

import anthropic
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
CONCEPT = os.path.join(ROOT, 'art', 'concept', 'tripo')
OUT = os.path.join(HERE, 'scores.json')
MODEL = 'claude-opus-5-5'
REFS = [('tool_axe_1', 'топор'), ('workbench_1', 'верстак 1')]
PRICE_IN, PRICE_OUT, PRICE_CACHE = 4 / 1e6, 20 / 1e6, 0.2 / 1e6  # claude-opus-5-5, $ за токен

RUBRIC = """Ты арт-директор стилизованной игры про выживание после краха цивилизации. Ты оцениваешь концепт-картинки игровых вещей: по ним 3D-художник строит модель. Первые две картинки — утверждённые эталоны стиля (топор и верстак 1), им соответствует 10. Последняя картинка — та, которую оцениваешь.

Как должен выглядеть стиль (по инструкции генератора):
- Рендер 3D-модели игры с рисованными текстурами, не 2D-иллюстрация, не комикс, не скетч, не фото.
- Крупные ясные формы, части чуть толще реальных, широкие фаски, которые ловят свет. Мелких деталей мало, и каждая со смыслом.
- Сильная светотень: светлый верх, заметно темнее бока, глубокая мягкая тень в стыках.
- Матовые поверхности с мягкой рисованной вариацией тона, без фототекстур, без мелкого шума и зерна.
- Приглушённая, чуть тёплая палитра, как у эталонов. Дерево не оранжевое, жёлтый — тусклая охра. Насыщенный цвет — максимум один маленький акцент.
- Износ рассказывает историю: светлые потёртые края, ржавчина и грязь внизу и в углах, сколы краски.
- Никаких чёрных контуров, обводки, cel-shading, плоских заливок, мультяшности, игрушечности, глянцевого пластика, неона.
- Подача: ровный светло-серый фон, без тени на земле, без земли, без текста. Допустимы оба формата: один изометрический вид спереди-справа сверху ИЛИ лист 2×2 из четырёх видов (так делали раньше). Формат сам по себе баллы не снимает; снимают перспективные искажения, обрезанный предмет, мусор вокруг, надписи.

Оцени по шкале 0–10 (целые числа, 10 — как эталон):
- render — рендер 3D-модели, а не рисунок, фото или игрушка;
- forms — крупные формы и широкие фаски;
- values — светотень верх/бока/стыки;
- palette — приглушённая палитра эталонов, без кричащих цветов;
- surface — матовая рисованная поверхность, без шума и без обводки;
- presentation — фон, подача, ничего лишнего вокруг;
- style — общий балл попадания в стиль (не среднее механически, а твоё итоговое суждение);
- spec — соответствие записи вещи: всё из списка частей на месте, количества верные, нет выдуманных частей, нет того, что запрещено. Если записи нет, ставь spec по здравому смыслу названия.
В missing и extra перечисли по-русски коротко, чего не хватает и что лишнее (пустые списки, если всё верно).
reason — одна фраза по-русски, главная причина оценки, без воды. Пиши как художнику: что поправить."""

SCHEMA = {
    'type': 'object',
    'properties': {k: {'type': 'integer'} for k in ('render', 'forms', 'values', 'palette', 'surface', 'presentation', 'style', 'spec')}
    | {'missing': {'type': 'array', 'items': {'type': 'string'}}, 'extra': {'type': 'array', 'items': {'type': 'string'}},
       'reason': {'type': 'string'}},
    'required': ['render', 'forms', 'values', 'palette', 'surface', 'presentation', 'style', 'spec', 'missing', 'extra', 'reason'],
    'additionalProperties': False,
}


def load_key():
    if os.environ.get('ANTHROPIC_API_KEY'):
        return
    p = os.path.expanduser('~/Documents/_anthropic.env')
    for line in open(p, encoding='utf-8'):
        if line.startswith('ANTHROPIC_API_KEY='):
            os.environ['ANTHROPIC_API_KEY'] = line.split('=', 1)[1].strip().strip('"\'')


def image_block(path, side=1024):
    im = Image.open(path).convert('RGB')
    im.thumbnail((side, side))
    buf = io.BytesIO()
    im.save(buf, 'JPEG', quality=85)
    return {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': base64.standard_b64encode(buf.getvalue()).decode()}}


def records():
    out = {}
    for f in sorted(glob.glob(os.path.join(HERE, 'objects', '*.json'))):
        for o in json.load(open(f, encoding='utf-8')):
            out[o['id']] = o
    return out


def record_text(i, rec):
    if not rec:
        return f'Вещь `{i}`: записи нет (герой или проба). Оцени spec по названию.'
    keep = {k: rec[k] for k in ('name', 'summary_ru', 'what_en', 'size_m', 'parts', 'tones', 'materials', 'wear', 'forbid', 'proportions') if rec.get(k)}
    return f'Вещь `{i}`. Запись из ТЗ:\n' + json.dumps(keep, ensure_ascii=False, indent=1)


def targets():
    out = []
    for p in sorted(glob.glob(os.path.join(CONCEPT, '*', 'concept.png'))):
        i = p.split(os.sep)[-2]
        if i == 'style':
            continue
        with open(p, 'rb') as f:
            b = f.read()
        if b.startswith(b'version https://git-lfs'):
            continue  # картинки нет на диске
        out.append((i, p, hashlib.sha256(b).hexdigest()[:16]))
    return out


def prefix():
    content = []
    for rid, name in REFS:
        content.append(image_block(os.path.join(CONCEPT, rid, 'concept.png')))
        content.append({'type': 'text', 'text': f'Эталон стиля: {name}.'})
    content[-1]['cache_control'] = {'type': 'ephemeral'}
    return content


def request(pre, i, path, rec):
    return dict(model=MODEL, max_tokens=8000, system=RUBRIC,
                messages=[{'role': 'user', 'content': pre + [image_block(path), {'type': 'text', 'text': record_text(i, rec) + '\n\nОцени последнюю картинку.'}]}])


def score_one(client, pre, i, path, rec):
    kw = request(pre, i, path, rec)
    r = client.beta.messages.create(**kw, betas=['server-side-fallback-2026-07-01'], fallbacks='default',
                                    output_config={'effort': 'medium', 'format': {'type': 'json_schema', 'schema': SCHEMA}})
    if r.stop_reason == 'refusal':
        raise RuntimeError('отказ модели')
    text = next(b.text for b in r.content if b.type == 'text')
    u = r.usage
    cost = (u.input_tokens * PRICE_IN + (u.cache_creation_input_tokens or 0) * PRICE_IN * 1.25
            + (u.cache_read_input_tokens or 0) * PRICE_CACHE + u.output_tokens * PRICE_OUT)
    return json.loads(text), cost


def main():
    args = sys.argv[1:]
    load_key()
    client = anthropic.Anthropic()
    recs = records()
    old = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else {}
    only = set(args[args.index('--only') + 1].split(',')) if '--only' in args else None
    todo = [(i, p, h) for i, p, h in targets() if (i in only if only else old.get(i, {}).get('sha') != h)]
    pre = prefix()
    if '--estimate' in args:
        i, p, _ = todo[0] if todo else targets()[0]
        kw = request(pre, i, p, recs.get(i)); kw.pop('max_tokens')
        n = client.messages.count_tokens(**kw).input_tokens
        per = n * PRICE_IN + 2500 * PRICE_OUT  # вывод с размышлением ≈ 2500 токенов, с запасом
        print(f'картинок к оценке: {len(todo)}; вход ≈ {n} токенов на картинку; '
              f'≈ ${per:.3f} за картинку, всего ≈ ${per * len(todo):.2f} (без скидки кэша на эталоны)')
        return
    total = 0.0

    def work(t):
        i, p, h = t
        res, cost = score_one(client, pre, i, p, recs.get(i))
        return i, h, res, cost

    with cf.ThreadPoolExecutor(4) as ex:
        for fut in cf.as_completed([ex.submit(work, t) for t in todo]):
            try:
                i, h, res, cost = fut.result()
            except Exception as e:
                print('ошибка:', type(e).__name__, str(e)[:120]); continue
            total += cost
            old[i] = res | {'sha': h, 'model': MODEL, 'date': datetime.date.today().isoformat()}
            json.dump(old, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
            print(f'{i:24} стиль {res["style"]:2}  ТЗ {res["spec"]:2}  ${cost:.3f}  {res["reason"][:90]}')
    print(f'готово: {len(todo)} картинок, ≈ ${total:.2f}')


if __name__ == '__main__':
    main()
