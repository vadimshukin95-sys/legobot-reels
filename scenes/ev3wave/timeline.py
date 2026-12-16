"""Wave cascade, camera and the 78 part transforms in stud coordinates."""

from math import sin, cos, pi, tau, asin
import numpy as np

FPS = 30
FRAMES = 570
PLATES = 496


def clip(u):
    return min(1, max(0, u))


def smooth(u):
    u = clip(u)
    return u * u * (3 - 2 * u)


def spin(t):
    u = clip((t - 0.36) / 6.36)
    a = 0.106
    b = (
        u * u / 2 / a
        if u < a
        else 1 - a - (1 - u) ** 2 / 2 / a
        if u > 1 - a
        else u - a / 2
    ) / (1 - a)
    return 2 * pi * b + 0.018 * sin(10 * pi * b)


def curve(seq, t):
    if t <= seq[0][0]:
        return seq[0][1]
    for (a, y, m), (b, z, n) in zip(seq, seq[1:]):
        if t <= b:
            u = (t - a) / (b - a)
            return (
                y + (z - y) * smooth(u) + (b - a) * u * (1 - u) * ((1 - u) * m - u * n)
            )
    return seq[-1][1]


def poses(t):
    s = spin(t)
    shaft = s - 3 * pi / 8
    res = [0, shaft, -5 * s]
    for side in range(2):
        u = t - side * 0.048 * smooth((t - 4) / 2)
        D = asin(0.75 / 2)
        a = shaft + D
        st = 4.25
        direct = lambda r: spin(r) - 3 * pi / 8 + D
        # Tangential pickup, gravity-assisted roll-over, damped settle
        if u < st:
            ang = max(0, a)
        else:
            v = direct(st)
            ang = curve(
                [
                    (st, v, 1.08),
                    (4.86, 4.19, 1.88),
                    (5.62, 6.03, 1.92),
                    (6.12, 6.75, 0),
                    (6.88, 6.046, 0),
                    (7.58, 6.4, 0),
                    (8.2, 6.22, 0),
                    (8.8, 6.3, 0),
                    (9.46, tau, 0),
                ],
                u,
            )
        res.append(ang)
        for j, mid in enumerate([5.66, 7.37, 9.0, 10.6, 12.34], 2):
            D = pi - asin(0.75 / j)
            q = u - mid - (0.026 * side * (j - 2))
            nextang = curve(
                [
                    (-1.91, 0, 0),
                    (-1.51, 0.19, 1.1),
                    (-0.78, 1.96, 2.1),
                    (0, pi + 0.035, 1.15),
                    (0.73, 4.52, 2.58),
                    (1.45, tau, 1.86),
                    (2, 6.85, 0),
                    (2.73, 6.057, 0),
                    (3.36, 6.36, 0),
                    (3.99, tau, 0),
                ],
                q,
            )
            ang = max(ang - D, min(nextang, ang + D))
            res.append(ang)
    return res


def lens(t):
    a = smooth((t - 0.05) / 3.35)
    b = smooth((t - 4) / 8.8)
    c = smooth((t - 11.85) / 4.3)
    az = 1.05 - 0.34 * a - 0.38 * b + 0.29 * c
    el = 0.208 + 0.07 * a + 0.04 * b - 0.10 * c
    target = np.array(
        [6.25 - 3.55 * a - 0.72 * b + 0.42 * c, 0, 11.7 + 1.98 * a - 0.55 * b - 1.6 * c]
    )
    width = 25.8 + 6.6 * a - 3.1 * b + 0.9 * c
    dist = width * 2.67
    fw = np.array([-sin(az) * cos(el), cos(az) * cos(el), -sin(el)])
    rr = np.array([cos(az), sin(az), 0])
    up = np.cross(rr, fw)
    scale = width / 1080 / dist
    return np.array([target - fw * dist, fw, rr * scale, up * scale], "f")


def screen(c, p):
    v = np.array(p) - c[0]
    k = v @ c[1]
    return (
        540 + (v @ c[2]) / np.dot(c[2], c[2]) / k,
        960 - (v @ c[3]) / np.dot(c[3], c[3]) / k,
    )


X, Y, Z = np.eye(3)
I = np.eye(3)
B = np.array([-Y, X, Z]).T
G = np.array([Y, Z, X]).T
F = np.array([X, Z, -Y]).T


def rot(a):
    return np.array([[1, 0, 0], [0, cos(a), -sin(a)], [0, sin(a), cos(a)]])


def unit(a):
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-10)


colors = dict(k=0, r=4, w=15, s=71, d=72, y=14, b=1)
parts = []


def add(group, num, c, x, y, z, R=I):
    parts.append((group, str(num) + ".dat", colors[c], np.array([x, y, z]), R))


H = 16.5


def model():
    for sign in (-1, 1):
        a = lambda num, c, x, y, z, R=B: add(0, num, c, x * sign, y, z, R)
        a(64179, "s", 7, 0, 1.5, F)
        a(32316, "s", 9, 0, 0.5, F)
        for y in [-1, 1]:
            a(2780, "k", 9, y, 1, G.T)
        a(40490, "s", 10, 0, 5.5)
        a(40490, "s", 9, 0, 12.5)
        a(32526, "w", 11, 0, 5.5, rot(pi) @ B)
        for z in [3.5, 5.5]:
            a(2780, "k", 10.5, 0, z, I)
        a(6558, "b", 10, 0, 1.5, I if sign < 0 else np.diag([-1, -1, 1]))
        a(6558, "b", 10, 2, 1.5, I if sign < 0 else np.diag([-1, -1, 1]))
        for z in (8.5, 9.5):
            a(32054, "r", 10, 0, z, I if sign < 0 else np.diag([-1, -1, 1]))
        for x in [-1, 1]:
            a(2780, "k", 5, 3 * x, 1, G.T)
        add(0, 32525, "s", 0, sign * 3, 0.5, np.array([Y, Z, X]).T)
        # crankshaft
        add(1, 3708, "k", sign * 6, 0, 0)
        add(1, 32184, "d", sign * 0.5, 0, -1, np.array([X, Z, -Y]).T)
        add(1, 3713, "s", sign * 7.5, 0, 0, G)
        add(1, "4265c", "y", sign * 8.25, 0, 0, G)
        for j in range(1, 7):
            gr = j + 2 + (6 if sign > 0 else 0)
            length = 13 if sign > 0 else 15
            add(
                gr,
                41239 if length == 13 else 32278,
                "s" if sign > 0 else "w",
                sign * (j + 0.5),
                0,
                j - (length - 1) / 2,
                B,
            )
            if j >= 2:
                add(gr, 2780, "k", sign * j, 0, j, I)
    add(1, 3705, "k", 0, 0, -2)
    add(1, 3649, "s", 10, 0, 0, G)
    add(1, 3713, "s", 11, 0, 0, G)
    add(1, "4265c", "y", 11.75, 0, 0, G)
    add(1, 3713, "s", -10, 0, 0, G)
    add(1, 3713, "s", -11, 0, 0, G)
    add(1, "4265c", "y", -11.75, 0, 0, G)
    add(2, 3706, "k", 10.5, 0, 0)
    add(2, 10928, "d", 10, 0, 0, G)
    add(2, 3713, "s", 8, 0, 0, G)
    add(2, 3713, "s", 11, 0, 0, G)
    add(2, "4265c", "y", 11.75, 0, 0, G)
    add(2, 6629, "k", 12.5, 0, 0, rot(pi) @ B)
    add(2, 4519, "s", 13.5, 2.4, -6.8)
    add(2, 3713, "s", 13.5, 2.4, -6.8, G)
    add(2, 3713, "s", 14.5, 2.4, -6.8, G)


model()


def parts_at(t):
    angles = poses(t)
    for group, part, code, pos, R in parts:
        r = rot(angles[group])
        o = np.array([0, 0, 0 if not group else H - 3 if group == 2 else H])
        yield group, part, code, r @ pos + o, r @ R
