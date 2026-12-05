# Запекание атласа без затирания соседних островов (новый файл; bake.bake_atlas не меняет).
#
# Зачем: Blender печёт каждый выделенный объект по очереди в общую картинку, и поле (margin) объекта, испечённого
# позже, заходит на острова уже испечённых объектов — до margin px внутрь. Проверено на двух плоскостях
# (margin 8, зазор 2 px): синий остров залез на 3 px (ADJACENT_FACES) и на 7 px (EXTEND) внутрь красного.
# При плотной упаковке (зазор 2–3 px) тонкие грани целиком получают чужой цвет: торцы досок щита и бока
# рукоятей верстака выходили синими, как тиски.
#
# Здесь все проходы пекутся с margin 0 по заранее заполненной метке «не испечено», а поле достраивается
# потом одним разом по общей маске всех объектов: каждый пустой пиксель берёт цвет ближайшего острова.
#
# Использование (вместо bake.bake_atlas, те же параметры):
#   from lib import bake_clean as BC
#   img_col, img_nrm = BC.bake_atlas_clean(copies, size, name, preview_dir=..., normal_size=512)
import bpy, os
import numpy as np
from . import bake as BK


def dilate(arr, mask, iters):
    """arr (h, w, c), mask (h, w) bool — испечённые пиксели. Каждый шаг: пустой пиксель с испечёнными соседями
    (8 направлений) получает их среднее. Возвращает (arr, mask) после iters шагов."""
    a = arr.copy()
    m = mask.copy()
    h, w = m.shape
    for _ in range(iters):
        acc = np.zeros_like(a)
        cnt = np.zeros((h, w), dtype=np.float32)
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                if dy == 0 and dx == 0:
                    continue
                ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
                xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
                mm = m[ys, xs]
                acc[yd, xd] += a[ys, xs] * mm[..., None]
                cnt[yd, xd] += mm
        grow = (~m) & (cnt > 0)
        if not grow.any():
            break
        a[grow] = acc[grow] / cnt[grow][:, None]
        m = m | grow
    return a, m


def _get(img):
    w, h = img.size
    buf = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(buf)
    return buf.reshape(h, w, 4)


def _set(img, arr):
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.update()


def bake_atlas_clean(copies, size, name, preview_dir=None, ao_mix=0.5, ao_dist=0.3, color_samples=16, ao_samples=96,
                     normal_size=None, margin_px=8):
    """Как bake.bake_atlas (цвет × (1 − ao_mix + ao_mix · затенение), нормали отдельного размера), но поле
    margin_px достраивается по общей маске всех копий — острова разных объектов друг друга не затирают."""
    nsize = normal_size or size
    sc = bpy.context.scene
    vl = bpy.context.view_layer
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.render.bake.margin = 0
    sc.render.bake.use_clear = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new('World')
    sc.world.light_settings.distance = ao_dist
    mats = []
    for c in copies:
        for m in c.data.materials:
            if m and m not in mats:
                mats.append(m)
    bpy.ops.object.select_all(action='DESELECT')
    for c in copies:
        c.select_set(True)
    vl.objects.active = copies[0]
    # цвет — в 8-битную sRGB-картинку, как в bake.bake_atlas (Blender сам переводит в sRGB при записи);
    # где испечено, видно по затенению: у него та же развёртка и та же растеризация граней
    img_col = BK.new_img(name + '_albedo', size)
    img_ao = BK.new_img(name + '_ao', size, noncolor=True, float_buffer=True)
    img_nrm = BK.new_img(name + '_normal_f', nsize, noncolor=True, float_buffer=True)
    for img, s in ((img_ao, size), (img_nrm, nsize)):      # метка «не испечено»
        _set(img, np.full((s, s, 4), -1.0, dtype=np.float32))
    for kind, btype, img, smp in (('color', 'EMIT', img_col, color_samples), ('normal', 'NORMAL', img_nrm, 4),
                                  ('color', 'AO', img_ao, ao_samples)):
        BK._rewire(mats, kind, img)
        sc.cycles.samples = smp
        if btype == 'NORMAL':
            sc.render.bake.normal_space = 'TANGENT'
        bpy.ops.object.bake(type=btype)
        print('BAKED', kind, btype, '(margin 0)')
    col = _get(img_col)
    ao = _get(img_ao)
    nrm = _get(img_nrm)
    m_ao = ao[..., 0] > -0.5
    m_col = m_ao
    m_nrm = nrm[..., 0] > -0.5
    print('BAKE COVER col/ao %.1f%% nrm %.1f%%' % (m_ao.mean() * 100, m_nrm.mean() * 100))
    col3, m1 = dilate(col[..., :3], m_col, margin_px)
    ao1, m2 = dilate(ao[..., :1], m_ao, margin_px)
    nrm3, m3 = dilate(nrm[..., :3], m_nrm, margin_px)
    mean_col = col3[m1].mean(axis=0) if m1.any() else np.array([0.5, 0.5, 0.5])
    col3[~m1] = mean_col                                   # дальние пустоты — средним цветом, не чёрным
    ao1[~m2] = 1.0
    nrm3[~m3] = (0.5, 0.5, 1.0)
    col3 *= (1.0 - ao_mix) + ao_mix * np.clip(ao1, 0.0, 1.0)
    out_col = img_col
    _set(out_col, np.concatenate([np.clip(col3, 0, 1), np.ones((size, size, 1), np.float32)], axis=2))
    _set(img_ao, np.concatenate([np.repeat(ao1, 3, axis=2), np.ones((size, size, 1), np.float32)], axis=2))
    nrm8 = BK.new_img(name + '_normal', nsize, noncolor=True)
    _set(nrm8, np.concatenate([np.clip(nrm3, 0, 1), np.ones((nsize, nsize, 1), np.float32)], axis=2))
    bpy.data.images.remove(img_nrm)
    if preview_dir:
        os.makedirs(preview_dir, exist_ok=True)
        for im, nm in ((out_col, 'albedo'), (img_ao, 'ao'), (nrm8, 'normal')):
            BK.save_png(im, os.path.join(preview_dir, '%s_%s.png' % (name.lower(), nm)))
    out_col.pack()
    nrm8.pack()
    return out_col, nrm8
