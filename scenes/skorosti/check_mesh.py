"""Проверка зацепления кодом: вершины зубьев шестерни щупа не должны заходить в тело зуба шестерни ряда."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'courier'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, ldr, timeline as TL, skorosti_model as M

def verts(part):
    return np.array([p for _, ps in ldr.flatten(part) for p in ps], float)

def profile(part, n):
    V = verts(part); r = np.hypot(V[:, 0], V[:, 1]); th = np.arctan2(V[:, 1], V[:, 0])
    p = 2 * np.pi / n
    dev = np.abs((th + p / 2) % p - p / 2)          # отклонение от ближайшего зуба (зуб на угле 0)
    bands = np.linspace(r.max() - 6, r.max(), 13)
    half = []
    for a, b in zip(bands[:-1], bands[1:]):
        m = (r >= a) & (r < b)
        half.append(dev[m].max() if m.any() else 0)
    return r.max(), bands, np.array(half)

TOL = 1.5        # LDU: упрощённый профиль зубьев LDraw у пары 8z-8z заходит до ~1,2 LDU (0,5 мм) — на глаз не видно
bad_total = 0
for k, s in enumerate(TL.SCH):
    z, part, x, _ = M.ROW[s['i']]
    tip, bands, half = profile(part, z)
    for t in np.linspace(s['t_e'], s['t_r'], 25):
        P, st = TL.parts_at(t)
        G = next(p for p in P if p['part'] == part and p['group'] == 'row')
        Pn = [p for p in P if p['group'] == 'probe' and p['part'] == '10928.dat'][0]
        V = verts('10928.dat') @ Pn['rot'].T + Pn['pos']             # в глобальных
        L = (V - G['pos']) @ G['rot']                                 # в локальных шестерни ряда
        sl = np.abs(L[:, 2]) < 9
        r = np.hypot(L[sl, 0], L[sl, 1]); th = np.arctan2(L[sl, 1], L[sl, 0])
        p = 2 * np.pi / z
        dev = np.abs((th + p / 2) % p - p / 2)
        idx = np.clip(np.searchsorted(bands, r) - 1, 0, len(half) - 1)
        pen = np.where(r < bands[0], bands[0] - r, np.where(r < tip, (half[idx] - dev) * r, 0))
        inside = pen > TOL
        bad_total += inside.sum()
        if inside.sum():
            print(f'{z}z t={t:.2f}: {inside.sum()} вершин щупа внутри зуба/тела')
            break
    print(f'{z:>2}z: проверено 25 моментов зацепления')
print('итог:', 'зубья не пересекаются' if bad_total == 0 else 'ЕСТЬ ПЕРЕСЕЧЕНИЯ')
