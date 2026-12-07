"""«+1 шестерёнка = другая сторона» — две ёлки на одном моторе WeDo 2.0 (модель LEGObot).
LDraw: LDU, Y вниз, к зрителю -Z, стол y=0. Все оси вертикальны и стоят в отверстиях одной линии палубы (z=0).

Палуба — две техно-пластины 2x8 (3738) одна на другой, на двух колоннах из кирпичей. Отверстия палубы — x = -60..60 шаг 20.
Мотор висит под палубой выходом вверх: два чёрных штифта из его передней грани входят в отверстия x=±20, выход — в x=0.
Над палубой на полувтулках лежат шестерни (центры на y = GEAR_Y):
  x=-40  8z  ёлка 1          (мотор 24z → 8z: в 3 раза быстрее мотора, вращается против мотора)
  x=  0 24z  мотор
  x=+40  8z  паразитная      (24z → 8z)
  x=+60  8z  ёлка 2          (паразитная 8z → 8z: та же скорость, что у ёлки 1, но в другую сторону)
Ёлка: ось 6, втулка над шестернёй, круглая пластина 2x2 с крестом (держит ось) → круглый кирпич 2x2 → круглая пластина 4x4 (юбка) с тремя огоньками 1x1
→ круглый кирпич 2x2 → ёлочка 2435. Детали механизма — из набора 45300; ёлочки 2435 — декор (в наборе нет).
"""
import numpy as np


def rot_y(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def rot_x(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


I = np.eye(3)
FLAT = rot_x(np.pi / 2)                                    # ось детали Z -> вертикаль (шестерни, втулки)
VERT = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)  # ось детали X -> вертикаль (оси, штифты)
R_MOTOR = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)  # мотор выходом вверх: лок. z -> y, лок. y -> -z
ALONG_Z = rot_y(np.pi / 2)

BLACK, WHITE, AZURE, ORANGE, LIME, GREEN = 0, 15, 322, 191, 27, 10
DKGREY, LTGREY, YELLOW, TRLBLUE = 72, 71, 14, 43
TRRED, TRGREEN, TRYELLOW = 36, 34, 46

DECK_BOT = -136.0          # низ палубы = передняя грань мотора
DECK_TOP = -152.0          # верх палубы (без шипов)
GEAR_Y = -176.0            # центры шестерён: шипы -156, полувтулка -156..-166, шестерня -166..-186
X_A, X_M, X_I, X_B = -40.0, 0.0, 40.0, 60.0
Z_M = 24
MOTOR_RPM = 25.0           # мотор на малой мощности; ёлки 75 об/мин (15°/кадр при 30 к/с)
RATIO = Z_M / 8            # 3
TIP = {8: 12.4, 24: 32.4}
SKIRT_R, LIGHT_R = 40.0, 41.6
PA = 2 * np.pi / 8
# фазы зубьев (зуб LDraw-шестерни на локальном угле 0; угол в плане отсчитывается как rot_y)
A0, I0, B0 = PA / 2, PA / 2, 0.0


def angles(theta):
    """theta — угол вала мотора (рад). Углы осей: мотор, ёлка 1, паразитная, ёлка 2."""
    return dict(M=theta, A=-RATIO * theta + A0, I=-RATIO * theta + I0, B=RATIO * theta + B0)


def build(theta=0.0, decor=True):
    P = []

    def add(g, c, part, pos, rot=I, note=''):
        P.append(dict(group=g, color=c, part=part, pos=np.array(pos, float), rot=np.array(rot, float), note=note))

    a = angles(theta)
    # ---- основание и колонны
    for z in (-20, 20):
        add('frame', BLACK, '4282.dat', (0, -8, z), I, 'основание: пластина 2x16')
    for x in (-80, 80):
        add('frame', ORANGE, '3001.dat', (x, -32, 0), ALONG_Z, 'колонна: кирпич 2x4')
        add('frame', BLACK, '3003.dat', (x, -56, 0), I, 'колонна: кирпич 2x2')
        add('frame', BLACK, '3003.dat', (x, -80, 0), I, 'колонна: кирпич 2x2')
        add('frame', AZURE, '3003.dat', (x, -104, 0), I, 'колонна: кирпич 2x2')
        add('frame', ORANGE, '3001.dat', (x, -128, 0), ALONG_Z, 'колонна: кирпич 2x4')
        add('frame', ORANGE, '3709b.dat', (x, -136, 0), ALONG_Z, 'колонна: техно-пластина 2x4')
    add('frame', GREEN, '3738.dat', (0, -144, 0), I, 'палуба: техно-пластина 2x8 (нижняя)')
    add('frame', GREEN, '3738.dat', (0, -152, 0), I, 'палуба: техно-пластина 2x8 (верхняя)')
    # ---- мотор выходом вверх, держится двумя штифтами
    add('motor', WHITE, '21980.dat', (X_M, DECK_BOT + 20, 26), R_MOTOR, 'мотор WeDo 2.0, выход вверх')
    for x in (-20, 20):
        add('frame', BLACK, '2780.dat', (x, DECK_BOT, 0), VERT, 'штифт: мотор → палуба')
    # ---- ось мотора: 24z
    Rm = rot_y(a['M'])
    add('M', DKGREY, '87083.dat', (X_M, -156, 0), Rm @ VERT @ np.diag([-1.0, -1.0, 1.0]), 'ось 4 со стопором (стопор сверху)')
    add('M', YELLOW, '32123b.dat', (X_M, -161, 0), Rm @ FLAT, 'полувтулка')
    add('M', DKGREY, '3648b.dat', (X_M, GEAR_Y, 0), Rm @ FLAT, 'шестерня 24z')
    # ---- паразитная 8z
    Ri = rot_y(a['I'])
    add('I', DKGREY, '87083.dat', (X_I, -146, 0), Ri @ VERT, 'ось 4 со стопором (стопор снизу)')
    add('I', YELLOW, '32123b.dat', (X_I, -161, 0), Ri @ FLAT, 'полувтулка')
    add('I', DKGREY, '10928.dat', (X_I, GEAR_Y, 0), Ri @ FLAT, 'шестерня 8z — паразитная')
    # ---- ёлки
    for key, x, lights in (('A', X_A, (TRRED, TRYELLOW, TRGREEN)), ('B', X_B, (TRYELLOW, TRGREEN, TRRED))):
        R = rot_y(a[key])

        def T(dx, y, dz, rot=I, c=0, part='', note=''):
            add(key, c, part, np.array([x, 0, 0]) + R @ np.array([dx, y, dz], float), R @ rot, note)
        ay = -176 if key == 'A' else -196          # ось 6: у ёлки 2 низ не ниже палубы (под ней колонна)
        T(0, ay, 0, VERT, BLACK, '3706.dat', 'ось 6')
        T(0, -161, 0, FLAT, YELLOW, '32123b.dat', 'полувтулка')
        T(0, GEAR_Y, 0, FLAT, DKGREY, '10928.dat', 'шестерня 8z')
        T(0, -196, 0, FLAT, LTGREY, '3713.dat', 'втулка — шестерню видно сверху')
        T(0, -214, 0, I, GREEN, '4032a.dat', 'круглая пластина 2x2 с крестом')
        T(0, -238, 0, I, TRLBLUE, '3941.dat', 'ствол: круглый кирпич 2x2')
        T(0, -246, 0, I, AZURE, '60474.dat', 'юбка: круглая пластина 4x4')
        T(0, -270, 0, I, TRLBLUE, '3941.dat', 'ствол: круглый кирпич 2x2')
        T(0, -278, 0, I, GREEN, '2435.dat', 'ёлочка')
        if decor:
            for (dx, dz), c in zip(((30, -10), (-10, 30), (-30, 10)), lights):
                T(dx, -270, dz, I, c, '3062b.dat', 'огонёк 1x1')
    return P


def check():
    """Геометрия: межосевые, зазоры между вращающимися группами."""
    ok = True
    pairs = [('M', X_M, 24, 'A', X_A, 8), ('M', X_M, 24, 'I', X_I, 8), ('I', X_I, 8, 'B', X_B, 8)]
    for g1, x1, z1, g2, x2, z2 in pairs:
        d = abs(x2 - x1); need = (z1 + z2) / 16 * 20
        print(f'{g1}{z1}-{g2}{z2}: межосевое {d:.0f}, нужно {need:.0f}', 'OK' if abs(d - need) < 0.01 else 'ОШИБКА')
        ok &= abs(d - need) < 0.01
    # 8z ёлки 2 не должна касаться 24z мотора
    gap = abs(X_B - X_M) - TIP[24] - TIP[8]; print('зазор 24z мотора — 8z ёлки 2:', round(gap, 1)); ok &= gap > 2
    gap = abs(X_I - X_A) - 2 * TIP[8]; print('зазор 8z ёлки 1 — паразитной:', round(gap, 1))
    # юбки ёлок между собой
    gap = abs(X_B - X_A) - 2 * LIGHT_R; print('зазор между юбками с огоньками:', round(gap, 1)); ok &= gap > 2
    print('итог:', 'чисто' if ok else 'ЕСТЬ ОШИБКИ')
    return ok


if __name__ == '__main__':
    check()
