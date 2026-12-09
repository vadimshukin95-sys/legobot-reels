"""Проверка зацепления кодом: профиль зуба шестерни в бинах (r, z) — наибольшая угловая полуширина материала
зуба; точка другой детали внутри зуба (или ниже впадин в теле шестерни) — проникновение. Рейка — так же, по (y, x mod шаг)."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier'))
import numpy as np, ldr

VC = {}


def verts(part):
    if part not in VC:
        VC[part] = np.array([p for _, ps in ldr.flatten(part) for p in ps], float)
    return VC[part]


class GearProfile:
    def __init__(self, part, z, nr=24, nz=12):
        Vt = verts(part); self.z = z; self.p = 2 * np.pi / z
        r = np.hypot(Vt[:, 0], Vt[:, 1]); th = np.arctan2(Vt[:, 1], Vt[:, 0])
        self.tip = r.max()
        dev = np.abs((th + self.p / 2) % self.p - self.p / 2)
        # граница «тела»: впадины — по радиусу, ниже которого материал сплошной
        self.zmin, self.zmax = Vt[:, 2].min(), Vt[:, 2].max()
        self.re = np.linspace(self.tip * 0.45, self.tip + 0.01, nr + 1)
        self.ze = np.linspace(self.zmin - 0.01, self.zmax + 0.01, nz + 1)
        H = np.full((nr, nz), -1.0)
        ir = np.clip(np.searchsorted(self.re, r) - 1, -1, nr); iz = np.clip(np.searchsorted(self.ze, Vt[:, 2]) - 1, 0, nz - 1)
        for a, b, d in zip(ir, iz, dev):
            if 0 <= a < nr:
                H[a, b] = max(H[a, b], d)
        self.H = H
        # радиус впадин по z: наименьший r, где полуширина < полшага*0.98
        self.root = np.full(nz, self.re[0])
        for b in range(nz):
            for a in range(nr - 1, -1, -1):           # сверху вниз: первый бин со сплошным кольцом — тело
                if H[a, b] >= self.p / 2 * 0.97:
                    self.root[b] = self.re[a + 1]; break

    def penetration(self, Q):
        """Q — точки в локальных координатах шестерни. Наибольшая глубина (LDU)."""
        z = Q[:, 2]; m = (z > self.zmin + 0.3) & (z < self.zmax - 0.3)
        Q = Q[m]
        if not len(Q): return 0.0
        r = np.hypot(Q[:, 0], Q[:, 1]); th = np.arctan2(Q[:, 1], Q[:, 0])
        dev = np.abs((th + self.p / 2) % self.p - self.p / 2)
        iz = np.clip(np.searchsorted(self.ze, Q[:, 2]) - 1, 0, len(self.ze) - 2)
        ir = np.clip(np.searchsorted(self.re, r) - 1, 0, len(self.re) - 2)
        root = self.root[iz]
        h = self.H[ir, iz]
        pen_body = np.where(r < root - 0.5, root - r, 0)
        pen_tooth = np.where((r >= root - 0.5) & (r < self.tip) & (h >= 0), (h - dev) * r, 0)
        return float(max(pen_body.max(), pen_tooth.max(), 0))


def local(Q_world, pos, rot):
    return (Q_world - pos) @ rot


def world(part, pos, rot):
    return verts(part) @ np.asarray(rot).T + np.asarray(pos)


def min_dist(A, B):
    """Грубо: наименьшее расстояние между облаками вершин (для проверки, что зацепление вообще есть)."""
    from numpy.linalg import norm
    best = 1e9
    for i in range(0, len(A), 400):
        d = norm(A[i:i + 400, None, :] - B[None, ::3, :], axis=2).min()
        best = min(best, d)
    return best


class RackProfile:
    """Рейка вдоль X, модули зубьев каждые pitch LDU (зуб k занимает [pitch*k - pitch, pitch*k]); бины по y."""
    def __init__(self, part, pitch=8.0, ny=20, xlim=100):
        Vt = verts(part); self.p = pitch
        m = np.abs(Vt[:, 0]) < xlim
        Vt = Vt[m]
        self.zmin, self.zmax = Vt[:, 2].min(), Vt[:, 2].max()
        self.ye = np.linspace(Vt[:, 1].min() - 0.01, Vt[:, 1].max() + 0.01, ny + 1)
        dev = np.abs(((Vt[:, 0] + pitch / 2) % pitch) - pitch / 2)
        H = np.full(ny, -1.0)
        iy = np.clip(np.searchsorted(self.ye, Vt[:, 1]) - 1, 0, ny - 1)
        for a, d in zip(iy, dev):
            H[a] = max(H[a], d)
        self.H = H

    def penetration(self, Q, side=-1):
        z = Q[:, 2]; m = (z > self.zmin + 0.3) & (z < self.zmax - 0.3) & (Q[:, 1] > self.ye[0]) & (Q[:, 1] < self.ye[-1])
        Q = Q[m]
        if not len(Q): return 0.0
        iy = np.clip(np.searchsorted(self.ye, Q[:, 1]) - 1, 0, len(self.ye) - 2)
        dev = np.abs(((Q[:, 0] + self.p / 2) % self.p) - self.p / 2)
        h = self.H[iy]
        solid = h >= self.p / 2 * 0.97
        pen = np.where(solid, 2.0, np.where(h >= 0, h - dev, 0))
        return float(max(pen.max(), 0))
