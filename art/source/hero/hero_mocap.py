"""Движения героев из Tripo (motion/female.npz, см. mocap_read.py) → кадры клипов на нашем скелете: [(R, T)] как у Rig.solve.
Корпус, ноги и локти — из записи Tripo. Наши — хват пальцев, посадка обеих кистей на рукоять, нарезка на клипы и движение на месте.
Проверка чисел: python3 art/source/hero/hero_mocap.py female male"""
import os, sys
import numpy as np
from hero_rig import V, unit, rot, frame, SIDES, BASE
from hero_anims import finish
FPS = 30
Z = None
# k — ключи (секунда клипа, запись, кадр записи); между ключами одной записи время идёт по ней, между разными — плавный переход
# mir — зеркало (в замахах Tripo ведущая рука левая); up — насколько распрямить корпус (0…1); hd — поднять голову, градусы
K = lambda src, *p: [(t, src, f) for t, f in p]
CLIPS = {
    # стойка — из середины записи (кадры 225–400): стопы на ширине плеч, вес уходит на правую ногу и обратно, голова оглядывается.
    # Начало записи (стопы вместе, голова вниз, за 3 с почти ни одного движения) давало стойку «смирно». open — руки не по швам; up и hd — спина ровнее и взгляд вперёд, а не в землю (камера смотрит сверху под 45°)
    'idle': dict(auto=('idle', 120, 150, 225, 400), loop=True, open=7, up=.4, hd=5),
    'walk': dict(auto=('walk', 24, 45), loop=True, gait=True),
    'run': dict(auto=('run', 15, 30), loop=True, gait=3.6, up=.35),
    'chop_side': None,
    'chop_down': dict(k=K('slash', (0, 37), (.48, 54), (.68, 63), (.82, 76), (1.25, 105)), mir=True, loop=True, tool='axe', hit=.68, up=.38),
    'pick_strike': dict(k=K('slash', (0, 35), (.55, 54), (.78, 63), (.95, 78), (1.4, 105)), mir=True, loop=True, tool='axe', hit=.78, off=.36, up=.38),
    'pick_pry': dict(k=K('slash', (0, 35), (.45, 54), (.62, 63), (1.1, 92), (1.5, 105)), mir=True, loop=True, tool='axe', hit=1.0, off=.36, up=.38),
    'dig': dict(k=K('shovel', (0, 146), (.45, 160), (.85, 172), (1.10, 178), (1.6, 146)), cut=(1.10, 1.6), loop=True, tool='shovel', hit=.45, up=.15),
    'gather': dict(k=K('gather', (0, 8), (.62, 38), (.80, 46), (1.5, 76)), hit=.66, grab=(.5, .7)),
    'plant': dict(k=K('gather', (0, 14), (.38, 38), (.50, 44), (.9, 66)), hit=.42),
    'work_loop': dict(k=K('work2', (0, 52), (1.2, 88)), loop=True, hit=.6, up=.62, cR=.95, cL=.6),
    'open': dict(k=K('open', (0, 8), (.40, 36), (.60, 58), (.95, 80), (1.2, 88)), hit=.6, up=.2),
    'tool_break': dict(k=K('chop_side', (0, 5), (.25, 10), (.9, 26)), mir=True, tool='axe', hit=.05),
    'pull_board': dict(k=K('pull', (0, 44), (.9, 60), (1.3, 72), (2.0, 100)), hit=1.3, cR=.8, cL=.8),
    'aim_pistol': dict(k=K('pistol', (0, 10), (2.0, 50)), loop=True, tool='gun', hd=22),
    'shoot_pistol': dict(k=K('pistol', (0, 10), (.34, 14)), tool='gun', hit=0., hd=22, kick=.34),
    'aim_rifle': dict(k=K('rifle', (0, 72), (2.0, 112)), loop=True, tool='rifle', hd=16),
    'shoot_rifle': dict(k=K('rifle', (0, 72), (.4, 80)), tool='rifle', hit=0., hd=16, kick=.4),
    'melee': dict(k=K('melee', (0, 15), (.25, 22), (.38, 28), (.50, 32), (.75, 42)), tool='one', hit=.38, cL=.8),
    'hit': dict(k=K('hit', (0, 6), (.15, 12), (.5, 28)), hit=0., cR=.6, cL=.6),
    'knockdown': dict(k=K('knock', (0, 4), (1.2, 52), (1.4, 60)), hit=1.1, lie=True),
    'knockdown_loop': dict(k=K('knock', (0, 100), (2.4, 172)), loop=True, lie=True, after='knockdown'),
    'get_up': dict(k=K('knock', (0, 205), (1.2, 262)) + K('gather', (1.5, 50), (2.1, 78)), lie=True, after='knockdown', home=True),
}
CLIPS['chop_side'] = dict(k=K('chop_side', (0, 14), (.55, 36)) + K('chop_side', (.62, 0), (.78, 6), (.90, 10), (1.1, 14)), cut=(.55, .62), mir=True, loop=True, tool='axe', hit=.74)


def orth(M):
    u, _, v = np.linalg.svd(M); d = np.linalg.det(u @ v); u[..., -1] *= d[..., None] if np.ndim(d) else d; return u @ v


def mix(A, B, w): return orth(A * (1 - w) + B * w)


def align(a, b):
    """кратчайший поворот a → b"""
    a, b = unit(a), unit(b); x = np.cross(a, b); n = np.linalg.norm(x); return np.eye(3) if n < 1e-7 else rot(x, np.degrees(np.arctan2(n, a @ b)))


def smooth(X, s, loop):
    n = int(3 * s + 1); g = np.exp(-np.arange(-n, n + 1) ** 2 / (2 * s * s)); g /= g.sum(); m = len(X) - 1 if loop else len(X); i = np.arange(len(X))
    return sum(w * X[(i + o) % m if loop else np.clip(i + o, 0, m - 1)] for w, o in zip(g, range(-n, n + 1)))


class Mocap:
    def __init__(self, rig, who):
        global Z
        if Z is None: z = np.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'motion', 'female.npz')); Z = {k: z[k] for k in z.files}
        self.rig, self.who, self.bn = rig, who, [str(b) for b in Z['bones']]; self.jx = {b: i for i, b in enumerate(self.bn)}; rest = Z['rest'].astype(float); J = rig.J
        # записи сделаны под женщину: у другого тела кости в стойке покоя смотрят чуть иначе и ноги другой длины
        from hero_data import JOINTS
        F = {k: V(*v) for k, v in JOINTS['female'].items()}; self.fix = {}
        for s, k in SIDES:
            m = V(k, 1, 1)
            for b, p, c in (('upper_arm', 'shoulder', 'elbow'), ('forearm', 'elbow', 'wrist'), ('hand', 'wrist', 'knuckle'), ('thigh', 'thigh', 'knee'), ('shin', 'knee', 'ankle')): self.fix[f'{b}.{s}'] = align((J[c] - J[p]) * m, (F[c] - F[p]) * m)
        self.scale = F['head'][2] / rest[self.jx['head']][2] * (J['thigh'][2] / F['thigh'][2]); self.rest = rest

    def raw(self, src, f, mir):
        R, P = Z[src + '/R'], Z[src + '/P']; f = np.clip(f, 0, len(R) - 1); i = int(f); j = min(i + 1, len(R) - 1); w = f - i; A = R[i].astype(float) * (1 - w) + R[j] * w; h = ((P[i, 0] * (1 - w) + P[j, 0] * w) - self.rest[0]) * self.scale
        if mir:
            S = np.diag([-1., 1, 1]); o = [self.jx[b[:-1] + dict(L='R', R='L')[b[-1]]] if b[-2] == '.' else i for i, b in enumerate(self.bn)]; A = S @ A[o] @ S; h = h * V(-1, 1, 1)
        return orth(A), h

    def cycle(self, src, a, b, lo=1, hi=None):
        """пара самых похожих кадров на расстоянии a…b — период шага или спокойный кусок стойки; оба кадра внутри lo…hi записи"""
        R, P = Z[src + '/R'].astype(float), Z[src + '/P']; best = (9e9, 0, 0); v = np.gradient(R, axis=0); hi = min(hi or len(R), len(R) - 2)
        for i in range(lo, hi - a + 1):
            for n in range(a, min(b, hi - i) + 1):
                e = ((R[i] - R[i + n]) ** 2).sum() + 4 * ((v[i] - v[i + n]) ** 2).sum() + 20 * (P[i, 0, 2] - P[i + n, 0, 2]) ** 2
                if src == 'idle': e += 2 * (np.ptp(P[i:i + n, 0, :2], 0) ** 2).sum() * 50
                if e < best[0]: best = (e, i, i + n)
        return best

    def body(self, nm):
        """повороты записи на каждый кадр клипа и ход таза"""
        c = CLIPS[nm]; mir = c.get('mir', False)
        if 'auto' in c:
            e, a, b = self.cycle(*c['auto']); src = c['auto'][0]; dur = (b - a) / FPS; P = Z[src + '/P'][:, 0] * self.scale
            if isinstance(c.get('gait'), float): dur = np.linalg.norm((P[b] - P[a])[:2]) / c['gait']
            ks = K(src, (0, a), (dur, b)); self.note = f'{src} {a}–{b}, отличие {e:.2f}, {np.linalg.norm((P[b] - P[a])[:2]) / dur:.2f} м/с'
        else: ks = c['k']; dur = ks[-1][0]; self.note = ''
        n = max(2, round(dur * FPS) + 1); R, H = [], []; tt = np.array([x[0] for x in ks]); cut = c.get('cut')
        ff = np.array([x[2] for x in ks], float)
        for t in np.linspace(0, dur, n):
            i = min(np.searchsorted(tt, t, 'right') - 1, len(ks) - 2); u = np.clip((t - tt[i]) / (tt[i + 1] - tt[i]), 0, 1)
            if ks[i][1] == ks[i + 1][1] and not (cut and tt[i] == cut[0]):
                # скорость записи меняется между ключами без рывка
                same = lambda a: 0 <= a < len(ks) - 1 and ks[a][1] == ks[a + 1][1] and not (cut and tt[a] == cut[0]); sl = lambda a: (ff[a + 1] - ff[a]) / (tt[a + 1] - tt[a]); d = sl(i); hm = lambda a, b: 2 * a * b / (a + b) if a * b > 0 else 0
                m0 = hm(sl(i - 1), d) if same(i - 1) else d; m1 = hm(d, sl(i + 1)) if same(i + 1) else d; w = tt[i + 1] - tt[i]
                f = (2 * u ** 3 - 3 * u * u + 1) * ff[i] + (u ** 3 - 2 * u * u + u) * w * m0 + (3 * u * u - 2 * u ** 3) * ff[i + 1] + (u ** 3 - u * u) * w * m1; r, h = self.raw(ks[i][1], f, mir)
            else:
                (r0, h0), (r1, h1) = (self.raw(*ks[j][1:], mir) for j in (i, i + 1)); u = u * u * (3 - 2 * u); r, h = mix(r0, r1, u), h0 * (1 - u) + h1 * u
            R.append(r); H.append(h)
        R, H = np.array(R), np.array(H); u = np.linspace(0, 1, n)[:, None]
        if c.get('gait'): H[:, :2] -= H[0, :2] + (H[-1, :2] - H[0, :2]) * u; H[:, :2] -= H[:-1, :2].mean(0)
        if c.get('loop'):      # шов петли: остаток разносим по всему клипу
            D = orth(R[0] @ R[-1].transpose(0, 2, 1)); H += (H[0] - H[-1]) * u
            R = np.array([orth(np.eye(3) * (1 - w) + D * w) @ r for w, r in zip(u[:, 0], R)])
        return R, H, dur, n

    def fk(self, R, h):
        """запись → наш скелет; без пальцев и доводки кистей"""
        g = self.rig; Rw, T, put = g._new(); put('root', np.eye(3)); put('hips', R[0], g.h[g.ix['hips']] + h)
        for b, *_ in g.B:
            if b in self.jx and b != 'hips': put(b, R[self.jx[b]] @ self.fix.get(b, np.eye(3)))
            elif b.startswith('forearm_twist'): put(b, Rw[g.ix['forearm.' + b[-1]]])
        return Rw, T, put

    def settle(self, Q, B, tool, loop, ts, c, nm):
        """посадка кистей: рукоять круглая, ладонь на ней может прокрутиться, локоть — отойти. Подбираем прокрутку и локоть на весь
        клип сразу: запястья в человеческих пределах, движение плавное, лезвие в момент удара смотрит по ходу удара"""
        g = self.rig; ix = g.ix; n = len(Q); SW = np.arange(-75, 76, 15.); w = np.exp(-((ts - (c.get('hit') or 0) + .03) / .14) ** 2) if tool == 'axe' else np.ones(n)
        for i in range(n):
            q = {**BASE, **Q[i]}
            if tool == 'shovel':
                a = unit(q['sR']); d = np.cross(V(0, 0, 1), a); d = d * (1 if d @ V(*(B[i][0][ix['chest']] @ V(1, 0, 0))) > 0 else -1); q['dR'] = unit(d)
            Q[i] = finish(q, tool)
        for s, k in (SIDES[1], SIDES[0]):
            free = tool in ('axe', 'shovel'); PH = np.arange(-180, 180, 15.) if free else V(0); st = [(a, b) for a in PH for b in SW]; E = np.zeros((n, len(st)))
            spin = 'd' if not (tool == 'shovel' and s == 'R') else 's'      # вокруг чего крутим: рукоять; у правой на лопате — черенок
            if s == 'L' and free:
                for i in range(n): Q[i] = finish(Q[i], tool)
            for i in range(n):
                Rw, T, _ = B[i]; q = dict(Q[i]); sh, el, wr = (T[ix[b + s]] for b in ('upper_arm.', 'forearm.', 'hand.')); u = unit(wr - sh); e = el - sh; e = e - u * (e @ u); e = unit(e) if np.linalg.norm(e) > .02 else V(.5 * k, .4, -1); Q[i]['e' + s] = q['e' + s] = unit(e + V(.25 * k, .1, -.15)); hb = Rw[ix['chest']] @ V(k, 0, 0); d0, s0 = q['d' + s], q['s' + s]
                for j, (a, b) in enumerate(st):
                    if free: M = rot(d0 if spin == 'd' else s0, a); q['d' + s], q['s' + s] = M @ d0, M @ s0
                    *_, rom, el2 = g.arm(q, s, k, sh, b); x = g.excess({r: v * 1.08 for r, v in rom.items()}); pref = 0 if s == 'L' else (1.2 if tool == 'shovel' else .15 + 14 * w[i]) * (a / 60) ** 2
                    E[i, j] = sum(v * v for v in x.values()) * .02 + sum((v / 70) ** 2 for v in rom.values()) * .3 + (b / 60) ** 2 * .5 + pref + 1500 * max(0, .02 - (el2 - sh) @ hb) ** 2
            S = np.array(st); da = (S[:, None, 0] - S[None, :, 0] + 180) % 360 - 180; D = (da / 15) ** 2 * .5 + ((S[:, None, 1] - S[None, :, 1]) / 15) ** 2 * .35; rep = 3 if loop else 1; X = np.vstack([E[:n - 1]] * rep + [E[-1:]]) if loop else E; C = X.copy(); P = np.zeros(X.shape, int)
            for i in range(1, len(X)): t = C[i - 1][None] + D; P[i] = t.argmin(1); C[i] += t.min(1)
            j = C[-1].argmin(); path = [j]
            for i in range(len(X) - 1, 0, -1): j = P[i, j]; path.append(j)
            path = np.array(path[::-1]); path = path[n - 1:2 * n - 1] if loop else path; A = np.unwrap(np.radians(S[path, 0])); W = S[path, 1].copy()
            if loop: A[-1] = A[0] + round((A[-1] - A[0]) / (2 * np.pi)) * 2 * np.pi; W[-1] = W[0]
            cs = smooth(np.stack([np.cos(A), np.sin(A), W], 1), 1.5, loop); A = np.degrees(np.arctan2(cs[:, 1], cs[:, 0]))
            for i in range(n):
                Q[i]['w' + s] = cs[i, 2]
                if free: M = rot(Q[i]['d' + s] if spin == 'd' else Q[i]['s' + s], A[i]); Q[i]['d' + s], Q[i]['s' + s] = M @ Q[i]['d' + s], M @ Q[i]['s' + s]

    def build(self, nm, home=None):
        c = CLIPS[nm]; g = self.rig; ix, J = g.ix, g.J; R, H, dur, n = self.body(nm); tool = c.get('tool'); loop = c.get('loop', False); ts = np.linspace(0, dur, n)
        up = c.get('up', 0)
        if up or c.get('hd'):
            for i in range(n):
                D = {}
                for b in ('hips', 'spine', 'chest', 'neck', 'head'):
                    r = R[i, self.jx[b]]; ax = np.cross(r[:, 2], V(0, 0, 1)); a = np.degrees(np.arcsin(np.clip(np.linalg.norm(ax), 0, 1))); D[b] = rot(ax, a * up) if a > .01 else np.eye(3)
                if c.get('hd'): D['head'] = rot(R[i, self.jx['head']][:, 0], -c['hd']) @ D['head']; D['neck'] = rot(R[i, self.jx['neck']][:, 0], -c['hd'] * .5) @ D['neck']
                for s in 'LR':
                    for b in ('shoulder', 'upper_arm', 'forearm', 'hand'): D[f'{b}.{s}'] = D['chest']
                for b, d in D.items(): R[i, self.jx[b]] = d @ R[i, self.jx[b]]
        if c.get('open'):      # руки не по швам: плечо отводим в сторону на open градусов, предплечье и кисть идут следом
            for i in range(n):
                fw = R[i, self.jx['chest']] @ V(0, -1, 0)
                for s, k in (('L', 1), ('R', -1)):
                    D = rot(fw, k * c['open'])
                    for b in ('upper_arm', 'forearm', 'hand'): R[i, self.jx[f'{b}.{s}']] = D @ R[i, self.jx[f'{b}.{s}']]
        # корпус смотрит вперёд: по середине клипа у петель, по первому кадру у разовых; замах — по месту удара
        yaw = lambda Q: np.degrees(np.arctan2(*((lambda v: (v[0], -v[1]))(-Q[:, 1]))))
        B = [self.fk(R[i], H[i]) for i in range(n)]; pt = lambda i, b, x: B[i][1][ix[b]] + B[i][0][ix[b]] @ (x - g.h[ix[b]]); grip = lambda i, s: pt(i, 'hand.' + s, J['grip'] * V(1 if s == 'L' else -1, 1, 1))
        feet = lambda i: (pt(i, 'foot.L', J['ankle']) + pt(i, 'foot.R', J['ankle'] * V(-1, 1, 1))) / 2
        ref = min(n - 1, round((c.get('hit') or 0) * FPS))
        if tool in ('axe', 'shovel', 'one'): p = grip(ref, 'R') - feet(ref) if tool != 'shovel' else grip(ref, 'L') - feet(ref); a = np.degrees(np.arctan2(p[0], -p[1]))
        elif c.get('gait'): a = np.mean([yaw(R[i, 0]) for i in range(n)])
        elif tool in ('gun', 'rifle'): p = grip(0, 'R') + grip(0, 'L') - 2 * feet(0) if tool == 'gun' else grip(0, 'L') - grip(0, 'R'); a = np.degrees(np.arctan2(p[0], -p[1]))
        else: a = yaw(R[0, 0]) if c.get('after') is None else 0
        Y = rot((0, 0, 1), -a); R = Y @ R; H = H + g.h[ix['hips']]; H = H @ Y.T - g.h[ix['hips']]; B = [self.fk(R[i], H[i]) for i in range(n)]
        if c.get('after') is not None: H[:, :2] += home - H[0, :2]
        elif not c.get('gait'): H[:, :2] -= feet(0)[:2] - V(0, J['ankle'][1])
        if c.get('home'): w = (ts / dur)[:, None]; w = w * w * (3 - 2 * w); B = [self.fk(R[i], H[i]) for i in range(n)]; H[:, :2] -= (feet(n - 1)[:2] - V(0, J['ankle'][1])) * w
        # подошвы на земле
        sole = [(b + s, p * V(k, 1, 1)) for s, k in (('.L', 1), ('.R', -1)) for b, p in (('foot', V(J['ankle'][0], J['ankle'][1] + .045, 0)), ('foot', V(J['ball'][0], J['ball'][1], 0)), ('toe', V(J['toe'][0], J['toe'][1], 0)))]
        B = [self.fk(R[i], H[i]) for i in range(n)]; low = np.array([min(pt(i, b, p)[2] for b, p in sole) for i in range(n)])
        if c.get('lie'): low = np.minimum(low, 0) * (H[:, 2] > -.5)
        elif isinstance(c.get('gait'), float): low = np.full(n, np.percentile(low, 25)) + np.minimum(low - np.percentile(low, 25), 0)
        H[:, 2] -= smooth(low[:, None], 1.2, loop)[:, 0]; B = [self.fk(R[i], H[i]) for i in range(n)]; self.home = H[-1, :2].copy()
        # предмет: ось рукояти и направление лезвия — по кистям записи, сглаженно
        gr = {s: np.array([grip(i, s) for i in range(n)]) for s in 'LR'}; ax = {s: np.array([-B[i][0][ix['hand.' + s]] @ g.sock[s][:, 2] for i in range(n)]) for s in 'LR'}; kn = {s: np.array([-B[i][0][ix['hand.' + s]] @ g.sock[s][:, 1] for i in range(n)]) for s in 'LR'}
        Q = [{} for _ in range(n)]; U = lambda X: X / np.linalg.norm(X, axis=-1, keepdims=True)
        if tool == 'axe':
            v = gr['R'] - gr['L']; d = U(smooth(U(v) * np.clip(np.linalg.norm(v, axis=1) / .15, 0, 1)[:, None] + .5 * ax['R'] + .3 * ax['L'], 1.5, loop)); mid = (gr['R'] + gr['L']) / 2; off = c.get('off', .30); G = smooth(mid + d * off / 2, .8, loop)
            head = G + d * .45; vel = np.gradient(head, axis=0); sp = np.linalg.norm(vel, axis=1); w = np.exp(-((ts - c['hit'] + .03) / .16) ** 2)[:, None]; s = U(smooth(kn['R'] + .5 * kn['L'], 1.5, loop)); hv = vel[max(0, ref - 1)] if nm != 'tool_break' else V(1, 0, 0)
            s = U(smooth(s * (1 - w) + unit(hv) * w, 1., loop))
            for i in range(n): Q[i] = dict(gR=G[i], dR=d[i], sR=s[i], off=off, two=1., cR=1., cL=1.)
        elif tool == 'shovel':
            s = U(smooth(gr['L'] - gr['R'], 1.5, loop)); d = U(smooth(ax['R'], 2, loop)); G = smooth(gr['R'], .8, loop)
            for i in range(n): Q[i] = dict(gR=G[i], dR=d[i] - s[i] * (d[i] @ s[i]), sR=s[i], off=float(np.clip(np.linalg.norm(gr['L'][i] - gr['R'][i]), .40, .62)), two=1., cR=1., cL=1.)
        elif tool in ('gun', 'rifle'):
            o = gr['R'].mean(0); kick = c.get('kick'); br = gr['R'] - o
            for i in range(n):
                q = np.interp(ts[i], (0, .06, kick), (0, 1, 0)) if kick else 0; up_ = rot((1, 0, 0), -(16 if tool == 'gun' else 5) * q); G = (V(-.02, o[1], 1.40 * J['shoulder'][2] / 1.33) if tool == 'gun' else V(-J['shoulder'][0] * .72, min(o[1], -.30), J['shoulder'][2] + .0)) + br[i] + V(0, .05 * q, .04 * q if tool == 'gun' else .01 * q)
                Q[i] = dict(gR=G, dR=up_ @ V(0, 0, 1), sR=up_ @ V(0, -1, 0), off=.30, two=1. if tool == 'rifle' else 0., cR=.95, cL=.7, xR=1.)
                if tool == 'gun': Q[i].update(gL=G + up_ @ V(.034, -.012, -.030), dL=up_ @ V(-.15, -.35, 1), sL=up_ @ V(-.35, -1, -.1), cL=.62)
        if Q[0] and tool != 'one': self.settle(Q, B, tool, loop, ts, c, nm)
        out = []; self.over = 0; self.rom = {}
        for i in range(n):
            Rw, T, put = B[i]; q = Q[i] if Q[i] else {**BASE, 'cR': c.get('cR', 1. if tool else .3), 'cL': c.get('cL', .3)}
            if c.get('grab'): q['cR'] = q['cL'] = float(np.interp(ts[i], c['grab'], (.15, .6)))
            for s, k in SIDES:
                m = V(k, 1, 1); M = np.diag([k, 1., 1.]); sh = T[ix['upper_arm.' + s]].copy(); el = T[ix['forearm.' + s]].copy(); wr = T[ix['hand.' + s]].copy()
                if Q[i] and not (tool == 'one'):
                    Ru, Rf, Rh, a_, tw, ov, rom, _ = g.arm(q, s, k, sh, q['w' + s]); self.over = max(self.over, ov)
                    for x, y in g.excess(rom).items(): self.rom[s + x] = max(self.rom.get(s + x, 0), round(y))
                else:
                    Ru, Rf, Rh = (Rw[ix[f'{b}.{s}']].copy() for b in ('upper_arm', 'forearm', 'hand')); a_ = unit(wr - el); t = Rh @ Rf.T; qv = V(t[2, 1] - t[1, 2], t[0, 2] - t[2, 0], t[1, 0] - t[0, 1]); tw = np.degrees(2 * np.arctan2(qv @ a_, 1 + np.trace(t))); tw = (tw + 180) % 360 - 180
                if tool == 'one' and s == 'R':      # в ударе труба идёт вперёд, а не стоит торчком
                    d = -Rh @ g.sock[s][:, 2]; f = V(0, -1, .25); w = np.exp(-((ts[i] - c['hit']) / .12) ** 2); Rh = rot(np.cross(d, f), min(42, np.degrees(np.arccos(np.clip(d @ unit(f), -1, 1)))) * w) @ Rh
                put('upper_arm.' + s, Ru); put('forearm.' + s, rot(a_, .25 * tw) @ Rf); put('forearm_twist.' + s, rot(a_, .85 * tw) @ Rf); put('hand.' + s, Rh)
                for f, an in g.fingers(q['c' + s], q['x' + s], *((q['bL'], 0.) if s == 'L' else (0., q['bR']))).items():
                    for j, r in enumerate(g.finger(f, an)): put(f'{f}_{j + 1}.{s}', Rh @ M @ r @ M)
            out.append((Rw, T))
        return out, dict(dur=round(dur, 4), loop=loop, hit=c.get('hit'), tool=tool)


def clips(rig, who):
    """{клип: (кадры [(R, T)], сведения)}"""
    m = Mocap(rig, who); out = {}; home = {}
    for nm in CLIPS: out[nm] = m.build(nm, home.get(CLIPS[nm].get('after'))); home[nm] = m.home; print(f'{who} {nm:15s} {out[nm][1]["dur"]:.2f} с  не достаёт {m.over * 100:.1f} см  сверх пределов {({k: v for k, v in m.rom.items() if v > 3})} {m.note}')
    return out


if __name__ == '__main__':
    from hero_rig import Rig
    from hero_data import JOINTS
    for who in sys.argv[1:]: clips(Rig(JOINTS[who]), who)
