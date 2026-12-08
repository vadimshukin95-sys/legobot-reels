"""Подбор расстояния и цели камеры каждой ячейки: модель на всём ходу механизма помещается в плашку
с полем 8 % (сверху 6 %, снизу оставлено место тени). Пишет cams.json."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, meshcheck as MC, gears8_model as M, timeline as TL


def cloud(c):
    pts = []
    for t in np.linspace(0, TL.T_CARD, 24):
        for p in M.build(c, t):
            V = M.belt_path()[0] if p['part'] == 'BELT' else MC.verts(p['part'])[::7] @ p['rot'].T + p['pos']
            pts.append(V)
    return np.vstack(pts)


def b(p):
    p = np.asarray(p, float); return np.c_[p[:, 0], p[:, 2], -p[:, 1]] / 20.0


def project(P, tg, d, lon, lat, lens):
    lo, la = np.radians(lon), np.radians(lat)
    tgb = b([tg])[0]
    loc = tgb + d / 20 * np.array([np.cos(la) * np.sin(lo), -np.cos(la) * np.cos(lo), np.sin(la)])
    f = tgb - loc; f /= np.linalg.norm(f); r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f)
    fpx = lens / 36.0 * max(TL.PLATE_W, TL.PLATE_H)
    q = b(P) - loc; z = q @ f
    return np.c_[TL.PLATE_W / 2 + (q @ r) / z * fpx, TL.PLATE_H / 2 - (q @ u) / z * fpx]


out = {}
for c in range(1, 9):
    P = cloud(c); v = TL.VIEW[c]
    tg = (P.min(0) + P.max(0)) / 2
    d = 600.0
    for it in range(40):
        S = project(P, tg, d, v['lon'], v['lat'], v['lens'])
        cx, cy = (S[:, 0].min() + S[:, 0].max()) / 2, (S[:, 1].min() + S[:, 1].max()) / 2
        sx = (S[:, 0].max() - S[:, 0].min()) / (TL.PLATE_W * 0.86)
        sy = (S[:, 1].max() - S[:, 1].min()) / (TL.PLATE_H * 0.80)
        k = max(sx, sy)
        # сдвиг цели в плоскости экрана: приблизительно через масштаб
        lo, la = np.radians(v['lon']), np.radians(v['lat'])
        fpx = v['lens'] / 36.0 * max(TL.PLATE_W, TL.PLATE_H)
        r_ld = np.array([np.cos(lo), 0, np.sin(lo)])                       # вправо на экране (LDraw)
        u_ld = np.array([np.sin(la) * np.sin(lo), -np.cos(la), -np.sin(la) * np.cos(lo)])   # вверх на экране (LDraw)
        tg = tg + (cx - TL.PLATE_W / 2) * d / fpx * r_ld - (cy - TL.PLATE_H / 2 - TL.PLATE_H * 0.02) * d / fpx * u_ld
        d *= k ** 0.7
    out[c] = dict(lon=v['lon'], lat=v['lat'], lens=v['lens'], dist=round(float(d * v.get('zoom', 1.0)), 1), tg=[round(float(x), 1) for x in tg])
    print(c, out[c], 'fill', round(1 / k, 3))
json.dump(out, open(os.path.join(HERE, 'cams.json'), 'w'), indent=1, ensure_ascii=False)
