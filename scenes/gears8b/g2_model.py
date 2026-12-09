"""«Ещё 8 механизмов из вашего набора. Часть 2» — восемь узлов LEGO Education (модели LEGObot).
LDraw: LDU (1 шип = 20), Y вниз, к зрителю −Z, стол y = 0. Каждая ячейка — отдельная маленькая сцена со своей камерой.
Детали только из наборов (проверено по составу 45300, 45678, 9686 в lego-oracle).

 1 Дифференциал         9686        корпус 62821 (венец 28z), внутри три конические 12z (6589); ведущая 12z на поперечном валу
 2 Мальтийский крест    SPIKE Prime модель рилса geneva (мотор, кривошип 1x7, крест из балок 1x11): 1 оборот = 1/4 креста
 3 Кривошипно-ползунный WeDo 2.0    модель рилса pila (мотор → 8z → 24z → шкив-кривошип → шатун → каретка)
 4 Храповой             WeDo 2.0    модель рилса hrapovik (шестерня 24z, собачка 32013 на оси, барабан), без груза
 5 Подвижный блок       9686        П-рама из техно-кирпичей, неподвижный и подвижный шкивы 4185, груз 73090b, барабан 32012
 6 Кривошипно-коромысловый SPIKE Prime «нефтекачалка» на стенке 11x19: мотор за стенкой, кривошип 60483, шатун 1x7, балансир 1x11
 7 Фрикционная          WeDo 2.0    шкив с шиной 2815 крутит колесо с шиной 56891 — только трением
 8 Спарник              9686        два колеса 56145+44309, кривошипы 33299, тяга 1x7 — как у паровоза
"""
import os, sys, importlib.util
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def rx(a):
    c, s = np.cos(a), np.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def ry(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rz(a):
    c, s = np.cos(a), np.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def cols(cx, cy, cz):
    """Матрица по образам локальных осей X, Y, Z."""
    return np.column_stack([cx, cy, cz]).astype(float)


I = np.eye(3)
X2Z = ry(-np.pi / 2)                          # ось детали X → Z (оси, штифты вдоль взгляда)
BEAM_XZH = cols((0, 1, 0), (0, 0, 1), (1, 0, 0))   # балка: длина → X, отверстия → Z (стоит «на ребре» в плоскости XY)
BRICK_Z = ry(np.pi / 2)                       # кирпич длиной вдоль Z (отверстия вдоль X)

BLACK, BLUE, RED, YELLOW, WHITE, LIME, GREEN = 0, 1, 4, 14, 15, 27, 10
TAN, LTGREY, DKGREY, ORANGE, AZURE, MAGENTA = 19, 71, 72, 191, 322, 26
TRLBLUE, TRCLEAR = 43, 47

ORDER = ['diff', 'maltese', 'slider', 'ratchet', 'block', 'pump', 'friction', 'loco']
NAMES = {'diff': 'Дифференциал', 'maltese': 'Мальтийский крест', 'slider': 'Кривошипно-ползунный',
         'ratchet': 'Храповой', 'block': 'Подвижный блок', 'pump': 'Кривошипно-коромысловый',
         'friction': 'Фрикционная', 'loco': 'Спарник'}
SHORT = {'slider': 'Кривошипно-\nползунный', 'pump': 'Кривошипно-\nкоромысловый'}
KITS = {'diff': '9686', 'maltese': 'SPIKE Prime', 'slider': 'WeDo 2.0', 'ratchet': 'WeDo 2.0', 'block': '9686',
        'pump': 'SPIKE Prime', 'friction': 'WeDo 2.0', 'loco': '9686'}
WHAT = {'diff': 'Колёса крутятся с разной скоростью', 'maltese': 'Вращение → рывки по ¼ оборота',
        'slider': 'Вращение → движение туда-обратно', 'ratchet': 'Крутится только в одну сторону',
        'block': 'Груз поднимать в 2 раза легче', 'pump': 'Вращение → качание',
        'friction': 'Передача без зубьев — трением', 'loco': 'Два колеса крутятся синхронно'}
WHERE = {'diff': 'Ведущий мост автомобиля', 'maltese': 'Кинопроектор: кадр — стоп — кадр',
         'slider': 'Двигатель, лобзик', 'ratchet': 'Ключ-трещотка, рулетка', 'block': 'Подъёмный кран',
         'pump': 'Нефтекачалка, дворники', 'friction': 'Подача бумаги в принтере', 'loco': 'Колёса паровоза'}


def cell_key(c):
    return ORDER[c - 1] if isinstance(c, int) else c


class Parts(list):
    def add(self, g, c, part, pos, rot=I, note=''):
        self.append(dict(group=g, color=c, part=part, pos=np.array(pos, float), rot=np.array(rot, float), note=note))

    def rope(self, g, a, b, r=1.6, c=BLACK, note='нить'):
        self.append(dict(group=g, color=c, part='ROPE', pos=np.array(a, float), rot=I, a=np.array(a, float),
                         b=np.array(b, float), r=r, note=note))


def shifted(P, d):
    d = np.asarray(d, float)
    out = Parts()
    for p in P:
        q = dict(p); q['pos'] = p['pos'] + d
        if p['part'] == 'ROPE':
            q['a'] = p['a'] + d; q['b'] = p['b'] + d
        out.append(q)
    return out


def _load(name, rel):
    path = os.path.join(HERE, rel)
    pass
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m); return m


GEN = _load('geneva_model', '../geneva/geneva_model.py')
HR = _load('hrap_model', '../hrapovik/hrap_model.py')
PILA = _load('pila_model', '../pila/pila_model.py')


def as_parts(lst):
    P = Parts()
    for p in lst:
        P.append(dict(p, pos=np.array(p['pos'], float), rot=np.array(p['rot'], float)))
    return P


# ---------------------------------------------------------------- 2. Мальтийский крест (SPIKE Prime) — geneva
def maltese(t):
    theta = 360.0 * 0.5 * (t - 0.106)                    # 30 об/мин; крест шагает в 0,4 + 2k с (в соло №2 — на 4,4 с)
    return shifted(as_parts(GEN.build(theta)), (0, -50, 0))


# ---------------------------------------------------------------- 3. Кривошипно-ползунный (WeDo 2.0) — pila
def slider(t):
    theta = 90.0 + 360.0 * 0.5 * t                       # кривошип 30 об/мин
    return shifted(as_parts(PILA.build(theta)), (0, -16, 0))


# ---------------------------------------------------------------- 4. Храповой (WeDo 2.0) — hrapovik без груза
TOOTH = HR.TAB['tooth']                                 # 15° на зуб
LIFT_PER = np.array(HR.TAB['lift_period'])
REL_T = np.array([x[0] for x in HR.TAB['release']]); REL_P = np.array([x[1] for x in HR.TAB['release']])
G_LIFT0 = -345.0                                        # таблица отпускания посчитана от g = −345 (кратно зубу)
RAT_CYCLE = 2.2                                         # с: крутим вперёд 3 зуба, отпускаем — откат до упора, пауза
RAT_FWD = (0.0, 1.3)
RAT_BACK = (1.45, 1.75)


def ratchet_state(t):
    k = np.floor(t / RAT_CYCLE); u = t - k * RAT_CYCLE
    lock = HR.TAB['g_lock'] - G_LIFT0                   # откат после «отпустили» (+12,8°)
    base = -45.0 * k + lock * (k > 0)                    # где стоит шестерня в начале цикла (после отката)
    g0 = -45.0 * k                                       # цель: на 3 зуба дальше
    if u < RAT_FWD[1]:
        s = np.clip(u / RAT_FWD[1], 0, 1); s = s * s * (3 - 2 * s)
        start = base
        g = start + (g0 - 45.0 - start) * s
        p = float(np.interp((-g) % TOOTH, np.arange(len(LIFT_PER)), LIFT_PER))
        return g, p
    gtop = g0 - 45.0
    if u < RAT_BACK[0]:
        return gtop, float(np.interp((-gtop) % TOOTH, np.arange(len(LIFT_PER)), LIFT_PER))
    s = np.clip((u - RAT_BACK[0]) / (RAT_BACK[1] - RAT_BACK[0]), 0, 1) ** 2
    g = gtop + lock * s
    p = float(np.interp(g - gtop + G_LIFT0, REL_T, REL_P))
    return g, p


HR_FRAME_PLATES_X = 0.0                                 # пластины 2x16 под стенками — по центру модели


def ratchet(t):
    g, p = ratchet_state(t)
    P = Parts()
    for q in HR.build(g, p, 0.0):
        if q['group'] == 'load':
            continue
        q = dict(q)
        if q['part'] == '4282.dat':
            q['pos'] = np.array([HR_FRAME_PLATES_X, q['pos'][1], q['pos'][2]])
        P.append(q)
    return shifted(P, (0, -8, 0))


# ---------------------------------------------------------------- 7. Фрикционная (WeDo 2.0)
FR_A = np.array([-40.0, -70.0])        # ведущий: шкив 4185 + шина 2815 (R 38)
FR_B = np.array([40.0, -94.0])         # ведомое: колесо 55982 + шина-баллон 56891 (R 46); межосевое 83,5 < 84 — шины прижаты
FR_RA, FR_RB = 38.0, 46.0


def friction(t):
    P = Parts(); a = 2 * np.pi * 40 / 60 * (t + 0.3); b = -a * FR_RA / FR_RB
    P.add('frame', BLACK, '4282.dat', (0, -8, 0), I, 'пластина 2x16')
    for y, part in ((-32, '3703.dat'), (-56, '3703.dat'), (-80, '3895.dat'), (-104, '3895.dat')):
        P.add('frame', LIME, part, (0, y, 10), I, 'стенка: техно-кирпич')
    Ra = rz(a)
    P.add('A', DKGREY, '87083.dat', (FR_A[0], FR_A[1], -20), Ra @ X2Z, 'ось 4 со стопором')
    P.add('A', YELLOW, '32123b.dat', (FR_A[0], FR_A[1], -5), Ra, 'полувтулка')
    P.add('A', TRLBLUE, '4185a.dat', (FR_A[0], FR_A[1], -40), Ra, 'шкив')
    P.add('A', BLACK, '2815.dat', (FR_A[0], FR_A[1], -40), Ra, 'шина шкива')
    P.add('A', YELLOW, '32123b.dat', (FR_A[0], FR_A[1], -52), Ra, 'полувтулка')
    Rb = rz(b)
    P.add('B', DKGREY, '87083.dat', (FR_B[0], FR_B[1], -20), Rb @ X2Z, 'ось 4 со стопором')
    P.add('B', YELLOW, '32123b.dat', (FR_B[0], FR_B[1], -5), Rb, 'полувтулка')
    P.add('B', WHITE, '55982.dat', (FR_B[0], FR_B[1], -35), Rb, 'колесо 18 мм')
    P.add('B', BLACK, '56891.dat', (FR_B[0], FR_B[1], -35), Rb, 'шина-баллон')
    return P


# ---------------------------------------------------------------- 8. Спарник (9686)
LO_X, LO_Y, LO_R = 60.0, -70.0, 40.0


def loco(t):
    P = Parts(); th = 2 * np.pi * 35 / 60 * (t + 0.2)
    for x in (-80, 80):
        P.add('frame', BLUE, '3738.dat', (x, -8, 0), I, 'техно-пластина 2x8')
    for y in (-32, -56, -80):
        P.add('frame', BLUE, '3895.dat', (0, y, 10), I, 'стенка: техно-кирпич 1x12')
    u = np.array([np.cos(th), -np.sin(th), 0.0])         # направление на палец кривошипа
    zc = np.array([0, 0, -1.0])
    Rc = cols(np.cross(zc, u), zc, u)                    # кривошип 33299: лок. Z → к пальцу, лок. Y (палец) → к зрителю
    for k, x in enumerate((-LO_X, LO_X)):
        c = np.array([x, LO_Y, 0.0]); g = f'W{k}'
        Rw = rz(-th)
        P.add(g, LTGREY, '32073.dat', (x, LO_Y, -30), Rw @ X2Z, 'ось 5')
        P.add(g, YELLOW, '32123b.dat', (x, LO_Y, -5), Rw, 'полувтулка')
        P.add(g, LTGREY, '56145.dat', (x, LO_Y, -40), Rw, 'колесо 30x20')
        P.add(g, BLACK, '44309.dat', (x, LO_Y, -40), Rw, 'шина 43x22')
        P.add(g, LTGREY, '33299a.dat', (x, LO_Y, -80), Rc, 'кривошип 3x0.5')
    pin = np.array([LO_R * np.cos(th), -LO_R * np.sin(th), 0.0])
    P.add('rod', WHITE, '32524.dat', (pin[0], LO_Y + pin[1], -90), BEAM_XZH, 'тяга 1x7 (спарник)')
    return P


# ---------------------------------------------------------------- 6. Кривошипно-коромысловый (SPIKE Prime) — «нефтекачалка»
PU_O2 = np.array([80.0, -50.0])          # ось мотора (кривошипа)
PU_O4 = np.array([0.0, -170.0])          # ось балансира
PU_A, PU_B, PU_C = 20.0, 120.0, 80.0     # кривошип, шатун 1x7, плечо балансира


def pump_kin(th):
    P = PU_O2 + PU_A * np.array([np.cos(th), -np.sin(th)])
    d = P - PU_O4; L = np.linalg.norm(d)
    a = np.arccos(np.clip((PU_C ** 2 + L ** 2 - PU_B ** 2) / (2 * PU_C * L), -1, 1))
    base = np.arctan2(d[1], d[0])
    J = PU_O4 + PU_C * np.array([np.cos(base + a), np.sin(base + a)])    # ветка «балансир вправо»
    if J[0] < PU_O4[0]:
        J = PU_O4 + PU_C * np.array([np.cos(base - a), np.sin(base - a)])
    return P, J


def beam_between(a, b, z):
    """Балка с отверстиями вдоль Z, центр между точками a и b (в плоскости XY), длина вдоль a→b."""
    u = np.array([b[0] - a[0], b[1] - a[1], 0.0]); u /= np.linalg.norm(u)
    R = cols(np.cross((0, 0, 1.0), u), (0, 0, 1.0), u)
    c = (np.array(a[:2]) + np.array(b[:2])) / 2
    return np.array([c[0], c[1], z]), R


def pump(t):
    P = Parts(); th = 2 * np.pi * 30 / 60 * (t + 0.5)
    # стенд (как в рилсе «Две двери»): стенка и задняя плита 11x19, стойки
    R_W = cols((0, 1, 0), (0, 0, 1), (1, 0, 0))
    P.add('frame', YELLOW, '39369.dat', (0, -110, 60), R_W, 'стенка 11x19')
    P.add('frame', YELLOW, '39369.dat', (0, -110, 160), R_W, 'задняя плита 11x19')
    R_PZ = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)
    for x in (-160, 160):
        P.add('frame', BLACK, '3707.dat', (x, -30, 110), R_PZ, 'стойка: ось 8')
        P.add('frame', LTGREY, '3713.dat', (x, -30, 40), I, 'стойка: втулка')
        P.add('frame', LTGREY, '3713.dat', (x, -30, 180), I, 'стойка: втулка')
        P.add('frame', WHITE, '59443.dat', (x, -30, 90), I, 'стойка: соединитель 2L')
        P.add('frame', WHITE, '59443.dat', (x, -30, 130), I, 'стойка: соединитель 2L')
    # мотор за стенкой, корпус влево, ротор к стенке
    R_M = cols((0, -1, 0), (0, 0, 1), (-1, 0, 0))
    mo = np.array([PU_O2[0], PU_O2[1], 120.0])
    P.add('frame', WHITE, 'u9364c01.dat', mo, R_M, 'мотор: корпус')
    for off in ((0, -20, 30), (0, 20, 30), (-140, 0, 30)):
        P.add('frame', BLACK, '2780.dat', mo + np.array(off), R_PZ, 'штифт мотор-плита')
    Rr = rz(-th)
    P.add('crank', AZURE, 'u9363.dat', (PU_O2[0], PU_O2[1], 70), Rr @ R_M, 'мотор: ротор')
    P.add('crank', BLACK, '3705.dat', (PU_O2[0], PU_O2[1], 70), Rr @ R_PZ, 'ось 4')
    Pp, J = pump_kin(th)
    _, Rc = beam_between(PU_O2, Pp, 40)                # 60483: крестовое отверстие в начале координат, круглое — +20 по лок. Z
    P.add('crank', AZURE, '60483.dat', (PU_O2[0], PU_O2[1], 40), Rc, 'кривошип 1x2 (ось + штифт)')
    P.add('crank', BLACK, '2780.dat', (Pp[0], Pp[1], 30), R_PZ, 'штифт кривошип-шатун')
    pos, Rk = beam_between(Pp, J, 20)
    P.add('rod', BLACK, '32524.dat', pos, Rk, 'шатун 1x7')
    phi = np.arctan2(J[1] - PU_O4[1], J[0] - PU_O4[0])
    u = np.array([np.cos(phi), np.sin(phi)])
    head = PU_O4 - 120 * u
    pos, Rb = beam_between(head, J, 40)
    P.add('beam', MAGENTA, '32525.dat', pos, Rb, 'балансир 1x11')
    P.add('beam', BLACK, '2780.dat', (J[0], J[1], 30), R_PZ, 'штифт шатун-балансир')
    P.add('frame', TAN, '3749.dat', (PU_O4[0], PU_O4[1], 50), R_PZ, 'ось балансира (штифт-ось)')
    # штанга насоса висит отвесно с «головы»
    P.add('beam', BLACK, '2780.dat', (head[0], head[1], 30), R_PZ, 'штифт головы')
    P.add('rodp', BLACK, '32005.dat', (head[0], head[1], 20), cols((-1, 0, 0), (0, 0, 1), (0, 1, 0)), 'штанга 1x6')
    return P


# ---------------------------------------------------------------- 5. Подвижный блок (9686)
BL_Z = -70.0                               # плоскость нити
BL_BAR_Y = -176.0                          # верхняя перекладина 1x16 (отверстия y = -166)
BL_F = np.array([60.0, -166.0])            # неподвижный шкив
BL_ANCH = np.array([-20.0, -159.0])        # нить привязана к штифту-оси в перекладине (низ штифта)
BL_D = np.array([100.0, -70.0])            # барабан 32012 в стойке (3-й ряд — ручка не задевает стол)
RG = 29.0                                  # радиус по канавке шкива 4185 (27,5) + нить
RD = 14.5                                  # радиус намотки барабана + нить
BL_Y0 = -62.0                              # ось подвижного шкива, когда груз стоит на столе
BL_LIFT = 46.0                             # наибольший подъём груза


def block_state(t):
    """Подъём груза s (LDU) и угол барабана. Плавно вверх и вниз, цикл 6 с; нити наматывается 2s."""
    T = 6.0; u = ((t + 3.0) % T) / T                       # в соло №5 (9,6–11 с) груз как раз поднимается
    s = BL_LIFT * (0.5 - 0.5 * np.cos(2 * np.pi * u))
    return s, 2 * s / RD


def tangents(c1, r1, c2, r2):
    """Все общие касательные (точка = окружность радиуса 0): список (p1, p2)."""
    c1, c2 = np.asarray(c1, float), np.asarray(c2, float)
    d = c2 - c1; L = np.linalg.norm(d); e = d / L; n = np.array([-e[1], e[0]])
    out = []
    for d1 in (r1, -r1) if r1 else (0.0,):
        for d2 in (r2, -r2) if r2 else (0.0,):
            k = (d2 - d1) / L
            if abs(k) > 1: continue
            for sg in (1, -1):
                nn = k * e + sg * np.sqrt(1 - k * k) * n
                out.append((c1 - d1 * nn, c2 - d2 * nn))
    return out


def pick(cands, f):
    best = [c for c in cands if f(*c)]
    if not best:
        raise ValueError('нет касательной')
    return best[0]


def cross2(a, b):
    return a[0] * b[1] - a[1] * b[0]


def opposite(c1, c2):
    """Касательная, при которой окружности по разные стороны от отрезка (нить переходит с «низа» одной на «верх» другой)."""
    return lambda p, q: cross2(q - p, c1 - p) * cross2(q - p, c2 - q) < 0


def block_x(ym):
    """Подвижный шкив висит так, чтобы нити слева и справа шли под равными углами (равное натяжение)."""
    lo, hi = -10.0, 30.0
    for _ in range(40):
        x = (lo + hi) / 2; c = np.array([x, ym])
        pa = pick(tangents(BL_ANCH, 0, c, RG), lambda p, q: q[0] < x)[1]
        pm, pf1 = pick(tangents(c, RG, BL_F, RG), lambda p, q: opposite(c, BL_F)(p, q) and p[0] > c[0] and q[0] < BL_F[0])
        dl = pa - BL_ANCH; dr = pf1 - pm
        f = dr[0] / np.linalg.norm(dr) - dl[0] / np.linalg.norm(dl)   # синусы наклонов: равны при равновесии
        if f > 0: lo = x
        else: hi = x
    return x


def arc(P, c, r, a0, a1, n, z):
    A = np.linspace(a0, a1, n + 1)
    for k in range(n):
        p0 = c + r * np.array([np.cos(A[k]), np.sin(A[k])]); p1 = c + r * np.array([np.cos(A[k + 1]), np.sin(A[k + 1])])
        P.rope('rope', (p0[0], p0[1], z), (p1[0], p1[1], z))


def ang(c, p):
    return np.arctan2(p[1] - c[1], p[0] - c[0])


def block(t):
    P = Parts(); s, a_d = block_state(t)
    for x in (-100, 100):
        P.add('frame', BLUE, '32001.dat', (x, -8, -40), I, 'техно-пластина 2x6')
    rows = ['3701.dat', '3894.dat', '3701.dat', '3894.dat', '3701.dat', '3894.dat']
    for k, part in enumerate(rows):
        for x in (-100, 100):
            P.add('frame', BLUE, part, (x, -32 - 24 * k, -40), I, 'стойка: техно-кирпич')
    P.add('frame', BLUE, '3703.dat', (0, BL_BAR_Y, -40), I, 'перекладина 1x16')
    P.add('frame', TAN, '3749.dat', (BL_ANCH[0], -166, -50), X2Z, 'штифт-ось: узел нити')
    ym = BL_Y0 - s; xm = block_x(ym); C = np.array([xm, ym]); z = BL_Z
    Rf = rz(2 * s / RG)                                   # верх шкива идёт вправо (к барабану) — по часовой
    P.add('F', BLACK, '3705.dat', (BL_F[0], BL_F[1], -60), Rf @ X2Z, 'ось 4')
    P.add('F', LTGREY, '4185a.dat', (BL_F[0], BL_F[1], z), Rf, 'неподвижный шкив')
    P.add('F', YELLOW, '32123b.dat', (BL_F[0], BL_F[1], -82), Rf, 'полувтулка')
    Rm = rz(-s / RG)                                      # подвижный шкив катится вверх по левой нити — против часовой
    P.add('M', BLACK, '3705.dat', (xm, ym, -60), Rm @ X2Z, 'ось 4')
    P.add('M', LTGREY, '4185a.dat', (xm, ym, z), Rm, 'подвижный шкив')
    P.add('M', YELLOW, '32123b.dat', (xm, ym, -82), Rm, 'полувтулка')
    P.add('M', BLUE, '3700.dat', (xm, ym - 10, -40), I, 'техно-кирпич 1x2')
    P.add('M', BLACK, '73090b.dat', (xm, ym + 14, 10), BRICK_Z, 'груз 2x6x2')
    Rd = rz(-a_d)                                         # барабан наматывает нить левым боком вниз
    P.add('D', BLACK, '3706.dat', (BL_D[0], BL_D[1], -50), Rd @ X2Z, 'ось 6')
    P.add('D', DKGREY, '32012.dat', (BL_D[0], BL_D[1], z), Rd @ ry(np.pi / 2), 'барабан')
    P.add('D', LTGREY, '33299a.dat', (BL_D[0], BL_D[1], -100), Rd @ cols((1, 0, 0), (0, 0, -1), (0, 1, 0)), 'ручка-кривошип')
    # нить: узел → подвижный шкив (снизу) → неподвижный шкив (сверху) → барабан
    pa = pick(tangents(BL_ANCH, 0, C, RG), lambda p, q: q[0] < xm)[1]
    pm, pf1 = pick(tangents(C, RG, BL_F, RG), lambda p, q: opposite(C, BL_F)(p, q) and p[0] > C[0] and q[0] < BL_F[0])
    pf2, pdr = pick(tangents(BL_F, RG, BL_D, RD), lambda p, q: opposite(BL_F, BL_D)(p, q) and p[0] > BL_F[0])
    P.rope('rope', (BL_ANCH[0], BL_ANCH[1], z), (pa[0], pa[1], z))
    a0, a1 = ang(C, pa), ang(C, pm)                       # снизу: углы около +pi/2 (y вниз)
    if a1 > a0: a1 -= 2 * np.pi
    arc(P, C, RG, a0, a1, 10, z)
    P.rope('rope', (pm[0], pm[1], z), (pf1[0], pf1[1], z))
    b0, b1 = ang(BL_F, pf1), ang(BL_F, pf2)               # сверху: углы около -pi/2
    if b1 < b0: b1 += 2 * np.pi
    arc(P, BL_F, RG, b0, b1, 10, z)
    P.rope('rope', (pf2[0], pf2[1], z), (pdr[0], pdr[1], z))
    return P


# ---------------------------------------------------------------- 1. Дифференциал (9686)
# Положения и фазы найдены перебором с проверкой пересечения поверхностей (BVH по треугольникам LDraw):
#   ведущая 12z (6589) — на 7 LDU от центра корпуса вдоль его оси, на 38,5 перед осью, фаза 10,5°; венец 28z: c = a·12/28;
#   внутри: полуосевые 12z на ±18 по оси корпуса, сателлит 12z на кронштейне корпуса (−Y) на 18 от оси, фаза 12°.
DF_Y = -70.0                       # высота осей (верхний ряд отверстий: пластина + 3 кирпича)
DF_XH = -7.0                       # центр корпуса (ведущая шестерня — на x = 0, по сетке шипов)
DF_ZIN, DF_OFF = -38.5, np.radians(10.5)
DF_ZS, DF_YS, DF_PS = 18.0, 18.0, np.radians(12.0)
DF_RPM = 60.0                      # ведущий вал
DF_T = 6.0                         # период «прямо → поворот (левое колесо стоит) → прямо»
_DF_TT = np.linspace(-1.0, 40.0, 41 * 240 + 1)


def _df_k(t):
    return 0.5 - 0.5 * np.cos(2 * np.pi * np.clip(t, 0, None) / DF_T)


_DF_D = np.concatenate([[0], np.cumsum(_df_k(_DF_TT[:-1]) * np.diff(_DF_TT))])   # ∫k dt


def diff_state(t):
    """a — ведущий вал, c — корпус, d — поворот полуосей относительно корпуса (правая +d, левая −d)."""
    w = 2 * np.pi * DF_RPM / 60
    a = w * (t + 0.35); wc = w * 12 / 28
    c = wc * (t + 0.35)
    d = wc * (np.interp(t, _DF_TT, _DF_D) - np.interp(-0.35, _DF_TT, _DF_D))
    return a, c, d


def diff(t):
    P = Parts(); a, c, d = diff_state(t)
    # основание: три техно-пластины вдоль X
    P.add('frame', BLUE, '3738.dat', (0, -8, -60), I, 'техно-пластина 2x8')
    P.add('frame', BLUE, '32001.dat', (0, -8, -20), I, 'техно-пластина 2x6')
    P.add('frame', BLUE, '32001.dat', (0, -8, 20), I, 'техно-пластина 2x6')
    # опоры полуосей: кирпичи длиной вдоль Z (отверстия вдоль X), ось — в верхнем ряду
    for x in (-70, 50):
        P.add('frame', BLUE, '3894.dat', (x, -32, 0), BRICK_Z, 'опора: техно-кирпич 1x6')
        P.add('frame', BLUE, '3701.dat', (x, -56, 0), BRICK_Z, 'опора: техно-кирпич 1x4')
        P.add('frame', BLUE, '3701.dat', (x, -80, 0), BRICK_Z, 'опора: техно-кирпич 1x4 (ось)')
    # опора ведущего вала: стопка техно-кирпичей 1x2 (отверстие вдоль Z)
    for y in (-32, -56, -80):
        P.add('frame', BLUE, '3700.dat', (0, y, -70), I, 'опора вала: техно-кирпич 1x2')
    # ведущий вал: шестерня 12z, ось 4, штурвал-шкив
    Ra = rz(DF_OFF + a)
    P.add('in', LTGREY, '3705.dat', (0, DF_Y, -70), Ra @ X2Z, 'ось 4 (ведущий вал)')
    P.add('in', TAN, '6589.dat', (0, DF_Y, DF_ZIN), Ra, 'ведущая коническая 12z')
    P.add('in', LTGREY, '4185a.dat', (0, DF_Y, -97), Ra, 'шкив-штурвал')
    # корпус дифференциала: лок. Z → X, вращение вокруг X
    C0 = np.array([DF_XH, DF_Y, 0.0])
    Rh = rx(c) @ ry(np.pi / 2)
    P.add('case', DKGREY, '62821.dat', C0, Rh, 'дифференциал 28z')
    # внутренние конические (в системе корпуса), вращаются вместе с корпусом
    def inner(Rl, tl, g, note):
        P.add(g, TAN, '6589.dat', C0 + Rh @ np.array(tl, float), Rh @ Rl, note)
    inner(rx(np.pi) @ rz(-d), (0, 0, DF_ZS), 'R', 'полуосевая 12z (правая)')
    inner(rz(-d), (0, 0, -DF_ZS), 'L', 'полуосевая 12z (левая)')
    inner(rx(-np.pi / 2) @ rz(DF_PS + d), (0, -DF_YS, 0), 'S', 'сателлит 12z')
    # полуоси и колёса: правая c + d, левая c − d (вокруг X)
    for side, sg, xa, xw in (('R', 1, DF_XH + 8 + 60, 100.0), ('L', -1, DF_XH - 8 - 60, -120.0)):
        ang = c + sg * d
        Rw = rx(ang) @ ry(np.pi / 2)
        P.add(side, BLACK, '3706.dat', (xa, DF_Y, 0), rx(ang), 'полуось: ось 6')
        P.add(side, YELLOW, '32123b.dat', ((35 if sg > 0 else -55), DF_Y, 0), Rw, 'полувтулка')
        P.add(side, LTGREY, '56145.dat', (xw, DF_Y, 0), Rw, 'колесо 30x20')
        P.add(side, BLACK, '44309.dat', (xw, DF_Y, 0), Rw, 'шина 43x22')
    return P


BUILD = {'diff': diff, 'maltese': maltese, 'slider': slider, 'ratchet': ratchet, 'block': block,
         'pump': pump, 'friction': friction, 'loco': loco}
BELT = False


def build(cell, t):
    P = BUILD[cell_key(cell)](t)
    for p in P:
        if np.linalg.det(p['rot']) < 0.99:
            raise ValueError(f"зеркальная матрица у детали {p['note']} ({p['part']})")
    return P


def write_ldr(P, path, title='cell'):
    lines = [f'0 {title}']
    for p in P:
        if p['part'] == 'ROPE':
            continue
        v = list(p['pos']) + list(np.asarray(p['rot']).reshape(-1))
        lines.append(f'1 {p["color"]} ' + ' '.join(f'{x:.4f}' for x in v) + f' {p["part"]}')
    open(path, 'w').write('\n'.join(lines) + '\n')


def belt_path(n=160):
    raise RuntimeError('в части 2 ремней нет')
