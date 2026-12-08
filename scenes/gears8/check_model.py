"""Проверка модели кодом по всему ролику: зацепления (meshcheck), детали под столом, пересечения AABB
движущихся групп с рамой и друг с другом (посадка на ось/шип — норма, печатается для просмотра глазами).
python check_model.py [ячейки через запятую]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, meshcheck as MC, gears8_model as M

TS = np.linspace(0, 9.5, 77)


def W(p):
    if p['part'] == 'BELT':
        P, r = M.belt_path(); return P
    return MC.verts(p['part']) @ p['rot'].T + p['pos']


def find(P, part, group=None):
    return next(p for p in P if p['part'] == part and (group is None or p['group'] == group))


def gear_pen(P, pa, za, pb, zb, ga=None, gb=None, oneway=False):
    A, B = find(P, pa, ga), find(P, pb, gb)
    GA = MC.GearProfile(pa, za) if pa not in PROF else PROF[pa]; PROF[pa] = GA
    w = GA.penetration((W(B) - A['pos']) @ A['rot'])
    if not oneway:
        GB = MC.GearProfile(pb, zb) if pb not in PROF else PROF[pb]; PROF[pb] = GB
        w = max(w, GB.penetration((W(A) - B['pos']) @ B['rot']))
    return w


PROF = {}


def rack_pen(P):
    R, A = find(P, '64781.dat'), find(P, '32270.dat')
    Q = (W(A) - R['pos']) @ R['rot']                     # пиньон в системе рейки; зуб toothr: вершина y −7,5 (±1), основание −2,5 (±3)
    m = (np.abs(Q[:, 2]) < 9.7) & (Q[:, 1] > -7.5) & (Q[:, 1] < 10) & (np.abs(Q[:, 0]) < 60)
    Q = Q[m]
    w = 0.0
    if len(Q):
        dev = np.abs(((Q[:, 0] + 4) % 8) - 4)
        w = max(0.0, float((np.interp(Q[:, 1], [-7.5, -2.5], [1, 3], right=4) - dev).max()))
    VR = MC.verts('64781.dat'); VR = VR[np.abs(VR[:, 0]) < 70]
    G = MC.GearProfile('32270.dat', 12) if 'p12' not in PROF else PROF['p12']; PROF['p12'] = G
    w = max(w, G.penetration(((VR @ R['rot'].T + R['pos']) - A['pos']) @ A['rot']))
    return w


MESH = {1: lambda P: gear_pen(P, '10928.dat', 8, '3648b.dat', 24),
        2: lambda P: gear_pen(P, '3648b.dat', 24, '4716.dat', 1, oneway=True),
        3: lambda P: gear_pen(P, '32498.dat', 36, '32270.dat', 12),
        4: lambda P: gear_pen(P, '3650c.dat', 24, '3647.dat', 8),
        5: rack_pen}


def aabb(p):
    V = W(p); return V.min(0), V.max(0)


cells = list(map(int, sys.argv[1].split(','))) if len(sys.argv) > 1 else list(range(1, 9))
for c in cells:
    print(f'=== ячейка {c}: {M.NAMES[c]} ({M.KITS[c]})')
    worst, below = 0.0, 0.0
    for t in TS:
        P = M.build(c, t)
        if c in MESH:
            worst = max(worst, MESH[c](P))
        for p in P:
            below = max(below, W(p)[:, 1].max())
    if c in MESH:
        print(f'  зацепление: наибольшее проникновение {worst:.2f} LDU', 'OK' if worst <= 1.0 else 'ПЕРЕСЕЧЕНИЕ')
    print(f'  ниже стола: {below:.1f} LDU', 'OK' if below <= 0.6 else 'ДЕТАЛЬ ПОД СТОЛОМ')
    # AABB по нескольким моментам
    seen = set()
    for t in (0.0, 1.7, 3.9, 6.1):
        P = M.build(c, t); B = [aabb(p) for p in P]
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                if P[i]['group'] == P[j]['group'] or 'BELT' in (P[i]['part'], P[j]['part']):
                    continue
                ov = np.minimum(B[i][1], B[j][1]) - np.maximum(B[i][0], B[j][0])
                if (ov > 4.5).all():
                    k = (P[i]['note'], P[j]['note'])
                    if k not in seen:
                        seen.add(k); print(f'  AABB: {P[i]["note"]} × {P[j]["note"]}  {np.round(ov, 1)}')
    if c == 7:
        ys = [M.cam_top(M.w_in(7, t)) for t in TS]; print(f'  ход толкателя: {min(ys):.1f} … {max(ys):.1f} (ход {max(ys) - min(ys):.1f})')
    if c == 8:
        th = np.linspace(0, 2 * np.pi, 361); o = np.unwrap([M.out_angle(x) for x in th]); w = np.gradient(o, th)
        print(f'  выход кардана: скорость от {abs(w).min():.3f} до {abs(w).max():.3f} входной (теория {np.cos(M.BETA8):.3f} … {1 / np.cos(M.BETA8):.3f})')
