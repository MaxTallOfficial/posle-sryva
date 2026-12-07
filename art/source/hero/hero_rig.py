"""Скелет героя, веса, телосложение и решатель поз (только numpy — позы можно смотреть без Blender).

Кости: root, hips, spine, chest, neck, head, shoulder/upper_arm/forearm/forearm_twist/hand .L/.R, пальцы
thumb/index/middle/ring/pinky _1…_3 .L/.R, thigh/shin/foot/toe .L/.R.
Анатомия кисти (решение пользователя 2026-12-07): фаланги гнутся только в свою сторону и в человеческих пределах
(ROM), разворот ладони делает предплечье (forearm_twist), запястье только сгибается и отклоняется. Хват считается
касанием: каждая фаланга доворачивается, пока не ляжет на рукоять радиуса R_GRIP. Локоть сам отклоняется (swivel),
чтобы запястье не вышло за пределы; check() печатает углы.

Поза — словарь чисел (см. BASE). Кисть задаётся точкой хвата g (центр кулака, гнездо hand_r/hand_l), направлением
большого пальца d (вдоль рукояти к рабочему концу) и направлением костяшек s (куда бьёт кулак) в осях героя."""
import numpy as np
import hero_parts as H
from hero_data import FINGERS
R_GRIP, R_FINGER = .0155, .0100          # рукоять наших инструментов; от оси пальца до подушечки
SHOVEL = 1.17                             # от Т-ручки до кончика полотна (самодельная; железные до 1,30)
TRIGGER = ((.087, .020, .002), (.060, -.006, .002))   # спуск от хвата (вперёд, вверх, вбок): пистолеты, длинные стволы
FORE = (.015, .023, .089)                  # цевьё от хвата правой: полуширина, низ и верх
TILT = 24                                  # рукоять лежит в ладони наискось: от сгиба указательного к основанию ладони
ROM = dict(flex=(-68, 76), dev=(-38, 24), twist=(-88, 88))   # запястье: разгибание/сгибание, к мизинцу/к большому; ладонь вниз/вверх
V = lambda *a: np.array(a, float)
unit = lambda v: v / max(np.linalg.norm(v), 1e-12)
SIDES = (('L', 1.0), ('R', -1.0))


def bones(J):
    """[(имя, родитель, голова, хвост)] — порядок от родителей к детям"""
    j = {k: V(*v) for k, v in J.items()}
    B = [('root', None, V(0, 0, 0), V(0, 0, .15)), ('hips', 'root', j['hips'], j['spine']), ('spine', 'hips', j['spine'], j['chest']),
         ('chest', 'spine', j['chest'], j['neck']), ('neck', 'chest', j['neck'], j['head']), ('head', 'neck', j['head'], j['top'])]
    for s, k in SIDES:
        m = lambda n: j[n] * V(k, 1, 1)
        L = [('shoulder', 'chest', m('clav'), m('shoulder')), ('upper_arm', 'shoulder', m('shoulder'), m('elbow')), ('forearm', 'upper_arm', m('elbow'), m('wrist')),
             ('forearm_twist', 'forearm', (m('elbow') + m('wrist')) / 2, m('wrist')), ('hand', 'forearm_twist', m('wrist'), m('knuckle'))]
        for f in FINGERS: L += [(f'{f}_{i + 1}', f'{f}_{i}' if i else 'hand', m(f'{f}{i}'), m(f'{f}{i + 1}')) for i in range(3)]
        L += [('thigh', 'hips', m('thigh'), m('knee')), ('shin', 'thigh', m('knee'), m('ankle')), ('foot', 'shin', m('ankle'), m('ball')), ('toe', 'foot', m('ball'), m('toe'))]
        B += [(f'{n}.{s}', p if p in ('chest', 'hips') else f'{p}.{s}', a, b) for n, p, a, b in L]
    return B


# ---------- веса: «тепло от костей» по сетке, допустимые кости — по части тела ----------
ALLOW = {H.HEAD: ('head', 'neck'), H.HAIR: ('head',), H.TORSO: ('neck', 'chest', 'shoulder', 'upper_arm'), H.ARMS: ('shoulder', 'upper_arm', 'forearm'),
         H.FOREARMS: ('upper_arm', 'forearm', 'forearm_twist', 'hand'), H.HANDS: ('hand',) + tuple(f'{f}_{i}' for f in FINGERS for i in (1, 2, 3)),
         H.TOP: ('hips', 'spine', 'chest', 'shoulder'), H.BOTTOM: ('hips', 'thigh'), H.LEGS: ('thigh', 'shin'), H.FEET: ('foot', 'toe')}


def weights(P, I, L, J):
    B = bones(J); names = [b[0] for b in B]; n = len(P); D = np.full((n, len(B)), 9.0)
    vl = np.zeros((n, H.N), bool)
    for k in range(H.N): vl[I[L == k].ravel(), k] = True
    for i, (nm, _, a, b) in enumerate(B):
        base = nm.split('.')[0]; side = nm[-1] if '.' in nm else None
        ok = np.zeros(n, bool)
        for k, al in ALLOW.items():
            if base in al: ok |= vl[:, k]
        if side: ok &= (P[:, 0] > 0) == (side == 'L')
        if base == 'forearm': b = (a + b) / 2
        if base == 'hand':   # ладонь — веер лучей от запястья к костяшкам
            k = V(-1 if side == 'R' else 1, 1, 1); seg = [(V(*J['wrist']) * k, V(*J[f + '0']) * k) for f in FINGERS[1:]]
        else: seg = [(a, b)]
        d = np.full(n, 9.0)
        for q0, q1 in seg:
            t = np.clip((P - q0) @ (q1 - q0) / ((q1 - q0) @ (q1 - q0)), 0, 1); d = np.minimum(d, np.linalg.norm(P - (q0 + t[:, None] * (q1 - q0)), axis=1))
        D[:, i] = np.where(ok, d, 9.0)
    near = D.argmin(1); dm = D.min(1).clip(.006)
    X = P[I]; e = {}
    W = np.zeros((len(I), 3))
    for c in range(3):
        u, v = X[:, (c + 1) % 3] - X[:, c], X[:, (c + 2) % 3] - X[:, c]
        W[:, c] = np.clip((u * v).sum(1) / np.maximum(np.linalg.norm(np.cross(u, v), axis=1), 1e-9), .05, 5) / 2
    ar = np.linalg.norm(np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]), axis=1) / 6; M = np.zeros(n)
    for c in range(3): np.add.at(M, I[:, c], ar)
    ia = np.concatenate([I[:, 1], I[:, 2], I[:, 0]]); ib = np.concatenate([I[:, 2], I[:, 0], I[:, 1]]); w = W.T.ravel()
    dia = np.zeros(n); np.add.at(dia, ia, w); np.add.at(dia, ib, w); h = M / dm ** 2; dia += h
    def A(x):
        y = dia[:, None] * x; np.add.at(y, ia, -w[:, None] * x[ib]); np.add.at(y, ib, -w[:, None] * x[ia]); return y
    R = np.zeros((n, len(B))); R[np.arange(n), near] = h; x = R / dia[:, None]; r = R - A(x); z = r / dia[:, None]; p = z.copy(); rz = (r * z).sum(0)
    for _ in range(300):
        q = A(p); al = rz / np.maximum((p * q).sum(0), 1e-30); x += al * p; r -= al * q; z = r / dia[:, None]; new = (r * z).sum(0)
        if np.abs(r).max() < 1e-7: break
        p = z + new / np.maximum(rz, 1e-30) * p; rz = new
    x = x.clip(0); x[vl[:, H.HAIR] & ~vl[:, H.HEAD]] = np.eye(len(B))[names.index('head')]
    o = np.argsort(-x, 1)[:, 4:]; np.put_along_axis(x, o, 0, 1); x[x < .01] = 0; x /= x.sum(1, keepdims=True)
    return x.astype(np.float32), names


BUILD = {'hips': .016, 'spine': .024, 'chest': .015, 'shoulder': .010, 'upper_arm': .011, 'forearm': .006, 'thigh': .015, 'shin': .007, 'neck': .006, 'head': .002}


def vnormals(P, I):
    X = P[I]; f = np.cross(X[:, 1] - X[:, 0], X[:, 2] - X[:, 0]); N = np.zeros_like(P)
    for c in range(3): np.add.at(N, I[:, c], f)
    return N / np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1e-12)


def build_shapes(P, I, W, names, L):
    """build_wide, build_slim: сдвиг по сглаженным нормалям, сила — по весам костей (у кистей, стоп и волос ноль)"""
    N = vnormals(P, I); a, b = np.concatenate([I[:, 0], I[:, 1], I[:, 2]]), np.concatenate([I[:, 1], I[:, 2], I[:, 0]])
    amt = W @ np.array([BUILD.get(n.split('.')[0], 0) for n in names]); amt[I[L == H.HAIR].ravel()] = 0
    for k in range(12):
        S = N * 1.0; np.add.at(S, a, N[b]); np.add.at(S, b, N[a]); N = S / np.maximum(np.linalg.norm(S, axis=1, keepdims=True), 1e-12)
        s = amt.copy(); c = np.ones(len(P)); np.add.at(s, a, amt[b]); np.add.at(s, b, amt[a]); np.add.at(c, a, 1); np.add.at(c, b, 1); amt = s / c
    N = N * V(1, 1, .3); d = N * amt[:, None]
    return {'build_slim': -.62 * d, 'build_wide': d}


# ---------- повороты ----------
def rot(ax, deg):
    a = np.radians(deg); ax = unit(np.asarray(ax, float)); c, s = np.cos(a), np.sin(a); x, y, z = ax
    return np.array([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s],
                     [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def eul(r):
    """(наклон вперёд, поворот влево, крен влево) в градусах"""
    return rot((0, 0, 1), r[1]) @ rot((0, 1, 0), r[2]) @ rot((1, 0, 0), r[0])


def frame(d, n):
    d = unit(d); n = unit(n - d * (n @ d)); return np.stack([d, n, np.cross(d, n)], 1)


def ik2(a, c, l1, l2, pole):
    """средний сустав двухзвенника: a → b → c, сгиб в сторону pole; c подтягивается, если не достать"""
    v = c - a; L = np.linalg.norm(v); m = (l1 + l2) * .999; u = v / max(L, 1e-9); over = max(0, L - m); L = np.clip(L, abs(l1 - l2) * 1.02, m); c = a + u * L
    x = (l1 * l1 - l2 * l2 + L * L) / (2 * L); p = unit(pole - u * (pole @ u)); return a + u * x + p * np.sqrt(max(l1 * l1 - x * x, 0)), c, over


BASE = dict(hp=V(0, 0, -.012), hr=V(0, 0, 0), sp=V(0, 0, 0), ch=V(0, 0, 0), nk=V(0, 0, 0), hd=V(0, 0, 0),
            shL=V(0, 0), shR=V(0, 0),          # ключица: вверх, вперёд (градусы)
            fL=V(0, 0, 0), fR=V(0, 0, 0),      # стопа: сдвиг лодыжки от мастер-позы
            faL=V(0, 0), faR=V(0, 0),          # стопа: носок вниз, разворот наружу
            tL=0., tR=0.,                      # пальцы ног вверх
            kL=V(.25, -1, 0), kR=V(-.25, -1, 0),
            gL=V(.265, -.035, .765), dL=V(-.25, -1, .12), sL=V(-.05, -.15, -1), eL=V(.45, 1, 0), cL=.3, wL=0., xL=0., hL=0., bL=0.,
            gR=V(-.265, -.035, .765), dR=V(.25, -1, .12), sR=V(.05, -.15, -1), eR=V(-.45, 1, 0), cR=.3, wR=0., xR=0., hR=0., bR=0.)          # c — сжатие кисти, x — палец на спуске, w — отклонение локтя, h — в кисти предмет (d и s — его оси), bL — держит цевьё, bR — спуск длинного ствола


def seg_dist(a, b, c):
    """расстояние в плоскости xz от точки c до отрезка a–b"""
    a, b, c = a[[0, 2]], b[[0, 2]], c[[0, 2]]; t = np.clip((c - a) @ (b - a) / max((b - a) @ (b - a), 1e-12), 0, 1); return np.linalg.norm(c - a - t * (b - a))


class Rig:
    def __init__(self, J):
        self.J = {k: V(*v) for k, v in J.items()}; self.B = bones(J); self.names = [b[0] for b in self.B]; self.ix = {n: i for i, n in enumerate(self.names)}
        self.h = np.array([b[2] for b in self.B]); self.par = [self.ix.get(b[1], -1) for b in self.B]; self.over = 0.0; self.rom = {}
        # гнездо кисти в мастер-позе: столбцы X (тыл / для левой — ладонь), Y (−костяшки), Z (к мизинцу)
        self.sock = {}
        for s, k in SIDES:
            kn = unit((self.J['knuckle'] - self.J['wrist']) * V(k, 1, 1)); z = unit(V(0, 1, 0) - kn * kn[1]); y = -kn; x = np.cross(y, z)
            self.palm = getattr(self, 'palm', {}); self.palm[s] = np.stack([x, y, z], 1); sg = TILT if (rot(x, 5) @ z) @ kn < 0 else -TILT; t = rot(x, sg); self.tilt = getattr(self, 'tilt', {}); self.tilt[s] = sg; self.sock[s] = t @ self.palm[s]
        self.fit_grip(); self.fit_fore()

    # ---------- пальцы (левая рука, правая — зеркало) ----------
    def axis(self, f):
        """ось сгиба: поперёк пальца; у крайних чуть наклонена — в кулаке пальцы сходятся к основанию ладони"""
        d = unit(self.J[f + '3'] - self.J[f + '0']); y = unit(V(0, 1, 0) - d * d[1]); return rot(d, dict(index=-5, middle=0, ring=5, pinky=9)[f]) @ y

    def finger(self, f, an):
        """углы трёх суставов → повороты фаланг в осях кисти"""
        if f == 'thumb':
            fl, op, tw, a2, a3 = an; d = unit(self.J['thumb1'] - self.J['thumb0']); R1 = rot((0, 1, 0), fl) @ rot((1, 0, 0), op) @ rot(d, tw); hx = V(1, 0, 0); hx = unit(hx - d * (hx @ d))
            return [R1, R1 @ rot(hx, a2), R1 @ rot(hx, a2 + a3)]
        x = self.axis(f); sp = rot(self.palm['L'][:, 0], an[3]) if len(an) > 3 else np.eye(3); return [sp @ rot(x, an[0]), sp @ rot(x, an[0] + an[1]), sp @ rot(x, an[0] + an[1] + an[2])]      # четвёртый угол — отведение пальца вбок

    def chain(self, f, an):
        p = [self.J[f + '0']]
        for i, R in enumerate(self.finger(f, an)): p.append(p[-1] + R @ (self.J[f'{f}{i + 1}'] - self.J[f'{f}{i}']))
        return p

    def at(self, p):
        """точка оси рукояти напротив точки p (ось лежит наискось)"""
        c = self.J['grip']; z = self.sock['L'][:, 2]; return c + z * ((p[1] - c[1]) / z[1])

    def fit_grip(self):
        c = self.J['grip']; need = R_GRIP + R_FINGER; self.grip = {}
        for f in FINGERS[1:]:
            an = [0., 0., 0.]
            for i, lim in enumerate((88, 105, 72)):
                best = (9, 0)
                for a in np.arange(0, lim + .1, 2):
                    an[i] = a; q = self.chain(f, an); d = seg_dist(q[i], q[i + 1], self.at(q[i]))
                    if d < need + (.002, -.0045, -.0045)[i]:   # подушечки мягкие: средняя и дальняя фаланги прижимаются
                        best = (0, a); break
                    best = min(best, (d, a))
                an[i] = best[1]
            an[1] = max(an[1], 54); an[2] = np.clip(an[2], 32, max(34, an[1] * .7)); self.grip[f] = np.array(an)
        # большой палец: ложится на рукоять рядом с указательным, подушечкой к ней
        rng = np.random.RandomState(1); lim = np.array([(0, 48), (-20, 35), (-65, 10), (0, 50), (0, 65)], float); yi = self.J['index1'][1] - .0215
        def cost(a):
            q = self.chain('thumb', a); e = 0
            for i, w in ((1, .6), (2, 1)):
                for t in (.2, .6, 1): x = q[i] * (1 - t) + q[i + 1] * t; e += w * (np.hypot(*(x - self.at(x))[[0, 2]]) - need - .001) ** 2 + 2 * max(0, x[1] - yi) ** 2 + .3 * max(0, yi - .012 - x[1]) ** 2 + 4 * max(0, x[0] - c[0]) ** 2 * (i == 1)
            return e + 1.5e-9 * (np.array(a) ** 2).sum()
        best = min(((cost(a), tuple(a)) for a in rng.uniform(lim[:, 0], lim[:, 1], (500, 5))), key=lambda x: x[0]); st = 12.
        while st > .4:
            got = False
            for a in np.clip(np.array(best[1]) + rng.normal(0, st, (40, 5)), lim[:, 0], lim[:, 1]):
                e = cost(a)
                if e < best[0]: best = (e, tuple(a)); got = True
            if not got: st *= .7
        self.grip['thumb'] = np.array(best[1])
        self.relax = dict(thumb=self.grip['thumb'] * .25, index=V(14, 18, 10), middle=V(18, 22, 13), ring=V(22, 25, 14), pinky=V(26, 27, 15))
        self.trigger = [self.fit_trigger(t) for t in TRIGGER]

    def fit_trigger(self, target):
        """указательный на спуске: подушечка — в точке спуска, фаланги идут вдоль рамки снаружи, а не сквозь неё"""
        target = V(*target); S, g = self.sock['L'], self.J['grip']; A = np.stack([-S[:, 1], -S[:, 2], S[:, 0]], 1); rng = np.random.RandomState(3); lim = np.array([(-8, 60), (0, 75), (0, 45), (-22, 22)], float)
        def cost(a):
            c = [(p - g) @ A for p in self.chain('index', a)]; pad = c[2] * .3 + c[3] * .7; e = ((pad - target) ** 2 * V(1, 1, .6)).sum()
            for u, v, ts in ((c[0], c[1], (.6, 1)), (c[1], c[2], (.3, .6, .9))):
                for t in ts: e += .6 * max(0, (u + (v - u) * t)[2] + .016) ** 2
            return e + 3e-9 * (np.asarray(a) ** 2).sum() + 4e-8 * max(0, a[2] - .8 * a[1] - 5) ** 2
        best = min(((cost(a), tuple(a)) for a in rng.uniform(lim[:, 0], lim[:, 1], (600, 4))), key=lambda x: x[0])
        for st in (10, 6, 3, 1.5, .8, .4):
            for a in np.clip(np.array(best[1]) + rng.normal(0, st, (90, 4)), lim[:, 0], lim[:, 1]): best = min(best, (cost(a), tuple(a)), key=lambda x: x[0])
        return np.array(best[1])

    def fit_fore(self):
        """левая кисть на цевье: ложа — брусок FORE, пальцы ложатся по бокам и не смыкаются сквозь неё"""
        from hero_anims import finish
        q = finish({**BASE, 'gR': V(0, 0, 0), 'dR': V(0, 0, 1), 'sR': V(0, -1, 0), 'two': 1., 'off': .30}, 'rifle'); d = unit(q['dL']); kn = unit(q['sL'] - d * (d @ q['sL'])); Z, Y = -d, -kn
        Rh = np.stack([np.cross(Y, Z), Y, Z], 1) @ rot((1, 0, 0), -self.tilt['L']) @ self.palm['L'].T; w, lo, hi = FORE
        def dist(a, b):
            """просвет между отрезком фаланги и бруском (внутри — меньше нуля)"""
            x = np.array([q['gL'] + Rh @ (a + (b - a) * t - self.J['grip']) for t in (.15, .4, .7, 1)]); e = np.stack([abs(x[:, 0]) - w, abs(x[:, 2] - (lo + hi) / 2) - (hi - lo) / 2], 1)
            return np.linalg.norm(e.clip(0), axis=1) + e.max(1).clip(None, 0)
        self.fore = {}
        for f in FINGERS[1:]:
            def cost(an): c = self.chain(f, an); e = np.concatenate([dist(c[i], c[i + 1]) * (.5, 1, 1.3)[i] - R_FINGER * (.5, 1, 1.3)[i] for i in range(3)]); return (np.where(e < 0, 5 * e, e) ** 2).sum()
            an = min(((a, m, .55 * m) for a in np.arange(0, 86, 4) for m in np.arange(6, 100, 4)), key=cost)
            self.fore[f] = np.array(an)
        rng = np.random.RandomState(2); lim = np.array([(-10, 48), (-25, 35), (-65, 10), (0, 45), (0, 50)], float)
        def cost(a): c = self.chain('thumb', a); e = np.concatenate([dist(c[1], c[2]), dist(c[2], c[3])]) - R_FINGER; tip = (q['gL'] + Rh @ (c[3] - self.J['grip']))[1]; return (np.where(e < 0, 4 * e, e) ** 2).sum() + 4 * max(0, tip + .335) ** 2 + 2e-9 * (np.asarray(a) ** 2).sum()
        best = min(((cost(a), tuple(a)) for a in rng.uniform(lim[:, 0], lim[:, 1], (400, 5))), key=lambda x: x[0])
        for st in (10, 6, 3, 1.5, .8):
            for a in np.clip(np.array(best[1]) + rng.normal(0, st, (80, 5)), lim[:, 0], lim[:, 1]): best = min(best, (cost(a), tuple(a)), key=lambda x: x[0])
        self.fore['thumb'] = np.array(best[1])

    def fingers(self, c, trig=0.0, fore=0.0, long=0.0):
        """c: 0 — раскрыта, 0,3 — расслаблена, 1 — держит рукоять; trig — указательный на спуске"""
        o = {}
        for f in FINGERS:
            a = self.relax[f] * (c / .3) if c <= .3 else self.relax[f] + (self.grip[f] - self.relax[f]) * (c - .3) / .7
            if f == 'index' and trig: a = np.append(a, 0) * (1 - trig) + (self.trigger[0] * (1 - long) + self.trigger[1] * long) * trig
            o[f] = a * (1 - fore) + self.fore[f] * fore if fore else a
        return o

    # ---------- рука ----------
    def arm(self, q, s, k, a, sw):
        """a — плечо; sw — отклонение локтя вокруг линии плечо — запястье, градусы"""
        J = self.J; m = V(k, 1, 1); d = unit(q['d' + s]); kn = q['s' + s]; kn = unit(kn - d * (kn @ d)); Z, Y = -d, -kn; F = np.stack([np.cross(Y, Z), Y, Z], 1); free = 1 - q.get('h' + s, 0.)
        Rh = F @ rot((1, 0, 0), -self.tilt[s] * (1 - free)) @ self.palm[s].T      # sock = palm · Rx(tilt): с предметом — оси рукояти, без него — оси ладони
        sh, e0, w0 = J['shoulder'] * m, J['elbow'] * m, J['wrist'] * m; wr = q['g' + s] - Rh @ (J['grip'] * m - w0); pole = rot(wr - a, k * sw) @ unit(q['e' + s])
        el, w2, ov = ik2(a, wr, np.linalg.norm(e0 - sh), np.linalg.norm(w0 - e0), pole); n0 = np.cross(e0 - sh, w0 - e0); n1 = np.cross(el - a, w2 - el)
        if np.linalg.norm(n1) < 1e-5: n1 = np.cross(pole, el - a) * -1
        Ru = frame(el - a, n1) @ frame(e0 - sh, n0).T; Rf = frame(w2 - el, n1) @ frame(w0 - e0, n0).T; ax = unit(w2 - el)
        t = Rh @ Rf.T; qv = V(t[2, 1] - t[1, 2], t[0, 2] - t[2, 0], t[1, 0] - t[0, 1]); tw = np.degrees(2 * np.arctan2(qv @ ax, 1 + np.trace(t))); tw = (tw + 180) % 360 - 180
        r = (rot(ax, tw) @ Rf).T @ Rh; an = np.degrees(np.arccos(np.clip((np.trace(r) - 1) / 2, -1, 1))); v = V(r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1]); v = unit(v) * an if an > 1e-3 else v * 0
        S = self.palm[s]; rom = dict(flex=k * (v @ S[:, 2]), dev=v @ S[:, 0], twist=-k * tw)
        return Ru, Rf, Rh, ax, tw, ov, rom, el

    @staticmethod
    def excess(rom): return {n: max(ROM[n][0] - x, 0, x - ROM[n][1]) for n, x in rom.items()}

    def _trunk(self, q, put, R):
        ix = self.ix; put('root', np.eye(3)); put('hips', eul(q['hr']), self.h[ix['hips']] + q['hp'])
        for b, a, k in (('spine', 'hips', 'sp'), ('chest', 'spine', 'ch'), ('neck', 'chest', 'nk'), ('head', 'neck', 'hd')): put(b, R[ix[a]] @ eul(q[k]))
        for s, k in SIDES: up, fw = q['sh' + s]; put('shoulder.' + s, R[ix['chest']] @ rot((0, 0, 1), -k * fw) @ rot((0, 1, 0), -k * up))

    def _new(self):
        R = np.repeat(np.eye(3)[None], len(self.B), 0); T = self.h.copy()
        def put(b, Rw, at=None):
            i = self.ix[b]; pr = self.par[i]; T[i] = at if at is not None else T[pr] + R[pr] @ (self.h[i] - self.h[pr]) if pr >= 0 else self.h[i]; R[i] = Rw
        return R, T, put

    def plan(self, poses, loop=False):
        """отклонение локтей на весь клип: запястье в пределах, локоть не входит в тело, движение плавное"""
        G = np.arange(-80, 81, 8.); out = [dict(p) for p in poses]
        for s, k in SIDES:
            E = np.zeros((len(poses), len(G)))
            for i, p in enumerate(poses):
                q = {**BASE, **p}; R, T, put = self._new(); self._trunk(q, put, R); j = self.ix['shoulder.' + s]; a = T[j] + R[j] @ (self.J['shoulder'] * V(k, 1, 1) - self.h[j])
                hb = R[self.ix['chest']] @ V(k, 0, 0)
                for g, sw in enumerate(G):
                    *_, rom, el = self.arm(q, s, k, a, sw); x = self.excess(rom); soft = sum((v / ROM[n][1]) ** 2 for n, v in rom.items())
                    E[i, g] = sum(v * v for v in x.values()) * .05 + soft * .25 + (sw / 60) ** 2 * .6 + 400 * max(0, .03 - (el - a) @ hb) ** 2 * 4
            D = (G[:, None] - G[None]) ** 2 / 8 ** 2 * .35; C = E.copy(); B = np.zeros_like(E, int); rep = 2 if loop else 1
            E2 = np.vstack([E] * rep); C = E2.copy(); B = np.zeros(E2.shape, int)
            for i in range(1, len(E2)): t = C[i - 1][None] + D; B[i] = t.argmin(1); C[i] += t.min(1)
            j = C[-1].argmin(); path = [j]
            for i in range(len(E2) - 1, 0, -1): j = B[i, j]; path.append(j)
            w = G[np.array(path[::-1])]; n = len(poses)
            if loop: w = np.concatenate([w[n:n + n // 2], w[n // 2:n]]) if n > 2 else w[:n]; w[-1] = w[0]
            for _ in range(5):
                e = np.concatenate([[w[-2] if loop else w[0]], w, [w[1] if loop else w[-1]]]); w = (e[:-2] + 2 * e[1:-1] + e[2:]) / 4
            for p, x in zip(out, w): p['w' + s] = float(x)
        return out

    def solve(self, p):
        """→ R (кости, 3, 3) поворот от мастер-позы, T (кости, 3) новое место головы кости"""
        q = {**BASE, **p}; ix, h = self.ix, self.h; self.over = 0.0; R, T, put = self._new(); self._trunk(q, put, R)
        pt = lambda b, x: T[ix[b]] + R[ix[b]] @ (x - h[ix[b]])
        for s, k in SIDES:
            J = {a: v * V(k, 1, 1) for a, v in self.J.items()}; M = np.diag([k, 1., 1.])
            Ru, Rf, Rh, ax, tw, ov, rom, _ = self.arm(q, s, k, pt('shoulder.' + s, J['shoulder']), q['w' + s]); self.over = max(self.over, ov); self.rom[s] = rom
            put('upper_arm.' + s, Ru); put('forearm.' + s, rot(ax, .25 * tw) @ Rf); put('forearm_twist.' + s, rot(ax, .85 * tw) @ Rf); put('hand.' + s, Rh)
            for f, an in self.fingers(q['c' + s], q['x' + s], *((q['bL'], 0.) if s == 'L' else (0., q['bR']))).items():
                for i, r in enumerate(self.finger(f, an)): put(f'{f}_{i + 1}.{s}', Rh @ M @ r @ M)
            # нога
            a = pt('hips', J['thigh']); an = J['ankle'] + q['f' + s]; l1, l2 = np.linalg.norm(J['knee'] - J['thigh']), np.linalg.norm(J['ankle'] - J['knee'])
            kn, a2, ov = ik2(a, an, l1, l2, unit(q['k' + s])); self.over = max(self.over, ov); x1 = np.cross(unit(a2 - a), unit(q['k' + s])); x1 = x1 if np.linalg.norm(x1) > 1e-4 else V(1, 0, 0)
            x0 = np.cross(unit(J['ankle'] - J['thigh']), unit(V(.25 * k, -1, 0)))
            put('thigh.' + s, frame(kn - a, x1) @ frame(J['knee'] - J['thigh'], x0).T); put('shin.' + s, frame(a2 - kn, x1) @ frame(J['ankle'] - J['knee'], x0).T)
            pit, yaw = q['fa' + s]; Rt = rot((0, 0, 1), k * yaw) @ rot((1, 0, 0), pit); put('foot.' + s, Rt); put('toe.' + s, Rt @ rot((1, 0, 0), -q['t' + s]))
        return R, T

    def skin(self, P, W, p):
        R, T = self.solve(p); X = np.zeros_like(P)
        for i in range(len(self.B)):
            m = W[:, i] > 0
            if m.any(): X[m] += W[m, i, None] * ((P[m] - self.h[i]) @ R[i].T + T[i])
        return X

    def socket(self, p, s='R'):
        """место и поворот гнезда кисти в позе"""
        R, T = self.solve(p); k = 1 if s == 'L' else -1; i = self.ix['hand.' + s]; return R[i] @ (self.J['grip'] * V(k, 1, 1) - self.h[i]) + T[i], R[i] @ self.sock[s]

    # ---------- подгонка ключа: руки достают, запястья в пределах, руки и рукоять не в теле ----------
    def tune(self, pose, fin, verbose=''):
        """fin(поза) сажает левую кисть на предмет. Меняем понемногу корпус, плечи и кисти; авторская поза — притяжение"""
        base = {**BASE, **pose}; two = base.get('two', 0) > .5
        var = [('hp', i, .07) for i in range(3)] + [('hr', 0, 12), ('hr', 1, 12), ('sp', 0, 12), ('sp', 1, 12), ('ch', 0, 12), ('ch', 1, 12)]
        var += [(a + s, i, 9) for s in 'LR' for a, i in (('sh', 0), ('sh', 1))] + [('w' + s, None, 45) for s in 'LR']
        hands = 'R' if two else 'RL'; var += [('g' + s, i, .06) for s in hands for i in range(3)] + [('r' + s, i, 16) for s in hands for i in range(3)]
        def make(x):
            p = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in base.items()}; rv = dict(L=np.zeros(3), R=np.zeros(3))
            for (n, i, sc), v in zip(var, x):
                if n in ('rL', 'rR'): rv[n[1]][i] = v * sc
                elif i is None: p[n] = p[n] + v * sc
                else: p[n][i] += v * sc
            for s in 'LR':
                a = np.linalg.norm(rv[s])
                if a > 1e-6: M = rot(rv[s], a); p['d' + s] = M @ p['d' + s]; p['s' + s] = M @ p['s' + s]
            return p
        def res(x):
            p = fin(make(x)); R, T, put = self._new(); self._trunk(p, put, R); ix, h = self.ix, self.h; pt = lambda b, v: T[ix[b]] + R[ix[b]] @ (v - h[ix[b]]); r = [x * .55]
            ax0, ax1 = pt('hips', h[ix['hips']]), pt('neck', h[ix['neck']]); hc = pt('head', V(0, .02, 1.59)); fx = R[ix['chest']] @ V(1, 0, 0)
            for s, k in SIDES:
                m = V(k, 1, 1); a = pt('shoulder.' + s, self.J['shoulder'] * m); *_, ov, rom, el = self.arm(p, s, k, a, p['w' + s]); ex = self.excess({n: v * 1.06 for n, v in rom.items()})
                g = p['g' + s]; t = np.clip((g - ax0) @ (ax1 - ax0) / ((ax1 - ax0) @ (ax1 - ax0)), 0, 1); dq = g - ax0 - t * (ax1 - ax0); dt = np.hypot(dq @ fx / 1.15, np.linalg.norm(dq - fx * (dq @ fx)))
                te = np.clip((el - ax0) @ (ax1 - ax0) / ((ax1 - ax0) @ (ax1 - ax0)), 0, 1); de = np.linalg.norm(el - ax0 - te * (ax1 - ax0))
                hp = pt('hips', self.J['thigh'] * m); lg = np.linalg.norm(self.J['ankle'] * m + p['f' + s] - hp) - .999 * (np.linalg.norm(self.J['knee'] - self.J['thigh']) + np.linalg.norm(self.J['ankle'] - self.J['knee']))
                r.append([ov / .006, max(0, lg) / .006, max(0, .20 - dt) / .03, max(0, .19 - de) / .03, max(0, .19 - np.linalg.norm(g - hc)) / .03, max(0, .045 - g[2]) / .01] + [v / 3 for v in ex.values()])
                # фонарь на груди: предплечье и кисть обходят коробку
                ln = pt('chest', V(-.085, -.205, 1.25)); r.append([max(0, .125 - min(np.linalg.norm(el + (g - el) * u - ln) for u in (.35, .6, .8, 1))) / .02])
            if p.get('tz', 9) < 5:      # лопата: полотно на нужной высоте, вся Т-ручка перед грудью
                d, sv = unit(p['dR']), p['sR']; sv = unit(sv - d * (sv @ d)); r.append([(p['gR'] + sv * SHOVEL - V(0, 0, p['tz']))[2] / .008]); fw = R[ix['chest']] @ V(0, -1, 0)
                for u in (-.10, .10): b = p['gR'] + d * u; t = np.clip((b - ax0) @ (ax1 - ax0) / ((ax1 - ax0) @ (ax1 - ax0)), 0, 1); r.append([max(0, .205 - (b - ax0 - t * (ax1 - ax0)) @ fw) / .015])
            if p['xR'] > .5: r.append([unit(p['sR'])[0] / .004])      # ствол смотрит туда же, куда герой
            if two:
                d = unit(p['dR']); t = np.clip((hc - p['gR']) @ d, -.45, .4); r.append([max(0, .16 - np.linalg.norm(p['gR'] + d * t - hc)) / .02])
            return np.concatenate(r)
        best = None
        for w0 in (0, 1.2, -1.2):
            x = np.zeros(len(var)); x[[i for i, v in enumerate(var) if v[1] is None]] = w0; r = res(x); lam = .3
            for _ in range(22):
                Jm = np.stack([(res(x + e) - r) / .02 for e in np.eye(len(x)) * .02], 1); st = np.linalg.solve(Jm.T @ Jm + lam * np.eye(len(x)), -Jm.T @ r); n = np.linalg.norm(st); st *= min(1, 1.2 / max(n, 1e-9)); r2 = res(x + st)
                if r2 @ r2 < r @ r: dn = r @ r - r2 @ r2; x, r, lam = x + st, r2, lam * .5; done = dn < 1e-3
                else: lam *= 4; done = lam > 1e4
                if done: break
            if best is None or r @ r < best[0]: best = (r @ r, x, r)
            if best[0] < 1.5: break
        return make(best[1]), float(best[0]), float((best[2][len(var):] ** 2).sum())
