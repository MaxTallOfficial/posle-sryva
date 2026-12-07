"""Сжатие сетки по квадрикам ошибки (Garland–Heckbert), чистый Python + numpy. В отличие от Decimate:
границы частей (лицо / волосы / майка …) держатся ровно, важным местам — своя плотность, длинные иглы штрафуются."""
import heapq, numpy as np


def simplify(P, I, label, weight, target, border=30.0, reg=2e-3):
    """P (n,3), I (m,3), label (m,), weight (n,) — важность вершин. → P2, I2, label2"""
    P = P.astype(np.float64).copy(); F = [list(map(int, f)) for f in I]; alive = np.ones(len(F), bool)
    vf = [set() for _ in P]
    for i, f in enumerate(F):
        for v in f: vf[v].add(i)
    A = P[I]; n = np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]); ar = np.linalg.norm(n, axis=1); n /= np.maximum(ar, 1e-18)[:, None]; ar /= 2
    pl = np.concatenate([n, -(n * A[:, 0]).sum(1, keepdims=True)], 1)
    Q = np.zeros((len(P), 4, 4)); K = pl[:, :, None] * pl[:, None, :] * ar[:, None, None]
    for j in range(3): np.add.at(Q, I[:, j], K)
    # рёбра и границы частей
    ed = {}
    for i, f in enumerate(F):
        for a, b in ((f[0], f[1]), (f[1], f[2]), (f[2], f[0])): ed.setdefault((min(a, b), max(a, b)), []).append(i)
    bord = [set() for _ in P]
    for (a, b), fs in ed.items():
        if len(fs) != 2 or label[fs[0]] != label[fs[1]]:
            bord[a].add(b); bord[b].add(a); e = P[b] - P[a]; L2 = e @ e
            for f in fs:
                m = np.cross(e, n[f]); l = np.linalg.norm(m)
                if l < 1e-12: continue
                m /= l; p = np.append(m, -m @ P[a]); k = np.outer(p, p) * L2 * border; Q[a] += k; Q[b] += k
    w = weight.astype(float).copy(); ver = np.zeros(len(P), int); heap = []

    def cost(a, b):
        q = Q[a] + Q[b]; e = P[a] - P[b]; L2 = float(e @ e); pa, pb = P[a], P[b]
        ba, bb = bool(bord[a]), bool(bord[b])
        if ba and bb and b not in bord[a]: return None
        if len(bord[a]) > 2 and len(bord[b]) > 2: return None
        cand = []
        if len(bord[a]) > 2: cand = [pa]
        elif len(bord[b]) > 2: cand = [pb]
        else:
            M = q[:3, :3]; tr = np.trace(M)
            R = M + np.eye(3) * tr * 1e-3; mid = (pa + pb) / 2
            x = np.linalg.solve(R, -q[:3, 3] + tr * 1e-3 * mid) if tr > 0 else mid
            if (x - mid) @ (x - mid) < L2: cand.append(x)
            cand += [pa, pb, mid]
            if ba != bb: cand = [pa] if ba else [pb]
        best = None
        for x in cand:
            h = np.append(x, 1); c = float(h @ q @ h)
            if best is None or c < best[0]: best = (c, x)
        return (max(best[0], 0) + reg * L2 * L2) * max(w[a], w[b]), best[1]

    def push(a, b):
        c = cost(a, b)
        if c: heapq.heappush(heap, (c[0], a, b, ver[a], ver[b], tuple(c[1])))
    for a, b in ed: push(a, b)
    cnt = len(F)

    def ring(v): return {x for f in vf[v] for x in F[f]} - {v}

    def flips(v, o, x):
        for f in vf[v]:
            t = F[f]
            if o in t: continue
            q0 = [P[i] for i in t]; q1 = [x if i == v else P[i] for i in t]
            n0 = np.cross(q0[1] - q0[0], q0[2] - q0[0]); n1 = np.cross(q1[1] - q1[0], q1[2] - q1[0]); l0, l1 = np.linalg.norm(n0), np.linalg.norm(n1)
            if l1 < 1e-12 or n0 @ n1 < 0.3 * l0 * l1: return True
            m = max(((q1[i] - q1[i - 1]) ** 2).sum() for i in range(3))
            if l1 / m < 0.08 and l1 / m < l0 / max(((q0[i] - q0[i - 1]) ** 2).sum() for i in range(3)): return True
        return False
    while cnt > target and heap:
        c, a, b, va, vb, x = heapq.heappop(heap)
        if ver[a] != va or ver[b] != vb: continue
        com = ring(a) & ring(b); sh = vf[a] & vf[b]
        if len(com) != 2 or len(sh) != 2: continue
        x = np.array(x)
        if flips(a, b, x) or flips(b, a, x): continue
        P[a] = x; Q[a] += Q[b]; w[a] = max(w[a], w[b]); ver[a] += 1; ver[b] = -1
        for f in sh:
            alive[f] = False; cnt -= 1
            for v in F[f]: vf[v].discard(f)
        for f in vf[b]: F[f][F[f].index(b)] = a; vf[a].add(f)
        vf[b] = set()
        for y in bord[b]:
            bord[y].discard(b)
            if y != a: bord[y].add(a); bord[a].add(y)
        bord[a].discard(b); bord[a].discard(a); bord[b] = set()
        for y in ring(a): push(min(a, y), max(a, y))
    keep = np.where(alive)[0]; I2 = np.array([F[i] for i in keep]); u, inv = np.unique(I2, return_inverse=True)
    return P[u].astype(np.float32), inv.reshape(-1, 3), np.asarray(label)[keep]
