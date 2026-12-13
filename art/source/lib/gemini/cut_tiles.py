"""Режет листы 2×2 из Gemini на бесшовные плитки 1024×1024 (запуск внутри Blender: numpy + чтение/запись PNG).
Бесшовность: смесь плитки и её сдвига на полпериода; у краёв берётся сдвиг (он склеен по краю), в центре — оригинал."""
import bpy, numpy as np, os

D = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'raw', 'items')
OUT = D + '/tiles'
# лист: [(имя, (обрезка сверху, снизу, слева, справа)) для TL, TR, BL, BR]
SHEETS = {
    'outA.png': [('steel_blued', (34, 34, 34, 34)), ('polymer_stippled', (20, 20, 20, 20)),
                 ('wood_walnut', (20, 20, 20, 20)), ('steel_knurled', (20, 20, 20, 20))],
    'outB.png': [('glass_frosted', (24, 24, 24, 24)), ('plastic_amber', (24, 24, 24, 24)),
                 ('fabric_camo', (24, 24, 24, 24)), ('leather_brown', (24, 24, 24, 24))],
    'outC.png': [('tin_plate', (16, 16, 16, 16)), ('cardboard', (16, 16, 16, 16)),
                 ('enamel_chipped', (16, 16, 16, 16)), ('rope_hemp', (16, 16, 16, 16))],
}
N = 1024


def load(path):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)[::-1]  # верх — первая строка
    return a


def gutters(a):
    """Ищет чёрные полосы-разделители по центру листа."""
    h, w, _ = a.shape
    lum = a[..., :3].mean(axis=2)
    def find(prof, n):
        mid = np.arange(int(n * 0.4), int(n * 0.6))
        dark = mid[prof[mid] < 0.08]
        return (dark.min(), dark.max()) if len(dark) else (n // 2 - 12, n // 2 + 12)
    return find(lum.mean(axis=0), w), find(lum.mean(axis=1), h)


def resize(a, n):
    h, w, _ = a.shape
    ys = np.clip((np.arange(n) + 0.5) * h / n - 0.5, 0, h - 1)
    xs = np.clip((np.arange(n) + 0.5) * w / n - 0.5, 0, w - 1)
    y0 = np.floor(ys).astype(int); x0 = np.floor(xs).astype(int)
    y1 = np.minimum(y0 + 1, h - 1); x1 = np.minimum(x0 + 1, w - 1)
    fy = (ys - y0)[:, None, None]; fx = (xs - x0)[None, :, None]
    top = a[y0][:, x0] * (1 - fx) + a[y0][:, x1] * fx
    bot = a[y1][:, x0] * (1 - fx) + a[y1][:, x1] * fx
    return top * (1 - fy) + bot * fy


REGULAR = {'polymer_stippled', 'steel_knurled', 'cardboard'}


def period(prof, lo, hi):
    """Период узора по автокорреляции профиля (None, если чёткого нет)."""
    v = prof - prof.mean()
    ac = np.correlate(v, v, 'full')[len(v) - 1:]
    ac = ac / (ac[0] + 1e-9)
    best = None
    for k in range(lo, min(hi, len(v) // 2)):
        if ac[k] > ac[k - 1] and ac[k] >= ac[k + 1] and ac[k] > 0.25:
            best = k; break
    return best


def periodic_crop(q):
    """Обрезка до целого числа периодов по осям, где узор регулярный."""
    lum = q[..., :3].mean(axis=2)
    out = q
    py = period(lum.mean(axis=1), 20, 400)
    px = period(lum.mean(axis=0), 20, 400)
    h, w = q.shape[:2]
    if py:
        out = out[:(h // py) * py]
    if px:
        out = out[:, :(out.shape[1] // px) * px]
    return out, px, py


def seamless(t, width=0.18):
    n = t.shape[0]
    s = np.roll(np.roll(t, n // 2, axis=0), n // 2, axis=1)
    r = np.linspace(0, 1, n)
    ramp = np.clip(np.minimum(r, 1 - r) / width, 0, 1)        # 0 у края, 1 к центру
    ramp = ramp * ramp * (3 - 2 * ramp)
    w = np.minimum(ramp[:, None], ramp[None, :])[..., None]
    return t * w + s * (1 - w)


def save(a, path):
    n = a.shape[0]
    im = bpy.data.images.new(os.path.basename(path), n, n, alpha=False)
    im.pixels[:] = np.ascontiguousarray(a[::-1]).ravel()
    im.filepath_raw = path
    im.file_format = 'PNG'
    im.save()


ONLY = os.environ.get('ONLY')
for sheet, names in SHEETS.items():
    if ONLY and sheet != ONLY:
        continue
    a = load(os.path.join(D, sheet))
    h, w, _ = a.shape
    (gx0, gx1), (gy0, gy1) = gutters(a)
    boxes = [(0, gy0, 0, gx0), (0, gy0, gx1 + 1, w), (gy1 + 1, h, 0, gx0), (gy1 + 1, h, gx1 + 1, w)]
    for (name, (ct, cb, cl, cr)), (y0, y1, x0, x1) in zip(names, boxes):
        q = a[y0 + ct:y1 - cb, x0 + cl:x1 - cr]
        if name in REGULAR:
            q, px, py = periodic_crop(q)
            t = seamless(resize(q, N), 0.05)   # период целый — шов узкий; квадрат тянется под N×N (UV учтёт сборщик)
            print('PERIOD', name, 'px', px, 'py', py, 'crop', q.shape[:2])
        else:
            side = min(q.shape[0], q.shape[1])
            q = q[(q.shape[0] - side) // 2:(q.shape[0] - side) // 2 + side, (q.shape[1] - side) // 2:(q.shape[1] - side) // 2 + side]
            t = seamless(resize(q, N))
        t[..., 3] = 1.0
        save(t, os.path.join(OUT, name + '.png'))
        chk = np.concatenate([np.concatenate([t, t], 1), np.concatenate([t, t], 1)], 0)
        save(resize(chk, 1024), os.path.join(OUT, name + '_check2x2.png'))
        print('TILE', name, q.shape[:2])
