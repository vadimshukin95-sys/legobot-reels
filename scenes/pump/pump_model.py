"""Кривошипно-коромысловый механизм («нефтекачалка») — модель SPIKE Prime (45678).
LDraw: LDU, Y вниз; вперёд (к зрителю) = -Z, вправо = +X. Механизм в вертикальной плоскости XY, оси вдоль Z.
Все детали и цвета — строго из базового набора LEGO Education SPIKE Prime 45678:
  рама: 2 жёлтые панели 11x19 (39369), 2 нижние стойки (ось 8L 3707, соединитель 2L 59443, 4 втулки 3713 на стойку),
        средний мотор SPIKE Prime (u9364c01) на 3 чёрных штифтах 2780 к задней плите, ось балансира 3749;
  кривошип: ротор u9363, чёрная ось 4L (3705), бирюзовый кривошип 1x2 (60483, R = 1 шип = 20 LDU), шарнир 3749;
  шатун: чёрная тяга 1x6 (32005 / 2739a, длина между отверстиями = 5 шипов = 100 LDU);
  балансир: малиновая балка 1x11 (32525, плечи 3 + 7 шипов = 60 + 140 LDU), 2 шарнира 3749 на концах;
  штанга: чёрная тяга 1x6 (32005 / 2739a) на левом конце балансира (ход 93,4 LDU = 4,7 шипа, запас до стола 13,4 LDU).
Слои по Z:
  задняя плита [150..170], мотор и стойки [70..150], передняя стенка [50..70],
  кривошип и балансир [30..50], шарниры 3749 [20..40], шатун и штанга [10..30].
Стол: y = 0 (низ жёлтых панелей 39369).
"""
import numpy as np
from collections import Counter

BLACK, YELLOW, MAGENTA, LTGREY, TAN, WHITE, AZURE = 0, 14, 26, 71, 19, 15, 322

O2 = np.array([80.0, -70.0])            # ось мотора (кривошипа), отверстие в панели 39369
O4 = np.array([20.0, -170.0])           # ось балансира, отверстие в панели 39369
R_CRANK = 20.0                          # кривошип 1 шип (60483)
L_ROD = 100.0                           # шатун 5 шипов (32005)
L_RIGHT = 60.0                          # правое плечо балансира (3 шипа)
L_LEFT = 140.0                          # левое плечо балансира (7 шипов; 3 + 7 = 10 = балка 1x11)
L_STEM = 100.0                          # штанга 5 шипов между отверстиями (32005)

I = np.eye(3)
R_PZ = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)   # штифт/ось: лок. X -> +Z (назад к стенке)
R_PZ_F = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float) # штифт/ось: лок. X -> -Z (вперёд от стенки)


def cols(cx, cy, cz):
    return np.column_stack([np.asarray(cx, float), np.asarray(cy, float), np.asarray(cz, float)])


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


R_WALL = cols((0, 1, 0), (0, 0, 1), (1, 0, 0))               # панель 39369: 11 по Y, 19 по X, отверстия по Z
R_MOTOR = cols((0, -1, 0), (0, 0, 1), (-1, 0, 0))            # мотор за стенкой, корпус влево, ротор к стенке (-Z)


def kinematics(th):
    """Точки механизма в плоскости XY для угла кривошипа th (рад, растёт против ЧС в XY -> по ЧС на экране).
    Возвращает: P (палец кривошипа), J (шарнир шатун-балансир), head (левый конец балансира), phi (угол балансира)."""
    P = O2 + R_CRANK * np.array([np.cos(th), -np.sin(th)])
    d = P - O4
    L = np.linalg.norm(d)
    a = np.arccos(np.clip((L_RIGHT ** 2 + L ** 2 - L_ROD ** 2) / (2 * L_RIGHT * L), -1.0, 1.0))
    base = np.arctan2(d[1], d[0])
    J = O4 + L_RIGHT * np.array([np.cos(base + a), np.sin(base + a)])
    if J[0] < O4[0]:
        J = O4 + L_RIGHT * np.array([np.cos(base - a), np.sin(base - a)])
    phi = np.arctan2(J[1] - O4[1], J[0] - O4[0])
    u = np.array([np.cos(phi), np.sin(phi)])
    head = O4 - L_LEFT * u
    return P, J, head, phi


def rot_along(a, b):
    """Ориентация балки/тяги: отверстия вдоль +Z, локальный +Z вдоль a -> b."""
    u = np.array([b[0] - a[0], b[1] - a[1], 0.0], float)
    u /= np.linalg.norm(u)
    return cols(np.cross((0, 0, 1.0), u), (0, 0, 1.0), u)


def build(th=0.0):
    P = []

    def add(group, color, part, pos, rot=I, note=''):
        P.append(dict(group=group, color=color, part=part, pos=np.array(pos, float), rot=np.array(rot, float), note=note))

    # ---------- 1. Рама (стенд 11x19 + корпус мотора + ось балансира) ----------
    add('frame', YELLOW, '39369.dat', (0, -110, 60), R_WALL, 'стенка 11x19')
    add('frame', YELLOW, '39369.dat', (0, -110, 160), R_WALL, 'задняя плита 11x19')
    for x, side in ((-160, 'лев'), (160, 'прав')):
        add('frame', BLACK, '3707.dat', (x, -30, 110), R_PZ, f'стойка {side}: ось 8L')
        add('frame', LTGREY, '3713.dat', (x, -30, 40), I, f'стойка {side}: втулка перед')
        add('frame', LTGREY, '3713.dat', (x, -30, 80), I, f'стойка {side}: втулка внутр-1')
        add('frame', WHITE, '59443.dat', (x, -30, 110), I, f'стойка {side}: соединитель 2L')
        add('frame', LTGREY, '3713.dat', (x, -30, 140), I, f'стойка {side}: втулка внутр-2')
        add('frame', LTGREY, '3713.dat', (x, -30, 180), I, f'стойка {side}: втулка зад')

    mo = np.array([O2[0], O2[1], 120.0])
    add('frame', WHITE, 'u9364c01.dat', mo, R_MOTOR, 'мотор: корпус')
    for off in ((0, -20, 30), (0, 20, 30), (-140, 0, 30)):
        add('frame', BLACK, '2780.dat', mo + np.array(off), R_PZ, 'штифт мотор-плита')
    add('frame', TAN, '3749.dat', (O4[0], O4[1], 50), R_PZ, 'ось балансира (3749)')

    # ---------- 2. Кривошип (вращается на 360°) ----------
    Pp, J, head, phi = kinematics(th)
    Rr = rz(-th)
    add('crank', AZURE, 'u9363.dat', (O2[0], O2[1], 70), Rr @ R_MOTOR, 'мотор: ротор')
    add('crank', BLACK, '3705.dat', (O2[0], O2[1], 70), Rr @ R_PZ, 'ось 4L')
    Rc = rot_along(O2, Pp)
    add('crank', AZURE, '60483.dat', (O2[0], O2[1], 40), Rc, 'кривошип 1x2')
    add('crank', TAN, '3749.dat', (Pp[0], Pp[1], 30), R_PZ, 'шарнир кривошип-шатун')

    # ---------- 3. Шатун (тяга 1x6: origin в первом отверстии, второе на +100 по лок. Z) ----------
    Rk = rot_along(Pp, J)
    add('rod', BLACK, '32005.dat', (Pp[0], Pp[1], 20), Rk, 'шатун 1x6')

    # ---------- 4. Балансир (коромысло 1x11, качается ±19,5°) ----------
    Rb = rot_along(head, J)
    bc = (head + J) / 2.0
    add('beam', MAGENTA, '32525.dat', (bc[0], bc[1], 40), Rb, 'балансир 1x11')
    add('beam', TAN, '3749.dat', (J[0], J[1], 30), R_PZ, 'шарнир шатун-балансир')
    add('beam', TAN, '3749.dat', (head[0], head[1], 30), R_PZ, 'шарнир балансир-штанга')

    # ---------- 5. Штанга насоса (висит отвесно с головы, ходит вверх-вниз) ----------
    add('rodp', BLACK, '32005.dat', (head[0], head[1], 20), cols((-1, 0, 0), (0, 0, 1), (0, 1, 0)), 'штанга 1x6')

    return P


# Лимиты базового набора SPIKE Prime 45678 (part, color) -> qty
SET_LIMITS = {
    ('39369.dat', YELLOW): 2,
    ('3707.dat', BLACK): 6,
    ('3713.dat', LTGREY): 10,
    ('59443.dat', WHITE): 3,
    ('u9364c01.dat', WHITE): 2,
    ('u9363.dat', AZURE): 2,
    ('2780.dat', BLACK): 92,
    ('3749.dat', TAN): 30,
    ('3705.dat', BLACK): 4,
    ('60483.dat', AZURE): 4,
    ('32005.dat', BLACK): 3,
    ('32525.dat', MAGENTA): 5,
}


def check_inventory():
    P = build(0.0)
    cnt = Counter((p['part'], p['color']) for p in P)
    ok = True
    for k, v in sorted(cnt.items()):
        lim = SET_LIMITS.get(k)
        flag = '' if (lim is not None and v <= lim) else '  <-- НЕ В НАБОРЕ / ПРЕВЫШЕНО'
        if flag:
            ok = False
        print(f'  {k[0]:14s} col={k[1]:3d}  {v:2d} / {lim}{flag}')
    return ok


if __name__ == '__main__':
    print('Состав набора SPIKE Prime 45678:')
    assert check_inventory(), 'Нарушен состав набора 45678!'
    ths = np.linspace(0, 2 * np.pi, 360, endpoint=False)
    phis, hy = [], []
    for th in ths:
        Pp, J, head, phi = kinematics(th)
        phis.append(np.degrees(phi))
        hy.append(head[1])
    print(f'Угол балансира: {min(phis):.1f}° .. {max(phis):.1f}° (размах {max(phis)-min(phis):.1f}°)')
    print(f'Голова Y: {min(hy):.1f} .. {max(hy):.1f} LDU (ход {max(hy)-min(hy):.1f} LDU)')
    print(f'Низ штанги (с ухом 10 LDU): {max(hy) + L_STEM + 10:.1f} LDU (стол = 0)')
