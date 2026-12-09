"""Подбор расстояния и цели камеры каждой ячейки: модель на всём ходу механизма помещается в плашку
с полем (по ширине 86 %, по высоте 80 %, чуть выше центра — снизу тень). Пишет cams.json (ключи — имена ячеек)."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, meshcheck as MC, g2_model as M, timeline as TL


def pts_of(p):
    if p['part'] == 'ROPE':
        return np.vstack([p['a'], p['b']])
    return MC.verts(p['part'])[::7] @ p['rot'].T + p['pos']


def cloud(c):
    return np.vstack([pts_of(p) for t in np.linspace(0, TL.T_CARD, 30) for p in M.build(c, t)])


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


def fit(c, v):
    P = cloud(c); tg = (P.min(0) + P.max(0)) / 2; d = 600.0
    for it in range(50):
        S = project(P, tg, d, v['lon'], v['lat'], v['lens'])
        cx, cy = (S[:, 0].min() + S[:, 0].max()) / 2, (S[:, 1].min() + S[:, 1].max()) / 2
        k = max((S[:, 0].max() - S[:, 0].min()) / (TL.PLATE_W * 0.86), (S[:, 1].max() - S[:, 1].min()) / (TL.PLATE_H * 0.80))
        lo, la = np.radians(v['lon']), np.radians(v['lat'])
        fpx = v['lens'] / 36.0 * max(TL.PLATE_W, TL.PLATE_H)
        r_ld = np.array([np.cos(lo), 0, np.sin(lo)])
        u_ld = np.array([np.sin(la) * np.sin(lo), -np.cos(la), -np.sin(la) * np.cos(lo)])
        tg = tg + (cx - TL.PLATE_W / 2) * d / fpx * r_ld - (cy - TL.PLATE_H / 2 - TL.PLATE_H * 0.02) * d / fpx * u_ld
        d *= k ** 0.7
    return dict(lon=v['lon'], lat=v['lat'], lens=v['lens'], dist=round(float(d * v.get('zoom', 1.0)), 1),
                tg=[round(float(x), 1) for x in tg]), 1 / k


if __name__ == '__main__':
    old = json.load(open(TL.CAMS_FILE)) if os.path.exists(TL.CAMS_FILE) else {}
    only = sys.argv[1].split(',') if len(sys.argv) > 1 else M.ORDER
    for c in only:
        old[c], fill = fit(c, TL.VIEW[c]); print(c, old[c], 'fill', round(fill, 3))
    json.dump(old, open(TL.CAMS_FILE, 'w'), indent=1, ensure_ascii=False)
