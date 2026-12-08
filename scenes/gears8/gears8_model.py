"""«8 механизмов из вашего набора» — восемь узлов LEGO Education в сетке 2×4 (модель LEGObot).
LDraw: LDU, Y вниз, к зрителю −Z, стол y = 0. Каждая ячейка — отдельная маленькая сцена со своей камерой.
Положения и фазы зацеплений подобраны кодом (meshcheck.py / check_model.py): зубья не проникают друг в друга.

 1 Цилиндрическая  WeDo 2.0   8z → 24z (межосевое 40)
 2 Червячная       WeDo 2.0   червяк → 24z в коробке 6588 (1 оборот 24z = 24 оборота червяка)
 3 Коническая      SPIKE Prime 12z → 36z (двойной конус) под 90°: 12z на 1 модуль выше и 2,5 модуля впереди оси 36z
 4 Коронная        9686       8z → коронная 24z: ось 8z на 16 LDU (2 пластины) над серединой коронной
 5 Реечная         SPIKE Prime 12z ↔ рейка 1×13 зубьями вверх: ось 12z на 1 модуль выше середины рейки
 6 Ременная        WeDo 2.0   полувтулка → шкив, ремень 33 мм (ускорение ×3,4 в обратную сторону — замедление)
 7 Кулачковая      9686       кулачок 6575 → толкатель (ось через техно-пластину)
 8 Карданная       9686       карданный шарнир 61903, валы под 30°
"""
import numpy as np


def rx(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def rot_axis(u, a):
    u = np.asarray(u, float); u = u / np.linalg.norm(u)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


I = np.eye(3)
FLAT = rx(np.pi / 2)                                         # ось детали Z → вверх (−Y): шестерня лежит
X2Z = ry(-np.pi / 2)                                         # ось детали X → Z (оси вдоль взгляда камеры)
X2Y = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)    # ось детали X → вертикаль
Z2X = ry(np.pi / 2)                                          # ось детали Z → X
POST_Z = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)   # балка стоит, отверстия вдоль Z
POST_X = np.array([[0, 1, 0], [0, 0, -1], [-1, 0, 0]], float)  # балка стоит, отверстия вдоль X
BEAM_X = ry(np.pi / 2)                                       # балка лежит вдоль X, отверстия вертикально

BLACK, BLUE, RED, YELLOW, WHITE, LIME, GREEN = 0, 1, 4, 14, 15, 27, 10
TAN, LTGREY, DKGREY, ORANGE, AZURE = 19, 71, 72, 191, 322
TRLBLUE, TRCLEAR = 43, 47
MAGENTA = 26

# ---- скорости (об/мин) входного вала каждой ячейки
RPM = {1: 40.0, 2: 60.0, 3: 40.0, 4: 45.0, 5: None, 6: 50.0, 7: 25.0, 8: 25.0}
# ---- найденные кодом фазы и положения (meshcheck)
PH1 = np.radians(6.5)            # 8z → 24z
PH3, SG3 = np.radians(13.1), -1  # 36z (лежит) ← 12z
PH4, SG4 = np.radians(14.1), +1  # коронная (лежит) ← 8z
RP5 = 12 * 8 / (2 * np.pi)       # шаг рейки в LDraw 8 LDU → радиус качения 12z
X05, SG5 = 4.0, -1               # рейка зубьями вверх (как в LDraw: вершина зуба y −7,5), 12z на 20 LDU выше её середины
BELT_R1, BELT_R2, BELT_TUBE = 27.5 + 2.0, 6.75 + 2.0, 2.0   # средняя линия ремня в канавке шкива и полувтулки
CAM_PIV = np.array([0.0, -10.0, 0.0])                       # ось кулачка 6575 в его координатах
BETA8 = np.radians(30)                                      # угол между валами кардана

NAMES = {1: 'Цилиндрическая', 2: 'Червячная', 3: 'Коническая', 4: 'Коронная',
         5: 'Реечная', 6: 'Ременная', 7: 'Кулачковая', 8: 'Карданная'}
KITS = {1: 'WeDo 2.0', 2: 'WeDo 2.0', 3: 'SPIKE Prime', 4: '9686', 5: 'SPIKE Prime',
        6: 'WeDo 2.0', 7: '9686', 8: '9686'}          # 9686 — «Технология и физика»


def w_in(cell, t):
    """Угол входного вала ячейки, рад; t — время ролика, с. Мотор работает с первого кадра."""
    if cell == 5:
        return 0.0
    return RPM[cell] * 2 * np.pi / 60 * (t + 0.4)


class Parts(list):
    def add(self, g, c, part, pos, rot=I, note=''):
        self.append(dict(group=g, color=c, part=part, pos=np.array(pos, float), rot=np.array(rot, float), note=note))


def spin(base, a):
    """Деталь с осью вращения по своей Z, повёрнутая на угол a вокруг неё, затем в базовую ориентацию."""
    return base @ rz(a)


# ---------------------------------------------------------------- 1. Цилиндрическая (WeDo 2.0)
def cell1(t):
    P = Parts(); a = w_in(1, t); b = -a * 8 / 24 + PH1
    for x in (-60, 60):
        P.add('frame', BLACK, '3003.dat', (x, -24, 0), I, 'кирпич 2x2')
    P.add('frame', LIME, '3702.dat', (0, -48, -10), I, 'техно-кирпич 1x8')
    for g, x, ang, gear in (('A', -20, a, '10928.dat'), ('B', 20, b, '3648b.dat')):
        R = rz(ang)
        P.add(g, LTGREY, '4519.dat', (x, -38, -25), R @ X2Z, 'ось 3')
        P.add(g, YELLOW, '32123b.dat', (x, -38, -25), R, 'полувтулка')
        P.add(g, DKGREY, gear, (x, -38, -35), R, 'шестерня ' + ('8z' if gear == '10928.dat' else '24z'))
    return P


# ---------------------------------------------------------------- 2. Червячная (WeDo 2.0)
def cell2(t):
    P = Parts(); a = w_in(2, t); b = a / 24.0            # фаза 0, знак + (meshcheck)
    P.add('frame', TRCLEAR, '6588.dat', (0, -40, 0), I, 'коробка передач 6588')
    Rw = rx(a)                                          # вращение вокруг X
    P.add('W', BLACK, '3706.dat', (0, -22, 0), Rw, 'ось 6 (червяк)')
    P.add('W', LTGREY, '4716.dat', (0, -22, 0), Rw @ Z2X, 'червяк')
    for x in (-46, 46):
        P.add('W', YELLOW, '32123b.dat', (x, -22, 0), Rw @ Z2X, 'полувтулка')
    Rg = rz(b)
    P.add('G', DKGREY, '87083.dat', (0, -62, -10), Rg @ X2Z, 'ось 4 со стопором')
    P.add('G', DKGREY, '3648b.dat', (0, -62, 0), Rg, 'шестерня 24z')
    P.add('G', YELLOW, '32123b.dat', (0, -62, -25), Rg, 'полувтулка')
    # флажок на выходном валу: техно-кирпич 1x2 с крестовым отверстием — видно, как медленно он поворачивается
    return P


# ---------------------------------------------------------------- 3. Коническая (SPIKE Prime)
def cell3(t):
    P = Parts(); a_in = w_in(3, t)                       # вход — 12z
    b = SG3 * a_in * 12 / 36                             # 36z (в поиске: угол 12z = SG3·3·b + PH3)
    a = a_in + PH3
    P.add('frame', BLACK, '40490.dat', (0, -10, 40), I, 'балка 9 (основание)')
    P.add('frame', 26, '32316.dat', (0, -70, 80), POST_Z, 'балка 5 стоит')
    Rb = FLAT @ rz(b)
    P.add('B', YELLOW, '4519.dat', (0, -33.5, 0), ry(-b) @ X2Y, 'ось 3')
    P.add('B', LTGREY, '3713.dat', (0, -30, 0), ry(-b) @ FLAT, 'втулка')
    P.add('B', BLACK, '32498.dat', (0, -50, 0), Rb, 'шестерня 36z')
    Ra = rz(a)
    P.add('A', BLACK, '3707.dat', (0, -70, 30), Ra @ X2Z, 'ось 8')
    P.add('A', BLACK, '32270.dat', (0, -70, -50), Ra, 'шестерня 12z')
    P.add('A', LTGREY, '3713.dat', (0, -70, -70), Ra, 'втулка')
    return P


# ---------------------------------------------------------------- 4. Коронная (9686)
def cell4(t):
    P = Parts(); a_in = w_in(4, t)                       # вход — 8z (ось X)
    b = SG4 * a_in * 8 / 24                              # коронная (в поиске: угол 8z = SG4·3·b + PH4)
    a = a_in + PH4
    P.add('frame', WHITE, '32316.dat', (0, -10, 0), BEAM_X, 'балка 5 (основание)')
    P.add('frame', BLUE, '3701.dat', (90, -24, 0), I, 'техно-кирпич 1x4')
    P.add('frame', WHITE, '32316.dat', (80, -74, 0), POST_X, 'балка 5 стоит')
    Rb = ry(-b)
    P.add('B', LTGREY, '4519.dat', (0, -30, 0), Rb @ X2Y, 'ось 3')
    P.add('B', YELLOW, '32123b.dat', (0, -25, 0), Rb @ FLAT, 'полувтулка')
    P.add('B', LTGREY, '3650c.dat', (0, -38, 0), FLAT @ rz(b), 'коронная 24z')
    Ra = rx(a)
    P.add('A', BLACK, '3705.dat', (55, -54, 0), Ra, 'ось 4')
    P.add('A', DKGREY, '3647.dat', (25, -54, 0), Z2X @ rz(a), 'шестерня 8z')
    P.add('A', LTGREY, '3713.dat', (102, -54, 0), Z2X @ rz(a), 'втулка')
    return P


# ---------------------------------------------------------------- 5. Реечная (SPIKE Prime)
AMP5, T5 = 70.0 / RP5, 4.75


def rack_a(t):
    return AMP5 * np.sin(2 * np.pi * (t + 0.6) / T5)


def cell5(t):
    P = Parts(); a = rack_a(t)
    sh = X05 + SG5 * a * RP5
    P.add('frame', BLACK, '32278.dat', (0, -10, 0), BEAM_X, 'балка 15 (направляющая)')
    P.add('frame', 26, '32316.dat', (0, -50, 30), POST_Z, 'балка 5 стоит')
    P.add('R', BLACK, '64781.dat', (sh, -30, 0), I, 'рейка 1x13 (зубья вверх)')
    Rp = rz(a)
    P.add('A', BLACK, '32270.dat', (0, -50, 0), Rp, 'шестерня 12z')
    P.add('A', YELLOW, '4519.dat', (0, -50, 10), Rp @ X2Z, 'ось 3')
    P.add('A', LTGREY, '3713.dat', (0, -50, -20), Rp, 'втулка')
    return P


# ---------------------------------------------------------------- 6. Ременная (WeDo 2.0)
X6_BIG, X6_SMALL, Y6, Z6 = -60.0, 40.0, -38.0, -35.0


def cell6(t):
    P = Parts(); a = w_in(6, t)                          # вход — полувтулка (быстро)
    b = a * BELT_R2 / BELT_R1                             # шкив — в ту же сторону, медленнее
    for x in (-60, 60):
        P.add('frame', BLACK, '3003.dat', (x, -24, 0), I, 'кирпич 2x2')
    P.add('frame', LIME, '3702.dat', (0, -48, -10), I, 'техно-кирпич 1x8')
    Rb = rz(b)
    P.add('B', LTGREY, '4519.dat', (X6_BIG, Y6, -25), Rb @ X2Z, 'ось 3')
    P.add('B', YELLOW, '32123b.dat', (X6_BIG, Y6, -25), Rb, 'полувтулка')
    P.add('B', TRLBLUE, '4185a.dat', (X6_BIG, Y6, Z6), Rb, 'шкив')
    P.add('B', YELLOW, '32123b.dat', (X6_BIG, Y6, -50), Rb, 'полувтулка')
    Ra = rz(a)
    P.add('A', LTGREY, '4519.dat', (X6_SMALL, Y6, -25), Ra @ X2Z, 'ось 3')
    P.add('A', YELLOW, '32123b.dat', (X6_SMALL, Y6, -25), Ra, 'полувтулка')
    P.add('A', YELLOW, '32123b.dat', (X6_SMALL, Y6, Z6), Ra, 'полувтулка — малый шкив')
    P.add('belt', YELLOW, 'BELT', (0, 0, 0), I, 'ремень 33 мм')
    return P


def belt_path(n=160):
    """Средняя линия открытого ремня: дуги и касательные, плоскость z = Z6."""
    c1, c2 = np.array([X6_BIG, Y6]), np.array([X6_SMALL, Y6])
    d = np.linalg.norm(c2 - c1); g = np.arcsin((BELT_R1 - BELT_R2) / d)
    pts = []
    # верхняя и нижняя касательные; углы точек касания от оси c1→c2
    a1 = np.pi / 2 + g                                      # на большом шкиве: дуга > 180°
    for th in np.linspace(a1, 2 * np.pi - a1, n // 2):
        pts.append(c1 + BELT_R1 * np.array([-np.cos(th), np.sin(th)]) * np.array([1, 1]))
    for th in np.linspace(-(np.pi / 2 - g), np.pi / 2 - g, n // 2):
        pts.append(c2 + BELT_R2 * np.array([np.cos(th), np.sin(th)]))
    P = np.array(pts)
    return np.c_[P, np.full(len(P), Z6)], BELT_TUBE


# ---------------------------------------------------------------- 7. Кулачковая (9686)
CAM_C = np.array([0.0, -50.0, 0.0])
_CAMV = None


def cam_top(phi):
    """Верхняя точка кулачка под толкателем (x≈0) при повороте phi вокруг его оси."""
    global _CAMV
    if _CAMV is None:
        import meshcheck as MC
        _CAMV = MC.verts('6575a.dat') - CAM_PIV
    Q = _CAMV @ rz(phi).T
    m = np.abs(Q[:, 0]) < 4.5
    return CAM_C[1] + Q[m, 1].min()


def cell7(t):
    P = Parts(); a = w_in(7, t)
    Rc = rz(a)
    P.add('frame', WHITE, '32316.dat', (0, -50, 24), POST_Z, 'балка 5 стоит')
    P.add('frame', BLUE, '3709b.dat', (0, -107, 0), I, 'техно-пластина 2x4 (направляющая) на балке')
    P.add('C', LTGREY, '4519.dat', (0, -50, 15), Rc @ X2Z, 'ось 3')
    P.add('C', YELLOW, '32123b.dat', (0, -50, 10), Rc, 'полувтулка')
    P.add('C', DKGREY, '6575a.dat', CAM_C + Rc @ (-CAM_PIV), Rc, 'кулачок')
    yt = cam_top(a)
    P.add('F', LTGREY, '4519.dat', (0, yt - 29.5, 0), X2Y, 'ось 3 — толкатель')
    P.add('F', WHITE, '3941.dat', (0, yt - 59 + 14 - 24, 0), I, 'круглый кирпич 2x2')
    return P


# ---------------------------------------------------------------- 8. Карданная (9686)
J8 = np.array([0.0, -50.0, 0.0])


def kardan(theta):
    """Ориентации: входная вилка, крестовина, выходная вилка. Вилка: ось вала — своя +Z, пальцы — своя X."""
    a = np.array([-1.0, 0, 0])                                    # вход: от шарнира к −X
    bdir = np.array([np.cos(BETA8), 0, -np.sin(BETA8)])          # выход: к +X и к зрителю
    # входная вилка: Z → a, затем поворот theta вокруг a
    B1 = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)     # Z→−X, X→+Z
    R1 = rot_axis(a, theta) @ B1
    u1 = R1 @ np.array([1.0, 0, 0])                              # пальцы входной вилки
    u2 = np.cross(bdir, u1); u2 /= np.linalg.norm(u2)            # пальцы выходной ⊥ u1 и ⊥ валу
    z2 = bdir; x2 = u2; y2 = np.cross(z2, x2)
    R2 = np.c_[x2, y2, z2]
    n = np.cross(u1, u2); n /= np.linalg.norm(n)
    RX = np.c_[u1, u2, n]                                        # крестовина: оси X, Y — пальцы
    return R1, RX, R2, a, bdir


def out_angle(theta):
    """Угол выходного вала (для счётчика/проверки неравномерности)."""
    R1, RX, R2, a, b = kardan(theta)
    ref = np.cross(b, np.array([0, 1.0, 0])); ref /= np.linalg.norm(ref)
    x2 = R2[:, 0]
    return np.arctan2(np.dot(np.cross(ref, x2), b), np.dot(ref, x2))


def cell8(t):
    P = Parts(); th = w_in(8, t)
    R1, RX, R2, a, b = kardan(th)
    P.add('frame', WHITE, '32523.dat', (-65, -30, 0), POST_X, 'балка 3 стоит (вход)')
    Rpost = rot_axis([0, 1, 0], BETA8) @ POST_X
    P.add('frame', WHITE, '32523.dat', J8 + 65 * b + np.array([0, 20.0, 0]), Rpost, 'балка 3 стоит (выход)')
    P.add('A', LTGREY, '62520.dat', J8, R1, 'вилка кардана (вход)')
    P.add('X', LTGREY, '62519.dat', J8, RX, 'крестовина')
    P.add('O', LTGREY, '62520.dat', J8, R2, 'вилка кардана (выход)')
    P.add('A', BLACK, '3705.dat', J8 + a * 55, R1 @ X2Z, 'ось 4 (вход)')
    P.add('O', BLACK, '3705.dat', J8 + b * 55, R2 @ X2Z, 'ось 4 (выход)')
    P.add('A', WHITE, '32064a.dat', J8 + a * 90 - R1 @ np.array([0, 10.0, 0]), R1, 'флажок 1x2 (вход)')
    P.add('O', WHITE, '32064a.dat', J8 + b * 90 - R2 @ np.array([0, 10.0, 0]), R2, 'флажок 1x2 (выход)')
    return P


BUILD = {1: cell1, 2: cell2, 3: cell3, 4: cell4, 5: cell5, 6: cell6, 7: cell7, 8: cell8}


def build(cell, t):
    return BUILD[cell](t)
