"""Довести картинку до 4K (4096 по большей стороне) локальным апскейлером Real-ESRGAN (не Tripo — там 10 кр.).
python3 art/source/tripo/upscale.py ВХОД ВЫХОД.png
Апскейлер: ~/Applications/realesrgan (официальный релиз github.com/xinntao/Real-ESRGAN v0.2.5.0, macOS, модель realesrgan-x4plus),
скачан по слову пользователя 2026-12-09. ×4 на видеокарте (~3 мин на 2000 px), затем уменьшение до 4096. Картинка уже 4096+ — только копия.
Правило пользователя 2026-12-09: «Если это не 4К, то тебе надо будет их апскейлить»."""
import os, subprocess, sys, tempfile
from PIL import Image
R = os.path.expanduser('~/Applications/realesrgan'); src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB'); n = max(im.size)
if n >= 4096:
    im.save(dst); print('уже 4K', im.size); sys.exit()
with tempfile.TemporaryDirectory() as t:
    a, b = f'{t}/in.png', f'{t}/x4.png'; im.save(a)
    subprocess.run([f'{R}/realesrgan-ncnn-vulkan', '-i', a, '-o', b, '-n', 'realesrgan-x4plus', '-m', f'{R}/models'], check=True, capture_output=True)
    up = Image.open(b).convert('RGB')
k = 4096 / max(up.size); up = up.resize((round(up.size[0] * k), round(up.size[1] * k)), Image.LANCZOS); up.save(dst)
print('апскейл', im.size, '→', up.size, dst)
