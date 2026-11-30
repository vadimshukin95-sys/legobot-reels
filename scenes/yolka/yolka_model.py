"""Новогодняя ёлка-карусель со Снегурочкой — геометрия модели WeDo 2.0 (45300).
Копия models/yolka/model.py из legobot-wedo-pipeline (бесплатный урок legobot.ru/free) для рилса.
LDraw: LDU, Y вниз. Вперёд = -Z, вправо = +X. Основание: верх y=0.

Механизм:
  мотор (вал вперёд) → ось 7 → червяк → шестерня 24z на вертикальной оси ёлки (поворотный круг 4x4).
  Ёлка делает 1 оборот за 24 оборота мотора и стоит на месте, когда мотор выключен (червяк держит).
  На переднем конце той же оси — шкив-кривошип. Через тягу (балка 1x7) он качает руку Снегурочки:
  кривошипно-коромысловый механизм. Ёлка медленно кружится, а Снегурочка машет рукой.
"""
import numpy as np


def rot_y(deg):
    r = np.radians(deg); c, s = np.cos(r), np.sin(r)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(deg):
    r = np.radians(deg); c, s = np.cos(r), np.sin(r)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def rot_z(deg):
    r = np.radians(deg); c, s = np.cos(r), np.sin(r)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])

I = np.eye(3)
RY90 = rot_y(90)          # лок. X -> -Z, лок. Z -> +X
AXZ = rot_y(-90)          # лок. X -> +Z, лок. Z -> -X
AXY = rot_x(90)           # лок. Z -> вертикаль, лок. Y -> +Z
EZ = np.array([0, 0, 1.0])

LIME, GREEN, BLACK, WHITE, AZURE, ORANGE = 27, 10, 0, 15, 322, 191
DKGREY, LTGREY, LBG, TAN, RED, YELLOW = 72, 71, 71, 19, 4, 14
TRRED, TRGREEN, TRYELLOW = 36, 34, 46

HW = -62.0                     # высота вала мотора, червяка и шестерни ёлки
C = np.array([-40.0, HW])      # ось кривошипа (x, y)
RC = 20.0                      # радиус пальца кривошипа
S = np.array([-160.0, -110.0])  # плечо Снегурочки
ARM_A = 40.0                   # от плеча до шарнира тяги
LINK = 120.0                   # тяга: балка 1x7, крайние отверстия
RATIO = 24


def kin(th):
    """th — угол вала мотора, град. -> палец P, шарнир A, угол руки (от вертикали, град), угол ёлки (град)."""
    t = np.radians(th)
    P = C + RC * np.array([-np.sin(t), np.cos(t)])
    d = np.linalg.norm(S - P); ex = (S - P) / d
    x = (LINK ** 2 - ARM_A ** 2 + d * d) / (2 * d); h = np.sqrt(max(LINK ** 2 - x * x, 0))
    A = P + x * ex + h * np.array([-ex[1], ex[0]])
    arm = np.degrees(np.arctan2(A[0] - S[0], -(A[1] - S[1])))
    return P, A, arm, th / RATIO


def build(th=0.0, with_cables=False, decor=True):
    Pt = []

    def add(group, color, part, pos, rot=I, note=''):
        Pt.append(dict(group=group, color=color, part=part,
                       pos=np.array(pos, float), rot=np.array(rot, float), note=note))

    P, A, arm, psi = kin(th)
    # ---------- 1. Основание ----------
    add('base', BLACK, '4282.dat', (-40, 8, 60), RY90, 'пластина 2x16 левая (нижний слой)')
    add('base', BLACK, '4282.dat', (60, 8, 20), RY90, 'пластина 2x16 правая (нижний слой)')
    add('base', ORANGE, '32001.dat', (0, 8, 0), RY90, 'пластина 2x6 под кругом (нижний слой)')
    for x in (-200, -120):
        add('base', ORANGE, '3709b.dat', (x, 8, -40), I, 'пластина 2x4 под Снегурочкой (нижний слой)')
    add('base', LBG, '64799.dat', (0, 0, 0), I, 'рамка 4x4 под поворотный круг')
    add('base', WHITE, '60479.dat', (-100, 0, -50), I, 'пластина 1x12 передняя')
    add('base', WHITE, '3666.dat', (-180, 0, -30), I, 'пластина 1x6')
    add('base', GREEN, '3738.dat', (-40, 0, 140), RY90, 'пластина 2x8 под мотор')
    add('base', ORANGE, '3709b.dat', (60, 0, -100), RY90, 'пластина 2x4 под датчик')
    for z in (80, 180):
        add('base', ORANGE, '32001.dat', (100, 0, z), I, 'пластина 2x6 под хаб')
    # ---------- 2. Мотор, червяк, кривошип ----------
    for z in (100, 180):
        add('mstand', ORANGE, '3001.dat', (-40, -24, z), RY90, 'кирпич 2x4 под мотор')
    add('mstand', GREEN, '3738.dat', (-40, -32, 140), RY90, 'пластина 2x8 на кирпичах')
    add('motor', WHITE, '21980.dat', (-40, -88, 60), I, 'мотор (вал вперёд)')
    for y in (-24, -48):
        add('bearing', AZURE, '3010.dat', (-60, y, -50), I, 'кирпич 1x4 опоры')
    add('bearing', LIME, '3700.dat', (-40, -72, -50), I, 'техно-кирпич 1x2 — опора вала')
    add('shaft', LTGREY, '44294.dat', (-40, HW, -10), AXZ @ rot_x(th), 'ось 7 — вал')
    add('shaft', LTGREY, '3713.dat', (-40, HW, 30), rot_z(th), 'втулка у мотора')
    add('shaft', LTGREY, '4716.dat', (-40, HW, 0), rot_z(th), 'червяк')
    add('shaft', LTGREY, '3713.dat', (-40, HW, -30), rot_z(th), 'втулка перед опорой')
    add('shaft', YELLOW, '4265c.dat', (-40, HW, -65), rot_z(th), 'полувтулка')
    add('shaft', 43, '4185a.dat', (-40, HW, -75), rot_z(th), 'шкив-кривошип')
    add('crank', BLACK, '2780.dat', (P[0], P[1], -90), AXZ, 'палец кривошипа (штифт с трением)')
    # тяга: толстая балка 1x7, крайние отверстия через 120
    v = np.append(A - P, 0); v /= np.linalg.norm(v)
    Rl = np.column_stack([np.cross(EZ, v), EZ, v])
    add('link', GREEN, '32524.dat', np.append((P + A) / 2, -98), Rl, 'тяга — балка 1x7')
    add('link', BLACK, '2780.dat', (A[0], A[1], -88), AXZ, 'шарнир тяги и руки (штифт с трением)')
    # ---------- 3. Снегурочка ----------
    # шубка расширяется книзу, по подолу — белый мех в два слоя
    add('girl', AZURE, '3001.dat', (-180, -24, -40), I, 'подол шубки: кирпич 2x4')
    for z in (-50, -30):
        add('girl', WHITE, '3666.dat', (-180, -32, z), I, 'мех на подоле: пластина 1x6')
    for z in (-50, -30):
        add('girl', WHITE, '3710.dat', (-180, -40, z), I, 'мех на подоле: пластина 1x4')
    add('girl', AZURE, '3001.dat', (-180, -64, -40), I, 'шубка: кирпич 2x4')
    add('girl', AZURE, '3003.dat', (-180, -88, -40), I, 'шубка: кирпич 2x2')
    for z in (-50, -30):
        add('girl', WHITE, '3023.dat', (-180, -96, z), I, 'белый пояс: пластина 1x2')
    # плечи: слева голубой кирпич, справа тёмно-серый кирпич с крестовым отверстием — шарнир руки
    add('girl', AZURE, '3004.dat', (-200, -120, -50), I, 'левое плечо: кирпич 1x2')
    add('girl', DKGREY, '32064b.dat', (-160, -120, -50), I, 'правое плечо: кирпич 1x2 с крестовым отверстием')
    add('girl', AZURE, '3004.dat', (-180, -120, -30), I, 'спина: кирпич 1x2')
    for z in (-50, -30):
        add('girl', WHITE, '3710.dat', (-180, -128, z), I, 'меховой воротник: пластина 1x4')
    for x in (-190, -170):
        add('girl', WHITE, '87087.dat', (x, -152, -50), I, 'лицо: кирпичик 1x1 с боковым шипом')
        add('girl', WHITE, '98138p07.dat', (x, -142, -68), AXY, 'глаз')
    add('girl', ORANGE, '3665.dat', (-170, -152, -30), rot_y(90), 'волосы: обратный скос 2x1')
    add('girl', AZURE, '3004.dat', (-180, -176, -50), I, 'кокошник: кирпич 1x2')
    add('girl', AZURE, '3069b.dat', (-180, -184, -50), I, 'кокошник: плитка 1x2')
    add('girl', TAN, '3749.dat', (S[0], S[1], -68), AXZ, 'плечевой шарнир: штифт в руке, ось в кресте плеча')
    u = np.append(A - S, 0); u /= np.linalg.norm(u)
    Ra = np.column_stack([u, np.cross(EZ, u), EZ])
    S3 = np.array([S[0], S[1], -78.0])
    add('girl', LIME, '3701.dat', S3 - Ra @ np.array([-20.0, 10.0, 0.0]), Ra, 'рука: техно-кирпич 1x4')
    # ---------- 4. Ёлка на поворотном круге ----------
    Ry = rot_y(psi)

    def tree(color, part, pos, rot=I, note=''):
        add('tree', color, part, Ry @ np.array(pos, float), Ry @ np.array(rot, float), note)
    add('turn', BLACK, '61485.dat', (0, -8, 0), I, 'поворотный круг: основание')
    tree(AZURE, '60474.dat', (0, -16, 0), I, 'поворотный круг: круглая пластина 4x4')
    tree(GREEN, '4032a.dat', (0, -24, 0), I, 'круглая пластина 2x2 с крестом')
    tree(DKGREY, '87083.dat', (0, -56, 0), rot_z(90), 'ось 4 ёлки')
    tree(43, '3941.dat', (0, -48, 0), I, 'ствол: круглый кирпич 2x2')
    tree(DKGREY, '3648b.dat', (0, HW, 0), AXY, 'шестерня 24z ёлки')
    tree(43, '3941.dat', (0, -96, 0), I, 'ствол: круглый кирпич 2x2')
    tree(43, '3941.dat', (0, -120, 0), I, 'ствол: круглый кирпич 2x2')
    tree(GREEN, '4032a.dat', (0, -128, 0), I, 'проставка ствола: круглая пластина 2x2')
    for y in (-136, -144):
        for z in (-10, 10):
            tree(WHITE, '3023.dat', (0, y, z), I, 'проставка ствола: пластина 1x2 («снег»)')
    tree(AZURE, '60474.dat', (0, -152, 0), I, 'ярус: круглая пластина 4x4')
    for k in range(4):
        Rk = rot_y(90 * k)
        tree(LIME, '42022.dat', Rk @ np.array([20.0, -176, -10]), Rk @ AXZ, 'нижняя ветка: изогнутый скос 6x1')
    tree(43, '3941.dat', (0, -200, 0), I, 'ствол: круглый кирпич 2x2')
    tree(LIME, '32059.dat', (0, -208, 0), I, 'средний ярус: клин-пластина 4x6')
    tree(LIME, '32059.dat', (0, -216, 0), rot_y(90), 'средний ярус: клин-пластина 4x6')
    for k in range(4):
        Rk = rot_y(90 * k)
        tree(LIME, '3040b.dat', Rk @ np.array([10.0, -240, -10]), Rk @ AXZ, 'верхняя ветка: скос 2x1')
    tree(GREEN, '4727.dat', (0, -264, 0), I, 'макушка: листья 2x2')
    tree(RED, '98262.dat', (0, -288, 0), I, 'звезда: цветок 2x2')
    if decor:
        for (x, z), col in zip(((30, 10), (10, -30), (-30, -10), (-10, 30)), (TRRED, TRYELLOW, TRGREEN, TRRED)):
            tree(col, '3062b.dat', (x, -176, z), I, 'шар-гирлянда 1x1')
        for (x, z), col in zip(((30, 50), (10, -50)), (TRGREEN, TRYELLOW)):
            tree(col, '3062b.dat', (x, -240, z), I, 'шар-гирлянда 1x1')
    # ---------- 5. Датчик и хаб ----------
    add('sensor', WHITE, '20844.dat', (60, -24, -100), RY90, 'датчик расстояния (смотрит вперёд)')
    add('hub', WHITE, '19071c01.dat', (100, -72, 140), I, 'смартхаб')
    return Pt
