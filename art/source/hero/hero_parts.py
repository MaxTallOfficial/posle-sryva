"""Деление мастер-сетки на части по цвету текстуры и месту (только numpy, без Blender).
Части: body_head, hair, body_torso (кожа над майкой), body_arms, body_forearms, body_hands, cloth_top, cloth_bottom,
body_legs, body_feet.
Одежда у мастер-модели — одна сетка с телом; голого тела под майкой и шортами нет, поэтому зоны торса и бёдер
живут в cloth_top и cloth_bottom: новая вещь прячет их целиком (hides)."""
import numpy as np
HEAD, HAIR, TORSO, ARMS, FOREARMS, HANDS, TOP, BOTTOM, LEGS, FEET = range(10)
NAMES = ['body_head', 'hair', 'body_torso', 'body_arms', 'body_forearms', 'body_hands', 'cloth_top', 'cloth_bottom', 'body_legs', 'body_feet']
N = len(NAMES)


def sample(T, uv):
    """T — картинка строками сверху вниз, uv — как в Blender (v снизу)"""
    h, w = T.shape[:2]
    return T[np.clip(((1 - uv[..., 1] % 1) * h).astype(int), 0, h - 1), np.clip((uv[..., 0] % 1 * w).astype(int), 0, w - 1)]


def neighbors(I):
    """пары соседних граней через общее ребро"""
    e = np.sort(np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]), 1); f = np.tile(np.arange(len(I)), 3)
    k = e[:, 0].astype(np.int64) * (I.max() + 1) + e[:, 1]; o = np.argsort(k, kind='stable'); k, f = k[o], f[o]
    s = np.where(k[1:] == k[:-1])[0]; return f[s], f[s + 1]


def components(mask, a, b):
    lab = np.where(mask, np.arange(len(mask)), -1); ok = mask[a] & mask[b]; a, b = a[ok], b[ok]
    while True:
        new = lab.copy(); m = np.minimum(lab[a], lab[b]); np.minimum.at(new, a, m); np.minimum.at(new, b, m)
        new = np.where(new >= 0, new[new], -1)
        if (new == lab).all(): return lab
        lab = new


def smooth(lab, a, b, n, it=6):
    for _ in range(it):
        v = np.zeros((len(lab), n)); v[np.arange(len(lab)), lab] += 1.01
        np.add.at(v, (a, lab[b]), 1); np.add.at(v, (b, lab[a]), 1); lab = v.argmax(1)
    return lab


def keep_big(lab, a, b, n, area, min_share=0.02):
    """мелкие островки отдать соседям"""
    lab = lab.copy()
    for k in range(n):
        c = components(lab == k, a, b); tot = area[lab == k].sum()
        ids = np.unique(c[c >= 0])
        for i in ids:
            m = c == i
            if area[m].sum() >= min_share * tot: continue
            nb = np.concatenate([lab[b[m[a] & ~m[b]]], lab[a[m[b] & ~m[a]]]])
            if len(nb): lab[m] = np.bincount(nb, minlength=n).argmax()
    return lab


def materials(P, I, uv, T):
    """0 кожа, 1 волосы, 2 майка, 3 шорты — по цвету мастер-текстуры"""
    bar = np.array([[1, 1, 1], [4, 1, 1], [1, 4, 1], [1, 1, 4]], float); bar /= bar.sum(1, keepdims=True)
    c = np.median(np.stack([sample(T, (uv * w[None, :, None]).sum(1)) for w in bar]), 0)
    mx, mn = c.max(1), c.min(1); sat = (mx - mn) / np.maximum(mx, 1e-3); z = P[I].mean(1)
    cloth = (sat < 0.22) & (mx < 0.5) & (z[:, 2] < 1.45) & (z[:, 2] > 0.55)
    hair = ~cloth & (z[:, 2] > 1.35) & (mx < 0.56)
    tie = (sat < 0.3) & (mx < 0.45) & (z[:, 2] > 1.5) & (z[:, 1] > 0.05)  # резинка хвоста — к волосам
    m = np.where(cloth, 2, np.where(hair | tie, 1, 0))
    a, b = neighbors(I); X = P[I]; ar = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) / 2
    m = smooth(m, a, b, 3); m = keep_big(m, a, b, 3, ar, 0.04)
    # причёска — самый большой кусок; брови и борода остаются на голове
    h = components(m == 1, a, b); i, n = np.unique(h[h >= 0], return_counts=True); m[(m == 1) & (h != i[n.argmax()])] = 0
    return m, c, a, b, ar


def parts(P, I, uv, T, J):
    """J — суставы (hero_rig.JOINTS); возвращает номер части на каждую грань"""
    m, c, a, b, ar = materials(P, I, uv, T); z = P[I].mean(1)
    lum = c @ np.array([.3, .59, .11])
    g = m == 2
    # граница майки и шортов — нижний край майки: самый резкий перепад яркости по высоте
    zz = np.arange(0.80, 1.06, 0.01); d = [np.median(lum[g & (abs(z[:, 2] - q - .03) < .02)]) - np.median(lum[g & (abs(z[:, 2] - q + .03) < .02)]) for q in zz]
    hem = zz[int(np.argmax(d))]; print('PARTS hem z', round(float(hem), 3))
    thr = (np.median(lum[g & (z[:, 2] > hem + .05)]) + np.median(lum[g & (z[:, 2] < hem - .05)])) / 2
    near = abs(z[:, 2] - hem) < .03
    top = g & np.where(near, lum > thr, z[:, 2] > hem)
    L = np.full(len(I), HEAD)
    L[m == 1] = HAIR; L[top] = TOP; L[g & ~top] = BOTTOM
    s = m == 0
    wr, el, sh, an = (np.array(J[k]) for k in ('wrist', 'elbow', 'shoulder', 'ankle'))
    x = np.abs(z[:, 0]); pa = np.stack([x, z[:, 1], z[:, 2]], 1)
    arm = s & (x > 0.12) & (z[:, 2] < 1.45) & (z[:, 2] > 0.6) & ~((x < .22) & (z[:, 2] < .85))
    hand = arm & (((pa - wr) @ ((wr - el) / np.linalg.norm(wr - el))) > 0.0)
    leg = s & (z[:, 2] < 0.85) & ~arm
    ax = lambda p, q: (pa - p) @ ((q - p) / np.linalg.norm(q - p))
    L[arm] = ARMS; L[arm & (ax(sh, el) < 0.03)] = TORSO
    L[arm & (ax(el, wr) > 0) & (z[:, 2] < el[2] + .05)] = FOREARMS; L[hand] = HANDS; L[leg] = LEGS; L[leg & (z[:, 2] < an[2])] = FEET
    # грудь и плечи над майкой — торс, голова с шеей — выше ключиц
    L[s & ~arm & ~leg & (z[:, 2] < J['neck'][2] - .02)] = TORSO
    # брови девушки касаются пряди и уходят в волосы — возвращаем лицу
    L[(L == HAIR) & (x < .0665) & (z[:, 1] < -.08) & (z[:, 2] > 1.563) & (z[:, 2] < 1.594)] = HEAD
    L = smooth(L, a, b, N, 4); return keep_big(L, a, b, N, ar, 0.03)


def importance(P, I, L, J):
    """важность вершин при сжатии: лицо и кисти подробнее, сгибы суставов плотнее, волосы — чтобы на силуэте не было граней"""
    base = {HEAD: 5.0, HAIR: 2.6, HANDS: 13.0, FEET: 1.3, TORSO: 1.0, TOP: .55, BOTTOM: .55, ARMS: .9, FOREARMS: 1.0, LEGS: .65}
    w = np.zeros(len(P))
    for k, v in base.items(): w[I[L == k].ravel()] = np.maximum(w[I[L == k].ravel()], v)
    q = P.copy(); q[:, 0] = np.abs(q[:, 0])
    for j, r, k in (('shoulder', .10, 3), ('elbow', .07, 4), ('wrist', .05, 2), ('thigh', .13, 2.5), ('knee', .09, 4), ('ankle', .06, 3)):
        d = np.linalg.norm(q - np.array(J[j]), axis=1); w *= 1 + (k - 1) * np.clip(1.5 - d / r, 0, 1)
    f = (P[:, 1] < -.04) & (np.abs(P[:, 0]) < .08) & (P[:, 2] > 1.46) & (P[:, 2] < 1.64); w[f] *= 2.5   # лицо
    return w


def charts(P, I, L, J):
    """куски развёртки: часть × сторона (перёд/зад, левая/правая); шов — граница кусков. Волосы отдельно (smart project)"""
    a, b = neighbors(I); X = P[I]; c = X.mean(1); n = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); ar = np.linalg.norm(n, axis=1); n /= np.maximum(ar, 1e-12)[:, None]
    x = np.abs(c[:, 0]); left = c[:, 0] > 0; q = np.stack([x, c[:, 1], c[:, 2]], 1)
    def behind(p0, p1):
        """позади оси кости"""
        p0, p1 = np.array(J[p0]), np.array(J[p1]); t = np.clip((q - p0) @ (p1 - p0) / ((p1 - p0) @ (p1 - p0)), 0, 1); return q[:, 1] > (p0 + t[:, None] * (p1 - p0))[:, 1]
    s = np.zeros(len(I), int)
    for k in (TORSO, TOP, BOTTOM): s[L == k] = (n[:, 1] > 0)[L == k]
    for k, j in ((ARMS, ('shoulder', 'elbow')), (FOREARMS, ('elbow', 'wrist')), (LEGS, None)):
        bk = behind(*j) if j else np.where(c[:, 2] > J['knee'][2], behind('thigh', 'knee'), behind('knee', 'ankle')); s[L == k] = (bk + 2 * left)[L == k]
    s[L == HANDS] = ((n[:, 0] * np.sign(c[:, 0]) > -.1) + 2 * left)[L == HANDS]                      # тыл и ладонь
    ft = np.array(J['toe']) - np.array(J['ankle']); side = (q[:, 0] - J['ankle'][0]) * ft[1] - (q[:, 1] - J['ankle'][1]) * ft[0] > 0
    s[L == FEET] = (np.where(n[:, 2] < -.6, 2, side) + 3 * left)[L == FEET]
    ear = (x > .084) & (c[:, 2] > 1.48) & (c[:, 1] > -.02)
    s[L == HEAD] = np.where(ear, 2 + left, (c[:, 1] > .045) & (c[:, 2] < 1.53))[L == HEAD]
    ch = L * 8 + s; u, ch = np.unique(ch, return_inverse=True); ch = ch.ravel()
    for _ in range(3):
        new = smooth(ch, a, b, len(u), 3); ch = np.where(L[a].size and (u[new] // 8 == L), new, ch)
    # волосы: пряди группами по направлению и месту, а не сотнями клочков
    hm = L == HAIR; idx = np.where(hm)[0]; K = 44 if len(idx) > 2000 else 20; f = np.concatenate([n[idx] * .075, c[idx]], 1); cen = f[[0]]
    for _ in range(K - 1): cen = np.vstack([cen, f[((f[:, None] - cen[None]) ** 2).sum(2).min(1).argmax()]])
    for _ in range(15):
        k = ((f[:, None] - cen[None]) ** 2).sum(2).argmin(1); cen = np.array([np.average(f[k == i], 0, ar[idx][k == i]) if (k == i).any() else cen[i] for i in range(K)])
    base = len(u); ch = ch.copy(); ch[idx] = base + k; u = np.concatenate([u, np.full(K, HAIR * 8)])
    new = smooth(ch, a, b, len(u), 4); ch = np.where(u[new] // 8 == L, new, ch)
    for _ in range(2):
        new = keep_big(ch, a, b, len(u), ar, .08); ch = np.where(u[new] // 8 == L, new, ch)
    return ch, u
