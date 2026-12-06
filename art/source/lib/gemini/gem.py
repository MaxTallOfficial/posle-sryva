"""Помощник Gemini для «После Срыва»: ключ из ~/Documents/_gemini.env, в вывод и аргументы не попадает.

python3 -I gem.py models                          — список моделей (бесплатно)
python3 -I gem.py image MODEL OUT.png PROMPT.txt [IN1.png IN2.png ...]  — одна картинка (платно, считаем вызовы)
"""
import base64, json, os, ssl, sys, urllib.request, urllib.error

KEY_FILE = os.path.expanduser('~/Documents/_gemini.env')
LOG = os.path.join(os.environ.get("GEM_LOG_DIR", "/tmp"), "gemini_calls.log")
API = 'https://generativelanguage.googleapis.com/v1beta'
CTX = ssl.create_default_context(cafile='/etc/ssl/cert.pem')  # системные сертификаты macOS


def key():
    for line in open(KEY_FILE, encoding='utf-8'):
        if line.startswith('GEMINI_API_KEY='):
            return line.split('=', 1)[1].strip().strip('"\'')
    sys.exit('нет GEMINI_API_KEY в ' + KEY_FILE)


def call(path, body=None):
    req = urllib.request.Request(API + path, data=json.dumps(body).encode() if body else None,
                                 headers={'x-goog-api-key': key(), 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=300, context=CTX) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        sys.exit(f'HTTP {e.code}: {e.read().decode()[:800]}')


def models():
    out, tok = [], ''
    while True:
        r = call('/models?pageSize=200' + (f'&pageToken={tok}' if tok else ''))
        out += r.get('models', [])
        tok = r.get('nextPageToken')
        if not tok:
            break
    for m in out:
        meth = ','.join(m.get('supportedGenerationMethods', []))
        name = m['name'].split('/', 1)[1]
        if any(s in name for s in ('image', 'imagen', 'banana', 'flash', 'pro')):
            print(f"{name:45} {meth:40} {m.get('displayName', '')}")


def image(model, out, prompt_file, *inputs):
    parts = [{'text': open(prompt_file, encoding='utf-8').read()}]
    for p in inputs:
        mime = 'image/png' if p.lower().endswith('.png') else 'image/jpeg'
        parts.append({'inline_data': {'mime_type': mime, 'data': base64.b64encode(open(p, 'rb').read()).decode()}})
    gc = {'responseModalities': ['IMAGE', 'TEXT']}
    ic = {}
    if os.environ.get('IMG_SIZE'): ic['imageSize'] = os.environ['IMG_SIZE']
    if os.environ.get('IMG_ASPECT'): ic['aspectRatio'] = os.environ['IMG_ASPECT']
    if ic: gc['imageConfig'] = ic
    body = {'contents': [{'parts': parts}], 'generationConfig': gc}
    r = call(f'/models/{model}:generateContent', body)
    usage = r.get('usageMetadata', {})
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(json.dumps({'model': model, 'out': out, 'usage': usage}, ensure_ascii=False) + '\n')
    saved = False
    for c in r.get('candidates', []):
        for p in c.get('content', {}).get('parts', []):
            d = p.get('inlineData') or p.get('inline_data')
            if d:
                open(out, 'wb').write(base64.b64decode(d['data']))
                saved = True
            elif p.get('text'):
                print('ТЕКСТ:', p['text'][:500])
    print('сохранено' if saved else 'картинки нет', out, 'usage', usage)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'models':
        models()
    elif cmd == 'image':
        image(*sys.argv[2:])
