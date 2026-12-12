"""Бетон посветлее, до тона концепта: правятся только тексели граней бетона (ржавчина прутьев не трогается)."""
import bpy, numpy as np

TARGET = (162, 143, 123)   # тёплый светло-серый, средний цвет бетона на концепте


def _mask(mesh, faces, W, H, grow):
    uv = mesh.uv_layers.active.data
    m = np.zeros((H, W), bool)
    for i in faces:
        p = mesh.polygons[i]
        T = np.array([uv[l].uv[:] for l in p.loop_indices], float) * (W, H)
        for k in range(1, len(T) - 1):
            a, b, c = T[0], T[k], T[k + 1]
            x0, y0 = np.floor(np.minimum(np.minimum(a, b), c)).astype(int) - grow
            x1, y1 = np.ceil(np.maximum(np.maximum(a, b), c)).astype(int) + grow
            x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, W - 1), min(y1, H - 1)
            if x1 <= x0 or y1 <= y0:
                continue
            X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            d = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
            if abs(d) < 1e-9:
                continue
            inside = np.ones(X.shape, bool)
            for s, e in ((a, b), (b, c), (c, a)):
                L = np.hypot(*(e - s)) + 1e-9
                inside &= ((e[0] - s[0]) * (Y - s[1]) - (e[1] - s[1]) * (X - s[0])) * np.sign(d) / L >= -grow
            m[y0:y1 + 1, x0:x1 + 1] |= inside
    return m


def lighten(o, faces):
    mat = o.data.materials[o.data.polygons[faces[0]].material_index]
    img = next(n for n in mat.node_tree.nodes if n.bl_idname == 'ShaderNodeTexImage').image
    W, H = img.size
    px = np.empty(W * H * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(H, W, 4)
    core = _mask(o.data, faces, W, H, 0)
    rest = sorted(set(range(len(o.data.polygons))) - set(faces))
    area = _mask(o.data, faces, W, H, 4) & ~(_mask(o.data, rest, W, H, 0) & ~core)
    rgb = px[..., :3][area]
    lum = rgb @ np.array((0.3, 0.59, 0.11), np.float32)
    flat = rgb * 0.85 + lum[:, None] * 0.15
    mean = (px[..., :3][core] * 0.85 + (px[..., :3][core] @ np.array((0.3, 0.59, 0.11), np.float32))[:, None] * 0.15).mean(0)
    out = flat * (np.array(TARGET, np.float32) / 255 / mean)
    rng = np.random.default_rng(7)
    grain = np.ones((H, W), np.float32)
    for cell, amp in ((64, 0.07), (20, 0.06)):   # пятна щебня, чтобы гладкий верх читался бетоном
        low = rng.uniform(-amp, amp, (H // cell + 2, W // cell + 2)).astype(np.float32)
        jy = (np.arange(H)[:, None] + rng.integers(-3, 4, (H, W))) // cell
        jx = (np.arange(W)[None, :] + rng.integers(-3, 4, (H, W))) // cell
        grain += low[np.clip(jy, 0, H // cell + 1), np.clip(jx, 0, W // cell + 1)]
    k = 0.62   # светлые грани не выбиваются в белое, рисунок на них остаётся
    out = np.where(out > k, k + (out - k) * 0.28, out) * grain[area][:, None]
    px[..., :3][area] = np.clip(out, 0, 0.86)
    img.pixels.foreach_set(px.ravel())
    img.update()
    img.pack()
    print('TONE', [int(v * 255) for v in mean], '->', TARGET)
