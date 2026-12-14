"""«Только 1 из 4 не заклинит» — четыре узла LEGO Education с реальным мотором WeDo 2.0 (21980.dat).
Светлая студийная палитра (LTGREY основание, WHITE/AZURE/LIME/GREEN рама, яркие маркеры вращения на шестернях).
LDraw: LDU (1 шип = 20), Y вниз, к зрителю −Z, стол y = 0.
  1 tri   (КЛИН)     — замкнутый треугольник из 3 шестерён 24z (стороны 3 шипа)
  2 sq4   (РАБОТАЕТ) — замкнутый квадрат из 4 шестерён 24z (3×3 шипа)
  3 cross (КЛИН)     — две разные пары на двух общих осях (8→24 и 24→8)
  4 worm  (КЛИН)     — червячная передача наоборот (мотор крутит 24z, упирается в червяк 4716)
"""
import numpy as np


def rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], float)


def ry(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], float)


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


def cols(cx, cy, cz):
    return np.column_stack([cx, cy, cz]).astype(float)


I = np.eye(3)
X2Z = ry(-np.pi / 2)                            # локальная ось X (оси/штифты) → Z
Z2X = ry(np.pi / 2)                             # локальная ось Z (червяк/втулка) → X
ALONG_Z = ry(np.pi / 2)                         # кирпич/пластина длиной вдоль Z
BEAM_XY = cols((0, 0, 1), (0, 1, 0), (1, 0, 0))  # балка: отверстия → +Z, длина → +X

BLACK, BLUE, RED, YELLOW, WHITE, LIME, GREEN = 0, 1, 4, 14, 15, 27, 10
TAN, LTGREY, DKGREY, ORANGE, AZURE = 19, 71, 72, 191, 322

ORDER = ['tri', 'sq4', 'cross', 'worm']
WORKS = {'tri': False, 'sq4': True, 'cross': False, 'worm': False}
NAMES = {
    'tri': '3 в кольце',
    'sq4': 'Чётное кольцо',
    'cross': 'Разные пары',
    'worm': 'Самоторможение',
}

# Фазы зацеплений (meshcheck: 0.00 LDU проникновение в покое и на ходу)
PH_TRI = np.radians(3.75)
PH_SQ = np.radians(7.5)
PH_CROSS_L = np.radians(0.0)
PH_CROSS_R = np.radians(22.5)
PH_WORM_G = np.radians(0.0)
PH_WORM_W = np.radians(90.0)

T_START = 1.8
RPM_WORK = 48.0                     # бодрое и плавное вращение ячейки №2


def cell_key(c):
    return ORDER[c - 1] if isinstance(c, int) else c


def jam_angle(t):
    """Две упругие попытки мотора провернуть заклинивший узел (люфт ~2.2° и отскок)."""
    if t < T_START:
        return 0.0
    dt = t - T_START
    amp = np.radians(2.2)
    for t0 in (0.0, 0.42):
        u = (dt - t0) / 0.36
        if 0.0 < u < 1.0:
            return amp * np.sin(np.pi * u) * (1.0 + 0.25 * np.sin(6 * np.pi * u))
    return 0.0


def work_angle(t):
    """Плавный разгон ячейки №2 с t = T_START и равномерное вращение."""
    if t < T_START:
        return 0.0
    dt = t - T_START
    w = RPM_WORK * 2 * np.pi / 60.0
    tr = 0.38
    if dt < tr:
        return w * (dt * dt) / (2.0 * tr)
    return w * (dt - tr / 2.0)


class Parts(list):
    def add(self, g, c, part, pos, rot=I, note=''):
        self.append(dict(group=g, color=c, part=part, pos=np.array(pos, float), rot=np.array(rot, float), note=note))


def add_base_and_motor(P, mx, mz_front=40.0, wall_z=30.0, base_cx=10.0, wide=False):
    """Светлое аккуратное основание LTGREY, подставка AZURE и мотор WeDo 2.0 (выход mx, -62, mz_front)."""
    if wide:
        for z in (-20, 20, 60, 100, 140):
            P.add('frame', LTGREY, '3738.dat', (base_cx, -8, z), I, 'основание: пластина 2x8')
    else:
        for z in (0, 40, 80, 120):
            P.add('frame', LTGREY, '3738.dat', (base_cx, -8, z), I, 'основание: пластина 2x8')
    P.add('frame', AZURE, '3001.dat', (mx, -32, mz_front + 50), ALONG_Z, 'подставка мотора: кирпич 2x4')
    P.add('frame', AZURE, '3003.dat', (mx, -32, mz_front + 100), I, 'подставка мотора: кирпич 2x2')
    P.add('motor', WHITE, '21980.dat', (mx, -88, mz_front + 20), I, 'мотор WeDo 2.0')
    # Аккуратные белые опоры + лаймовый техно-кирпич
    for sx in (-60, 60):
        P.add('frame', WHITE, '3004.dat', (sx, -32, wall_z), I, 'опора рамы: кирпич 1x2')
        P.add('frame', WHITE, '3023.dat', (sx, -40, wall_z), I, 'опора рамы: пластина 1x2')
        P.add('frame', WHITE, '3023.dat', (sx, -48, wall_z), I, 'опора рамы: пластина 1x2')
    P.add('frame', LIME, '3702.dat', (0, -72, wall_z), I, 'техно-кирпич 1x8 (рама)')


def add_beam_between(P, g, color, p1, p2, z, note=''):
    v = np.array(p2, float) - np.array(p1, float)
    ang = np.arctan2(v[1], v[0])
    u = v / np.linalg.norm(v)
    center_xy = np.array(p1, float) + 40.0 * u
    rot = rz(ang) @ BEAM_XY
    P.add(g, color, '32316.dat', (center_xy[0], center_xy[1], z), rot, note)


def add_gear_marker(P, g, gear_pos, R, pin_color, bush_color):
    """Яркий маркер вращения в штатном отверстии (10, -10) шестерни 24z: штифт 3749 (штифтом в шестерню, осью наружу) + полувтулка."""
    offset = R @ np.array([10.0, -10.0, 0.0])
    pos_pin = np.array(gear_pos, float) + offset + np.array([0.0, 0.0, -10.0])
    pos_cap = np.array(gear_pos, float) + offset + np.array([0.0, 0.0, -15.0])
    # Z2X = ry(+pi/2): -X (штифт с прорезью) → +Z (внутрь отверстия 3648b), +X (крест) → -Z (наружу под полувтулку 4265c)
    P.add(g, pin_color, '3749.dat', pos_pin, R @ Z2X, f'метка вращения: штифт ({g})')
    P.add(g, bush_color, '4265c.dat', pos_cap, R, f'метка вращения: колпачок ({g})')


# ---------------------------------------------------------------- 1. Треугольник из 3 шестерён 24z (КЛИН)
def cell_tri(t):
    P = Parts()
    d = jam_angle(t)
    add_base_and_motor(P, mx=-20.0, mz_front=40.0, wall_z=30.0, base_cx=10.0)
    pA = (-20.0, -62.0)
    pB = (40.0, -62.0)
    pC = (10.0, -62.0 - 60.0 * np.sin(np.pi / 3.0))
    add_beam_between(P, 'frame', GREEN, pA, pC, z=10.0, note='балка 1x5 (левая A-C)')
    add_beam_between(P, 'frame', GREEN, pB, pC, z=-10.0, note='балка 1x5 (правая B-C)')
    gears = [
        ('A', pA, PH_TRI + d, RED, ORANGE),
        ('B', pB, PH_TRI - 0.5 * d, AZURE, YELLOW),
        ('C', pC, PH_TRI - 0.5 * d, LIME, YELLOW),
    ]
    for g, (x, y), ang, cap_c, mark_c in gears:
        R = rz(ang)
        if g == 'A':
            P.add(g, BLACK, '3706.dat', (x, y, 0.0), R @ X2Z, 'ось 6 (мотор → A)')
        elif g == 'B':
            P.add(g, BLACK, '3706.dat', (x, y, -8.0), R @ X2Z, 'ось 6 (B)')
            P.add(g, LTGREY, '3713.dat', (x, y, 10.0), R, 'втулка-проставка (B)')
        else:
            P.add(g, DKGREY, '87083.dat', (x, y, -16.0), R @ X2Z, 'ось 4 (C)')
        P.add(g, DKGREY, '3648b.dat', (x, y, -30.0), R, f'шестерня 24z ({g})')
        P.add(g, cap_c, '4265c.dat', (x, y, -45.0), R, f'полувтулка ({g})')
        add_gear_marker(P, g, (x, y, -30.0), R, TAN, mark_c)
    return P


# ---------------------------------------------------------------- 2. Квадрат из 4 шестерён 24z (РАБОТАЕТ!)
def cell_sq4(t):
    P = Parts()
    a = work_angle(t)
    add_base_and_motor(P, mx=-20.0, mz_front=40.0, wall_z=30.0, base_cx=10.0)
    pA = (-20.0, -62.0)
    pB = (40.0, -62.0)
    pC = (40.0, -122.0)
    pD = (-20.0, -122.0)
    add_beam_between(P, 'frame', GREEN, pA, pD, z=10.0, note='стойка 1x5 (левая A-D)')
    add_beam_between(P, 'frame', GREEN, pB, pC, z=10.0, note='стойка 1x5 (правая B-C)')
    add_beam_between(P, 'frame', AZURE, pD, pC, z=-10.0, note='перекладина 1x5 (D-C)')
    gears = [
        ('A', pA, +a, RED, ORANGE),
        ('B', pB, -a + PH_SQ, AZURE, YELLOW),
        ('C', pC, +a, LIME, ORANGE),
        ('D', pD, -a + PH_SQ, AZURE, YELLOW),
    ]
    for g, (x, y), ang, cap_c, mark_c in gears:
        R = rz(ang)
        if g == 'A':
            P.add(g, BLACK, '3706.dat', (x, y, 0.0), R @ X2Z, 'ось 6 (мотор → A)')
        elif g == 'B':
            P.add(g, BLACK, '3706.dat', (x, y, -8.0), R @ X2Z, 'ось 6 (B)')
        else:
            P.add(g, DKGREY, '87083.dat', (x, y, -16.0), R @ X2Z, f'ось 4 ({g})')
        if g in ('A', 'B'):
            P.add(g, LTGREY, '3713.dat', (x, y, -10.0), R, f'втулка-проставка ({g})')
        P.add(g, DKGREY, '3648b.dat', (x, y, -30.0), R, f'шестерня 24z ({g})')
        P.add(g, cap_c, '4265c.dat', (x, y, -45.0), R, f'полувтулка ({g})')
        add_gear_marker(P, g, (x, y, -30.0), R, TAN, mark_c)
    return P


# ---------------------------------------------------------------- 3. Две пары крест-накрест на общих осях (КЛИН)
def cell_cross(t):
    P = Parts()
    d = jam_angle(t)
    add_base_and_motor(P, mx=-20.0, mz_front=40.0, wall_z=30.0, base_cx=0.0)
    for sx in (-60, 60):
        P.add('frame', WHITE, '3004.dat', (sx, -32, 10.0), I, 'опора передней стенки: кирпич 1x2')
        P.add('frame', WHITE, '3023.dat', (sx, -40, 10.0), I, 'опора передней стенки: пластина 1x2')
        P.add('frame', WHITE, '3023.dat', (sx, -48, 10.0), I, 'опора передней стенки: пластина 1x2')
    P.add('frame', LIME, '3702.dat', (0, -72, 10.0), I, 'техно-кирпич 1x8 (передний)')

    RL = rz(PH_CROSS_L + d)
    P.add('L', BLACK, '3706.dat', (-20.0, -62.0, -5.0), RL @ X2Z, 'левая ось 6 (мотор)')
    P.add('L', DKGREY, '3648b.dat', (-20.0, -62.0, -16.0), RL, 'шестерня 24z (левая задняя)')
    P.add('L', YELLOW, '4265c.dat', (-20.0, -62.0, -31.0), RL, 'полувтулка (левая)')
    P.add('L', DKGREY, '10928.dat', (-20.0, -62.0, -46.0), RL, 'шестерня 8z (левая передняя)')
    P.add('L', RED, '4265c.dat', (-20.0, -62.0, -61.0), RL, 'полувтулка красная (вход L)')

    RR = rz(PH_CROSS_R - 0.5 * d)
    P.add('R', BLACK, '3706.dat', (20.0, -62.0, -12.0), RR @ X2Z, 'правая ось 6')
    P.add('R', DKGREY, '10928.dat', (20.0, -62.0, -16.0), RR, 'шестерня 8z (правая задняя)')
    P.add('R', YELLOW, '4265c.dat', (20.0, -62.0, -31.0), RR, 'полувтулка (правая)')
    P.add('R', DKGREY, '3648b.dat', (20.0, -62.0, -46.0), RR, 'шестерня 24z (правая передняя)')
    P.add('R', AZURE, '4265c.dat', (20.0, -62.0, -61.0), RR, 'полувтулка (правая передняя)')
    add_gear_marker(P, 'R', (20.0, -62.0, -46.0), RR, TAN, YELLOW)
    return P


# ---------------------------------------------------------------- 4. Червячная передача наоборот (КЛИН)
def cell_worm(t):
    P = Parts()
    d = jam_angle(t)
    add_base_and_motor(P, mx=0.0, mz_front=40.0, wall_z=30.0, base_cx=0.0, wide=True)
    # Стройные белые опоры 1x2 с лаймовой верхушкой — не перекрывают мотор и дают высокий контраст червяку и 24z
    for sx in (-50.0, 50.0):
        P.add('frame', WHITE, '3004.dat', (sx, -32, -20), ALONG_Z, 'башня червяка: кирпич 1x2')
        P.add('frame', AZURE, '3004.dat', (sx, -56, -20), ALONG_Z, 'башня червяка: кирпич 1x2')
        P.add('frame', WHITE, '3004.dat', (sx, -80, -20), ALONG_Z, 'башня червяка: кирпич 1x2')
        P.add('frame', WHITE, '3023.dat', (sx, -88, -20), ALONG_Z, 'башня червяка: пластина 1x2')
        P.add('frame', LIME, '3700.dat', (sx, -112, -20), ALONG_Z, 'опора оси червяка: техно-кирпич 1x2')

    Rg = rz(PH_WORM_G + d)
    P.add('G', BLACK, '3706.dat', (0.0, -62.0, 0.0), Rg @ X2Z, 'ось 6 (мотор → 24z)')
    P.add('G', DKGREY, '3648b.dat', (0.0, -62.0, -20.0), Rg, 'шестерня 24z (ведущая!)')
    P.add('G', RED, '4265c.dat', (0.0, -62.0, -35.0), Rg, 'полувтулка красная (вход 24z)')
    add_gear_marker(P, 'G', (0.0, -62.0, -20.0), Rg, TAN, ORANGE)

    Rw = rx(PH_WORM_W)
    P.add('W', LTGREY, '44294.dat', (0.0, -102.0, -20.0), Rw, 'ось 7 (червяк)')
    P.add('W', DKGREY, '4716.dat', (0.0, -102.0, -20.0), Rw @ Z2X, 'червяк 4716')
    for bx in (-30.0, 30.0):
        P.add('W', YELLOW, '3713.dat', (bx, -102.0, -20.0), Rw @ Z2X, 'втулка центрирующая')
    for bx in (-65.0, 65.0):
        P.add('W', ORANGE, '4265c.dat', (bx, -102.0, -20.0), Rw @ Z2X, 'полувтулка-флажок')
    return P


BUILDERS = {'tri': cell_tri, 'sq4': cell_sq4, 'cross': cell_cross, 'worm': cell_worm}


def build(c, t=0.0):
    return BUILDERS[cell_key(c)](t)
