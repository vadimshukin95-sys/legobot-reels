"""Проверка модели кодом:
1) пересечения деталей (по сетке LDraw: вершины детали внутри выпуклой оболочки другой не считаем — грубо, по AABB
   с допуском 4.5 LDU на посадку шипов) — печатает пары, которые надо посмотреть глазами;
2) зацепление зубьев на полном обороте мотора: вершины 8z не заходят в тело зуба соседа.
python check_model.py"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier')); sys.path.insert(0, HERE)
import numpy as np, ldr, elki_model as M

VC = {}


def verts(part):
    if part not in VC:
        VC[part] = np.array([p for _, ps in ldr.flatten(part) for p in ps], float)
    return VC[part]


def world(p):
    return verts(p['part']) @ p['rot'].T + p['pos']


# ---------- 1. AABB-пересечения
P = M.build(0.3)
BB = [(world(p).min(0), world(p).max(0)) for p in P]
TOL = 4.5
print('Пересечения AABB глубже 4.5 LDU по всем осям (посадка на шипы / ось в отверстии — норма):')
for i in range(len(P)):
    for j in range(i + 1, len(P)):
        lo = np.maximum(BB[i][0], BB[j][0]); hi = np.minimum(BB[i][1], BB[j][1])
        ov = hi - lo
        if (ov > TOL).all():
            print(f"  {P[i]['note']:<42} × {P[j]['note']:<42} {np.round(ov, 1)}")


# ---------- 2. зубья
def profile(part, n):
    V = verts(part); r = np.hypot(V[:, 0], V[:, 1]); th = np.arctan2(V[:, 1], V[:, 0])
    p = 2 * np.pi / n
    dev = np.abs((th + p / 2) % p - p / 2)
    bands = np.linspace(r.max() - 6, r.max(), 13)
    half = []
    for a, b in zip(bands[:-1], bands[1:]):
        m = (r >= a) & (r < b)
        half.append(dev[m].max() if m.any() else 0)
    return r.max(), bands, np.array(half)


GEAR = {'M': ('3648b.dat', 24), 'A': ('10928.dat', 8), 'I': ('10928.dat', 8), 'B': ('10928.dat', 8)}
pairs = [('M', 'A'), ('M', 'I'), ('I', 'B')]
bad = 0
for g_in, g_tool in pairs:
    part, z = GEAR[g_in]; tip, bands, half = profile(part, z)
    worst = 0
    for th in np.linspace(0, 2 * np.pi / 3, 121):            # треть оборота мотора = полный оборот 8z
        PP = M.build(th, decor=False)
        G = next(p for p in PP if p['group'] == g_in and p['part'] == part)
        T = next(p for p in PP if p['group'] == g_tool and p['part'] == GEAR[g_tool][0])
        L = (world(T) - G['pos']) @ G['rot']
        sl = np.abs(L[:, 2]) < 9
        r = np.hypot(L[sl, 0], L[sl, 1]); a = np.arctan2(L[sl, 1], L[sl, 0])
        p = 2 * np.pi / z
        dev = np.abs((a + p / 2) % p - p / 2)
        idx = np.clip(np.searchsorted(bands, r) - 1, 0, len(half) - 1)
        pen = np.where(r < bands[0], bands[0] - r, np.where(r < tip, (half[idx] - dev) * r, 0))
        worst = max(worst, pen.max())
    flag = 'OK' if worst <= 1.5 else 'ПЕРЕСЕЧЕНИЕ'
    bad += worst > 1.5
    print(f'{g_in}{z} ← {g_tool}: наибольшее заглубление {worst:.2f} LDU  {flag}')
print('зубья:', 'не пересекаются' if bad == 0 else 'ЕСТЬ ПЕРЕСЕЧЕНИЯ')
