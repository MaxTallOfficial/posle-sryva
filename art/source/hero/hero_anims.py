"""Анимации героя: ключи точек и направлений → поза на каждый кадр (30 к/с). Все на месте, корень не уходит.
Клип: dict(dur, loop, hit — секунда удара/события или None, tool — что в руках, f(t) → поза для hero_rig.Rig.solve).
Двуручный хват: левая кисть сама садится на рукоять (two: 'axe' — сдвиг назад по рукояти, 'shovel' — вперёд по черенку,
'rifle' — цевьё); в игре её можно дотянуть IK к пустышке grip_l конкретного предмета."""
import json, os, sys
import numpy as np
from hero_rig import V, BASE, unit
FPS = 30
smooth = lambda u: u * u * (3 - 2 * u)
EASE = dict(io=smooth, lin=lambda u: u, acc=lambda u: u ** 2.2, dec=lambda u: 1 - (1 - u) ** 2.2)
EXTRA = dict(two=0., off=.34)                    # two — насколько левая сидит на рукояти (0…1), off — где


def finish(p, kind):
    """посадить левую кисть на предмет"""
    w = p.get('two', 0); p['hR'] = 1. if kind else 0.; p['hL'] = w; p['bL'] = p['bR'] = w if kind == 'rifle' else 0.
    if w > 0:
        d, s = unit(p['dR']), p['sR']; s = unit(s - d * (d @ s)); o = p.get('off', .34)
        if kind == 'shovel': g, dl, sl = p['gR'] + s * o, s, V(-1, 0, -.1)
        elif kind == 'rifle': g, dl, sl = p['gR'] + s * o + d * .031, s, np.cross(d, s) * -1 + d * .25 if np.cross(d, s)[0] > 0 else np.cross(d, s) + d * .25
        else: g, dl, sl = p['gR'] - d * o, d, s
        for k, v in (('gL', g), ('dL', dl), ('sL', sl)): p[k] = p[k] * (1 - w) + v * w
    return p


def keys(dur, ks, loop=False, tool=None, hit=None, base=None):
    """ks: [(t, изменения к прошлому ключу, вид перехода к этому ключу)]"""
    cur = {**BASE, **EXTRA, **(base or {})}; K = []
    for k in ks:
        t, ch = k[0], k[1]
        if ch == 'start': cur = {**K[0][1]}
        else:
            for n, v in ch.items(): assert n in cur, n
            cur = {**cur, **{n: (np.asarray(v, float) if np.ndim(v) else float(v)) for n, v in ch.items()}}
        K.append([t, cur, EASE[k[2] if len(k) > 2 else 'io']])
    def f(t):
        t = min(max(t, 0), dur)
        for (a, p, _), (b, q, e) in zip(K, K[1:]):
            if t <= b: u = e((t - a) / (b - a)); return finish({n: p[n] * (1 - u) + q[n] * u for n in p}, tool)
        return finish(dict(K[-1][1]), tool)
    return dict(dur=dur, loop=loop, hit=hit, tool=tool, f=f, keys=K)


def spline(pts, u):
    """замкнутая кривая Кэтмулла — Рома по точкам (u, значение…)"""
    P = np.array(pts, float); n = len(P); u %= 1; i = int(np.searchsorted(P[:, 0], u, 'right')) - 1
    def g(j): q = P[j % n].copy(); q[0] += j // n; return q
    p0, p1, p2, p3 = g(i - 1), g(i), g(i + 1), g(i + 2); t = (u - p1[0]) / (p2[0] - p1[0]); h = p2[0] - p1[0]
    m1 = (p2[1:] - p0[1:]) / (p2[0] - p0[0]) * h; m2 = (p3[1:] - p1[1:]) / (p3[0] - p1[0]) * h
    return (2 * t ** 3 - 3 * t * t + 1) * p1[1:] + (t ** 3 - 2 * t * t + t) * m1 + (-2 * t ** 3 + 3 * t * t) * p2[1:] + (t ** 3 - t * t) * m2


def gait(dur, foot, hipz, bob, phase, lean, sway, yaw, arm, width):
    """цикл ходьбы: u = 0 — касание левой. foot: (u, y, z, носок вниз, пальцы вверх)"""
    def f(t):
        u = t / dur; p = {**BASE}; a = 2 * np.pi * u
        for s, k, o in (('L', 1, 0), ('R', -1, .5)):
            y, z, pit, toe = spline(foot, u + o); p['f' + s] = V(-k * width, y - .035, max(z, 0)); p['fa' + s] = V(pit, 3); p['t' + s] = toe; p['k' + s] = V(.10 * k, -1, 0)
            # рука идёт вперёд вместе с другой ногой
            q = .5 - .5 * np.cos(a + (0 if s == 'L' else np.pi)); q = smooth(q) * .6 + q * .4      # 0 — сзади (касание своей ноги)
            fr, bk = arm[:2]; m = lambda v: V(*v) * V(k, 1, 1)
            for n, i in (('g', 0), ('d', 1), ('s', 2)): p[n + s] = m(bk[i]) * (1 - q) + m(fr[i]) * q
            p['e' + s] = V(.16 * k, 1, -.15); p['c' + s] = arm[2] if len(arm) > 2 else .4
        c = np.cos(a)
        p['hp'] = V(sway * np.sin(a), 0, hipz - bob * np.cos(2 * a - phase)); p['hr'] = V(lean * .35, -yaw * c, 2.5 * np.sin(a))
        p['sp'] = V(lean * .35, yaw * c * .9, -1.5 * np.sin(a)); p['ch'] = V(lean * .3, yaw * c * 1.1, -1.5 * np.sin(a)); p['nk'] = V(-lean * .35, -yaw * c * .6, 0); p['hd'] = V(-lean * .45, -yaw * c * .5, 0)
        return p
    return dict(dur=dur, loop=True, hit=None, tool=None, f=f)


# трусца 3,6 м/с, 0,6 с на два шага (скорость героя в игре); ходьба 1,5 м/с, 1,0 с
RUN = [(0, -.30, .005, -8, 5), (.13, -.02, 0, 0, 0), (.25, .24, .02, 14, 12), (.37, .48, .13, 48, 28), (.50, .50, .30, 70, 8), (.64, .20, .36, 50, 0), (.78, -.20, .24, 10, 0), (.90, -.38, .09, -14, 6)]
WALK = [(0, -.36, .015, -16, 8), (.10, -.21, 0, 0, 0), (.30, .09, 0, 0, 0), (.48, .34, .035, 18, 18), (.60, .46, .11, 42, 26), (.72, .30, .15, 40, 6), (.84, -.04, .09, 10, 2), (.94, -.32, .055, -14, 8)]
RUN_ARM = (((.15, -.33, 1.17), (-.15, .50, .85), (-.35, -.75, .55)), ((.29, .10, .98), (-.15, -.62, .75), (-.12, -.75, -.62)), .75)
WALK_ARM = (((.225, -.25, .84), (-.35, -.80, .45), (-.12, -.50, -.85)), ((.285, .14, .785), (-.25, -1, -.10), (0, .10, -1)), .35)

APART = dict(fL=(.04, -.14, 0), fR=(-.05, .10, 0), faR=(0, 18), faL=(0, 4), hp=(0, 0, -.05), cR=1, cL=1)
SWING = dict(**APART, two=1, eL=(.8, .5, -.6), eR=(-.8, .6, -.6))
CROUCH = dict(hp=(0, .10, -.40), hr=(28, 0, 0), sp=(14, 0, 0), ch=(10, 0, 0), nk=(-8, 0, 0), hd=(-6, 0, 0), fL=(.03, -.14, 0), fR=(-.03, .14, .075), faR=(38, 8), tR=38, kL=(.35, -1, 0), kR=(-.25, -1, 0))
STAND = dict(hp=(0, 0, -.012), hr=(0, 0, 0), sp=(0, 0, 0), ch=(0, 0, 0), nk=(0, 0, 0), hd=(0, 0, 0))


def author():
    C = {}
    C['idle'] = keys(3.2, [(0, dict(hr=(0, 0, 1.5), sp=(1, 0, -1), hp=(.012, 0, -.014), fL=(.01, -.03, 0), fR=(-.01, .02, 0), faL=(0, 6), faR=(0, 10), gL=(.28, -.035, .765), gR=(-.28, -.035, .765))),
                           (1.6, dict(ch=(-2.2, 2, -.5), shL=(2.5, 0), shR=(2.5, 0), hp=(.014, 0, -.009), hd=(1.5, 4, 0), gL=(.287, -.03, .772), gR=(-.287, -.04, .772))), (3.2, 'start')], loop=True)
    C['walk'] = gait(1.0, WALK, -.035, .016, .9, 4, .016, 6, WALK_ARM, .055)
    C['run'] = gait(.6, RUN, -.055, .030, 1.5, 17, .010, 9, RUN_ARM, .085)
    # рубка сбоку: топор идёт справа налево по горизонтали, лезвие — влево
    C['chop_side'] = keys(.9, [
        (0, dict(**SWING, gR=(-.17, -.40, 1.07), dR=(-.50, -.62, .50), sR=(.8, -.55, .1), ch=(6, -8, 0), sp=(5, -4, 0), hd=(2, 8, 0))),
        (.38, dict(gR=(-.40, -.15, 1.24), dR=(-.88, .30, .38), sR=(-.3, -.95, 0), hr=(2, -16, 0), sp=(2, -14, 0), ch=(0, -22, -3), nk=(0, 18, 0), hd=(2, 24, 0), hp=(-.03, .03, -.05)), 'io'),
        (.56, dict(gR=(-.03, -.50, 1.00), dR=(.10, -1, -.02), sR=(1, .1, -.04), hr=(5, 10, 0), sp=(8, 8, 0), ch=(8, 12, 2), nk=(0, -6, 0), hd=(2, -8, 0), hp=(.02, -.05, -.08)), 'acc'),
        (.64, dict(gR=(-.04, -.49, 1.005), dR=(.06, -1, 0)), 'dec'), (.9, 'start')], loop=True, tool='axe', hit=.56)
    over = dict(gR=(-.05, -.14, 1.70), dR=(-.05, .72, .66), sR=(0, -.66, .72), hr=(-5, 0, 0), sp=(-6, 0, 0), ch=(-10, 0, 0), nk=(6, 0, 0), hd=(8, 0, 0), hp=(0, .02, -.01), shL=(14, 0), shR=(14, 0), eL=(.9, -.2, -.2), eR=(-.9, -.1, -.3))
    ready = dict(**{**SWING, 'fL': (.06, -.10, 0), 'fR': (-.06, .06, 0)}, gR=(-.12, -.40, 1.05), dR=(-.15, -.62, .75), sR=(0, -.75, -.6), ch=(6, 0, 0), sp=(5, 0, 0), hd=(6, 0, 0))
    down = lambda z, y, b, h: dict(gR=(-.03, y, z), dR=(0, -.90, -.42), sR=(0, .42, -.90), hr=(b, 0, 0), sp=(b, 0, 0), ch=(b, 0, 0), nk=(-b * .4, 0, 0), hd=(-b * .3, 0, 0), hp=(0, .08, -h), shL=(0, 6), shR=(0, 6), eL=(.9, .6, -.1), eR=(-.9, .6, -.1))
    C['chop_down'] = keys(.9, [(0, ready), (.36, over), (.54, down(.66, -.52, 20, .14), 'acc'), (.63, dict(gR=(-.03, -.51, .675)), 'dec'), (.9, 'start')], loop=True, tool='axe', hit=.54)
    P = dict(off=.40)
    C['pick_strike'] = keys(1.0, [(0, {**ready, **P}), (.42, {**over, 'gR': (-.05, -.10, 1.73), 'dR': (-.05, .80, .55), 'sR': (0, -.55, .80)}), (.60, down(.74, -.50, 17, .12), 'acc'),
                                  (.70, dict(gR=(-.03, -.48, .77), dR=(0, -.92, -.36)), 'dec'), (1.0, 'start')], loop=True, tool='axe', hit=.60)
    C['pick_pry'] = keys(1.0, [(0, {**ready, **P}), (.16, dict(gR=(-.05, -.34, 1.34), dR=(-.05, .1, 1), sR=(0, -1, .1))), (.32, down(.66, -.50, 20, .14), 'acc'), (.46, dict(gR=(-.03, -.49, .65), hp=(0, .06, -.17))),
                               (.72, dict(gR=(-.03, -.38, .88), dR=(0, -.72, -.70), sR=(0, .70, -.72), hr=(6, 0, 0), sp=(4, 0, 0), ch=(2, 0, 0), hp=(0, .14, -.10), nk=(0, 0, 0), hd=(6, 0, 0)), 'acc'), (1.0, 'start')], loop=True, tool='axe', hit=.72)
    # лопата: черенок выходит из правого кулака вперёд (s), Т-ручка поперёк (d), левая на середине черенка
    sh = dict(**{**APART, 'fL': (.05, -.16, 0), 'fR': (-.05, .12, 0)}, two=1, off=.42, eR=(-.8, .7, .1), eL=(.9, .4, -.5))
    C['dig'] = keys(1.2, [(0, dict(**sh, tz=.06, gR=(-.10, -.30, 1.08), dR=(1, 0, 0), sR=(.08, -.48, -.86), sp=(10, 0, 0), ch=(8, 0, 0), hd=(6, 0, 0))),
                          (.24, dict(tz=.14, gR=(-.10, -.28, 1.16), sR=(.08, -.46, -.88), sp=(4, 0, 0), ch=(4, 0, 0), hp=(0, 0, -.03))),
                          (.42, dict(tz=-.10, gR=(-.10, -.34, .90), sR=(.08, -.50, -.86), sp=(14, 0, 0), ch=(12, 0, 0), hp=(0, -.02, -.12)), 'acc'),
                          (.70, dict(tz=-.06, gR=(-.12, -.28, .74), sR=(.08, -.72, -.68), hr=(14, 0, 0), sp=(16, 0, 0), ch=(10, 0, 0), hp=(0, .08, -.17), hd=(-4, 0, 0))),
                          (.94, dict(tz=.62, gR=(-.24, -.24, .90), sR=(.50, -.84, -.22), dR=(.8, .45, .35), hr=(4, 12, 0), sp=(6, 12, 0), ch=(6, 16, 0), hp=(.02, 0, -.07)), 'dec'), (1.2, 'start')], loop=True, tool='shovel', hit=.40, base=dict(tz=9.))
    low = dict(gL=(.13, -.42, .12), gR=(-.11, -.44, .12), dL=(-.5, -.75, .35), dR=(.5, -.75, .35), sL=(-.25, -.45, -.85), sR=(.25, -.45, -.85), eL=(.9, .5, .2), eR=(-.9, .5, .2), cL=.1, cR=.1)
    C['gather'] = keys(1.5, [(0, {}), (.45, {**CROUCH, **low}), (.62, dict(cL=.75, cR=.75, gL=(.07, -.42, .12), gR=(-.06, -.44, .12))), (.86, dict(gL=(.10, -.30, .52), gR=(-.10, -.32, .52), sL=(-.3, -1, .1), sR=(.3, -1, .1), dL=(-.3, 0, 1), dR=(.3, 0, 1))), (1.5, 'start')], hit=.62)
    C['plant'] = keys(.6, [(0, {}), (.26, {**CROUCH, 'gR': (-.04, -.42, .10), 'dR': (.6, -.6, .3), 'sR': (.15, -.35, -1), 'cR': .6, 'gL': (.18, -.26, .50), 'dL': (-.7, -.5, .3), 'sL': (-.4, -.6, -.6)}, 'dec'), (.34, dict(gR=(-.04, -.42, .075), cR=.2)), (.6, 'start')], hit=.32)
    bench = dict(hp=(0, .02, -.03), sp=(7, 0, 0), ch=(8, 0, 0), nk=(8, 0, 0), hd=(10, 0, 0), fL=(.02, -.07, 0), fR=(-.02, .06, 0), faR=(0, 10), gL=(.13, -.43, 1.00), dL=(-.65, -.5, .55), sL=(-.35, -.8, -.4), cL=.65, eL=(.9, .4, -.5), eR=(-.9, .4, -.5), cR=.95)
    C['work_loop'] = keys(1.6, [(0, dict(**bench, gR=(-.10, -.40, 1.10), dR=(.1, -.35, 1), sR=(.2, -1, -.2))), (.22, dict(gR=(-.12, -.34, 1.24), dR=(0, .15, 1), sR=(.2, -1, .2))), (.38, dict(gR=(-.07, -.42, 1.04), dR=(.1, -.75, .6), sR=(.2, -.6, -.75)), 'acc'),
                                 (.62, dict(gR=(-.12, -.34, 1.24), dR=(0, .15, 1), sR=(.2, -1, .2))), (.78, dict(gR=(-.07, -.42, 1.04), dR=(.1, -.75, .6), sR=(.2, -.6, -.75)), 'acc'),
                                 (1.15, dict(gL=(.10, -.45, 1.01), dL=(-.35, -.75, .6), hd=(14, 5, 0), gR=(-.10, -.40, 1.10), dR=(.1, -.35, 1), sR=(.2, -1, -.2))), (1.6, 'start')], loop=True, hit=.38)
    lid = dict(hp=(0, .12, -.22), hr=(26, 0, 0), sp=(14, 0, 0), ch=(10, 0, 0), hd=(-8, 0, 0), fL=(.03, -.08, 0), fR=(-.03, .08, 0), gL=(.15, -.44, .50), gR=(-.15, -.44, .50), dL=(-1, -.1, .1), dR=(1, -.1, .1), sL=(0, -1, -.2), sR=(0, -1, -.2), cL=.5, cR=.5, eL=(.9, .6, 0), eR=(-.9, .6, 0))
    C['open'] = keys(1.0, [(0, {}), (.32, lid), (.42, dict(cL=.7, cR=.7)), (.74, dict(**{k: V(*v) for k, v in dict(hp=(0, .02, -.05), hr=(8, 0, 0), sp=(5, 0, 0), ch=(3, 0, 0), hd=(12, 0, 0), gL=(.15, -.50, .98), gR=(-.15, -.50, .98), sL=(0, -.8, .6), sR=(0, -.8, .6)).items()})), (1.0, 'start')], hit=.5)
    C['tool_break'] = keys(.8, [(0, dict(**{**SWING, 'two': 1}, gR=(-.03, -.50, 1.00), dR=(.10, -1, 0), sR=(1, .1, 0), sp=(8, 8, 0), ch=(8, 10, 0))),
                                (.14, dict(gR=(-.16, -.36, 1.18), dR=(-.3, -.4, .9), sR=(.5, -.8, -.2), hp=(0, .07, -.05), hr=(-6, 0, 0), sp=(-4, -4, 0), ch=(-6, -6, 0), hd=(6, 4, 0)), 'dec'),
                                (.40, dict(gR=(-.14, -.34, 1.10), dR=(.1, -.5, .85), sR=(.3, -.85, -.5), two=0, gL=(.18, -.30, 1.12), dL=(0, .1, 1), sL=(-.1, -1, .4), cL=.05, hr=(0, 0, 0), sp=(3, 0, 0), ch=(4, 0, 0), nk=(8, 0, 0), hd=(12, -6, 4))), (.8, dict(gL=(.20, -.28, 1.09), hd=(12, 2, -3)))], tool='axe', hit=.05)
    grab = dict(**{**APART, 'fL': (.05, -.18, 0), 'fR': (-.05, .12, 0)}, gL=(.12, -.50, .98), gR=(-.12, -.48, .86), dL=(-.2, 0, 1), dR=(.2, 0, 1), sL=(0, -1, 0), sR=(0, -1, 0), eL=(.9, .6, -.3), eR=(-.9, .6, -.3), sp=(8, 0, 0), ch=(8, 0, 0))
    back = lambda k: dict(hp=(0, .13 * k, -.05 - .06 * k), hr=(-9 * k, 0, 0), sp=(-6 * k, 0, 0), ch=(-5 * k, 0, 0), hd=(8 * k, 0, 0), gL=(.12, -.50 + .04 * k, .98), gR=(-.12, -.48 + .04 * k, .86))
    C['pull_board'] = keys(2.0, [(0, {}), (.30, grab), (.62, back(1)), (.84, dict(hp=(0, .03, -.06), hr=(0, 0, 0), sp=(4, 0, 0), ch=(4, 0, 0), gL=(.12, -.49, .98), gR=(-.12, -.47, .86))), (1.16, back(1.25)),
                                 (1.34, dict(hp=(0, .20, -.12), hr=(-13, 0, 0), gL=(.13, -.22, 1.10), gR=(-.13, -.22, .96), fR=(-.05, .30, 0)), 'acc'), (1.62, dict(hp=(0, .10, -.05), hr=(0, 0, 0), sp=(0, 0, 0), ch=(0, 0, 0), hd=(4, 0, 0))), (2.0, 'start')], hit=1.30)
    # бой
    pis = dict(xR=1, fL=(.02, .10, 0), fR=(-.03, -.12, 0), faL=(0, 25), hp=(0, 0, -.04), hr=(0, 12, 0), sp=(2, 6, 0), ch=(0, 8, 0), nk=(2, -12, 0), hd=(2, -13, 0), gR=(-.10, -.60, 1.36), dR=(0, 0, 1), sR=(0, -1, 0), cR=.95, eR=(-.6, .3, -1), shR=(4, 10), gL=(.25, -.05, .80), cL=.45)
    C['aim_pistol'] = keys(2.0, [(0, pis), (1.0, dict(gR=(-.10, -.60, 1.367), ch=(-1.2, 8, 0))), (2.0, 'start')], loop=True, tool='gun')
    C['shoot_pistol'] = keys(.34, [(0, pis), (.06, dict(gR=(-.10, -.54, 1.42), dR=(0, .36, .93), sR=(0, -.93, .36), ch=(-4, 5, 0)), 'dec'), (.34, 'start')], tool='gun', hit=0.)
    rif = dict(xR=1, fL=(.03, -.16, 0), fR=(-.06, .12, 0), faR=(0, 30), hp=(0, 0, -.05), hr=(2, -16, 0), sp=(3, -8, 0), ch=(4, -10, 0), nk=(5, 14, -4), hd=(6, 18, -7), gR=(-.115, -.27, 1.33), dR=(0, 0, 1), sR=(0, -1, 0), cR=.9, eR=(-1, .3, -.55), shR=(4, 4), shL=(2, 8), two=1, off=.30, cL=.7, eL=(.5, .1, -1))
    C['aim_rifle'] = keys(2.0, [(0, rif), (1.0, dict(gR=(-.115, -.27, 1.336), ch=(3, -10, 0))), (2.0, 'start')], loop=True, tool='rifle')
    C['shoot_rifle'] = keys(.4, [(0, rif), (.06, dict(gR=(-.115, -.225, 1.345), dR=(0, .08, 1), sR=(0, -1, .08), ch=(0, -14, 0), hp=(0, .02, -.05)), 'dec'), (.4, 'start')], tool='rifle', hit=0.)
    guard = dict(**APART, gR=(-.24, -.32, 1.10), dR=(.05, -.55, .85), sR=(.2, -.85, -.5), eR=(-.8, .6, -.6), gL=(.20, -.28, 1.12), dL=(-.2, .1, 1), sL=(-.3, -1, .2), eL=(.8, .5, -.7), ch=(5, -5, 0), sp=(4, 0, 0))
    C['melee'] = keys(.6, [(0, guard), (.20, dict(gR=(-.44, -.02, 1.36), dR=(-.45, .55, .70), sR=(-.35, -.8, .4), hr=(0, -14, 0), sp=(0, -12, 0), ch=(-2, -22, 0), nk=(0, 18, 0), hd=(0, 22, 0))),
                           (.33, dict(gR=(-.04, -.50, 1.16), dR=(.12, -1, .05), sR=(1, .12, -.15), hr=(5, 10, 0), sp=(6, 8, 0), ch=(6, 14, 0), nk=(0, -8, 0), hd=(0, -8, 0), hp=(0, -.06, -.08), gL=(.30, -.05, 1.02)), 'acc'),
                           (.42, dict(gR=(.16, -.36, 1.02), dR=(.85, -.50, -.1), sR=(.5, .85, -.1), ch=(8, 22, 0)), 'dec'), (.6, 'start')], tool='one', hit=.33)
    C['hit'] = keys(.4, [(0, {}), (.09, dict(hp=(0, .07, -.07), hr=(-8, 8, 0), sp=(12, 8, 0), ch=(14, 10, 4), hd=(-12, 8, 6), gL=(.26, -.24, 1.02), gR=(-.28, -.16, .98), sL=(-.3, -1, .2), sR=(.2, -1, 0), dL=(-.2, .2, 1), dR=(.2, 0, 1), fR=(-.03, .14, 0), cL=.6, cR=.6), 'dec'), (.4, 'start')], hit=0.)
    sit = dict(hp=(0, .30, -.785), hr=(-24, 0, 0), sp=(10, 0, 0), ch=(12, 0, 0), nk=(6, 0, 0), hd=(2, 0, 0), fL=(.02, -.24, 0), fR=(-.02, -.36, 0), faL=(-4, 10), faR=(-10, 14), tL=0., tR=0., kL=(.25, -1, 1), kR=(-.2, -1, 1),
               gL=(.30, .52, .055), dL=(-.3, -1, 0), sL=(.15, .5, -.35), cL=.05, eL=(.6, .6, .6), gR=(-.13, .02, .40), dR=(.5, -.5, .6), sR=(.6, -.7, -.2), cR=.4, eR=(-.8, .6, -.3))
    knee = dict(hp=(0, .06, -.42), hr=(16, 6, 0), sp=(14, 0, 0), ch=(16, 0, 0), hd=(8, 0, 0), fL=(.02, -.12, 0), fR=(-.02, .22, .10), faR=(55, 5), tR=50., gL=(.18, -.36, .56), gR=(-.07, -.33, .62), sL=(-.2, -.8, -.5), sR=(.5, -.7, -.3), dL=(-.4, -.5, .7), dR=(.5, -.3, .8), cL=.35, cR=.45, eL=(.7, .6, -.2), eR=(-.7, .7, -.2))
    C['knockdown'] = keys(1.0, [(0, {}), (.16, dict(hp=(0, .06, -.10), sp=(12, 0, 0), ch=(14, 0, 0), hd=(-10, 0, 0))), (.52, knee, 'acc'), (.90, sit, 'acc'), (1.0, dict(hp=(0, .30, -.78)))], hit=.9)
    call = dict(gR=(-.36, .10, 1.16), dR=(1, 0, .1), sR=(-.1, -.15, 1), cR=.05, hd=(-12, 0, 0), eR=(-.6, .1, -1))
    S0 = {**sit, 'hp': (0, .30, -.78)}
    C['knockdown_loop'] = keys(2.4, [(0, S0), (.6, call), (.95, dict(gR=(-.27, .09, 1.18), sR=(.2, -.15, 1))), (1.3, dict(gR=(-.42, .10, 1.13), sR=(-.25, -.15, 1))), (1.65, dict(gR=(-.28, .09, 1.18), sR=(.2, -.15, 1))), (2.4, 'start')], loop=True)
    C['get_up'] = keys(1.4, [(0, S0), (.5, dict(**{**knee, 'kL': (.25, -1, .3), 'kR': (-.2, -1, 0)})), (.75, dict(gL=(.16, -.26, .60), cL=.3)), (1.4, {**STAND, **{k: BASE[k] for k in BASE if k not in STAND}})])
    return C


CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'poses_{}.json')


def _sig(p): return json.dumps({k: np.round(v, 5).tolist() for k, v in sorted(p.items())})


def tune(who, rig, only=None):
    """подогнать ключи под анатомию героя и запомнить в poses_<кто>.json (запуск: python3 hero_anims.py female male)"""
    f = CACHE.format(who); db = json.load(open(f)) if os.path.exists(f) else {}; new = {}
    for nm, c in author().items():
        for i, k in enumerate(c.get('keys', [])):
            s = nm[:0] + (c['tool'] or '') + _sig(k[1])
            if s in new: continue
            if s in db: new[s] = db[s]; continue
            p, e, bad = rig.tune(k[1], lambda q, t=c['tool']: finish(q, t)); new[s] = {a: np.round(v, 4).tolist() for a, v in p.items()}
            if bad > .5: print(f'  {who} {nm} ключ {i} ({k[0]:.2f} с): остаток {bad:.1f}')
    json.dump(new, open(f, 'w'), ensure_ascii=False); return new


def clips(who=None):
    """клипы; с who — с подогнанными под героя ключами"""
    C = author()
    if who:
        db = json.load(open(CACHE.format(who)))
        for c in C.values():
            for k in c.get('keys', []): k[1] = {a: (np.array(v) if isinstance(v, list) else v) for a, v in db[(c['tool'] or '') + _sig(k[1])].items()}
    return C


DENSE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'frames_{}.json')


def bake(who, rig):
    """кадры всех клипов: план локтей, затем доводка — где запястье всё же вышло за предел, подгоняем сам кадр и плавно
    разносим поправку на соседние. Итог — frames_<кто>.json, его берёт export_hero.py"""
    out = {}
    for nm, c in clips(who).items():
        n = max(2, round(c['dur'] * FPS) + 1); fr = rig.plan([c['f'](i * c['dur'] / (n - 1)) for i in range(n)], c['loop'])
        for _ in range(10):
            fix = {}
            for i, p in enumerate(fr):
                rig.solve(p)
                if max(max(rig.excess(v).values()) for v in rig.rom.values()) > 2 or rig.over > .015: q = rig.tune({**p, 'tz': 9.}, lambda x: finish(x, c['tool']))[0]; fix[i] = {k: np.asarray(q[k], float) - p[k] for k in p if k in q and k != 'tz'}
            if not fix: break
            for j, p in enumerate(fr):
                w = {i: np.exp(-(min(abs(i - j), n - 1 - abs(i - j)) if c['loop'] else abs(i - j)) ** 2 / 4.5) for i in fix}; tot = sum(w.values()); m = max(w.values())
                for k in p: p[k] = p[k] + sum(w[i] * fix[i][k] for i in fix if k in fix[i]) / tot * m
                finish(p, c['tool'])
        out[nm] = [{k: np.round(v, 4).tolist() for k, v in p.items()} for p in fr]
    json.dump(out, open(DENSE.format(who), 'w')); return out


def frames(who):
    return {nm: [{k: (np.array(v) if isinstance(v, list) else v) for k, v in p.items()} for p in fr] for nm, fr in json.load(open(DENSE.format(who))).items()}


def check(rig, who):
    """углы запястья и досягаемость по всем клипам"""
    for nm, fr in frames(who).items():
        w = {}; ov = 0
        for i, p in enumerate(fr):
            rig.solve(p); ov = max(ov, rig.over)
            for s in 'LR':
                for k, x in rig.rom[s].items(): a = w.setdefault(s + k, [0, 0]); a[0] = min(a[0], x); a[1] = max(a[1], x)
        from hero_rig import ROM
        low = ''
        if nm == 'dig':
            from hero_rig import SHOVEL
            z = [rig.socket(p, 'R') for p in fr]; z = [(c - S[:, 1] * SHOVEL)[2] for c, S in z]; low = f' кончик лопаты {min(z) * 100:.0f} см на {np.argmin(z) / FPS:.2f} с, в земле с {next((i / FPS for i, v in enumerate(z) if v < 0), -1):.2f} с'
        if nm.startswith('aim'): c, S = rig.socket(fr[0], 'R'); low = f' ствол мимо на {np.degrees(np.arctan2(-S[0, 1], S[1, 1])):.1f}°'
        bad = {k: (round(a), round(b)) for k, (a, b) in w.items() if a < ROM[k[1:]][0] - 3 or b > ROM[k[1:]][1] + 3}
        print(f'{nm:15s} не достаёт {ov * 100:4.1f} см', 'ПРЕДЕЛЫ ' + str(bad) if bad else 'запястья в норме', low)


if __name__ == '__main__':
    import time
    from hero_rig import Rig
    from hero_data import JOINTS
    for who in sys.argv[1:]: t = time.time(); r = Rig(JOINTS[who]); tune(who, r); bake(who, r); print(who, round(time.time() - t), 'с'); check(r, who)
