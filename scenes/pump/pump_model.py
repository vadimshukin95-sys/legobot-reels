"""Кривошипно-коромысловый механизм («нефтекачалка») — модель SPIKE Prime (45678).
LDraw: LDU, Y вниз; вперёд (к зрителю) = -Z, вправо = +X. Механизм в вертикальной плоскости XY, оси вдоль Z.
Все детали и цвета — строго из базового набора LEGO Education SPIKE Prime 45678:
  рама: 2 жёлтые панели 11x19 (39369), 2 нижние стойки (ось 8L 3707, соединитель 2L 59443, втулки 3713),
        средний мотор SPIKE Prime (u9364c01) на 3 чёрных штифтах 2780 к задней плите, ось балансира 3749,
        устье скважины внизу слева (2 чёрных блока 39793 ребром на столе + малиновая балка 1x5 32316 + 4 штифта 2780);
  кривошип: ротор u9363, чёрная ось 4L (3705), чёрный шкив-маховик 4185a (Ø60 LDU, 6 отверстий на R = 20 LDU), шарнир 3749;
  шатун: чёрная тяга 1x6 (32005 / 2739a, длина между отверстиями = 5 шипов = 100 LDU);
  балансир: малиновая балка 1x11 (32525, плечи 3 + 7 шипов = 60 + 140 LDU), 2 шарнира 3749 на концах;
  шток + цилиндрический поршень (Ø40 LDU = 2 шипа): серый соединитель #1 (32013) на шарнире головы,
        вертикальный стальной шток — ось 5L (32073 LBG), на конце многослойный цилиндрический поршень:
        чёрная гладкая крышка (15535) + бирюзовая манжета (4032a) + белый цилиндр (3941) + бирюзовая манжета (4032a).
        Ход 93,4 LDU (4,7 шипа): внизу поршень ныряет в устье (запас до стола 23,4 LDU), вверху выходит целиком.
Слои по Z:
  задняя плита [150..170], мотор и стойки [70..150], передняя стенка [50..70],
  маховик 4185a [35..45], балансир [30..50], шатун [14..26],
  шток и цилиндрический поршень [0..40], стенки устья 39793 [-10..50], передний ободок устья 32316 [-30..-10].
Стол: y = 0 (низ жёлтых панелей 39369 и блоков устья 39793).
"""
import numpy as np
from collections import Counter

BLACK, YELLOW, MAGENTA, LTGREY, TAN, WHITE, AZURE = 0, 14, 26, 71, 19, 15, 322

O2 = np.array([100.0, -90.0])           # ось мотора (маховика-кривошипа), отверстие в панели 39369
O4 = np.array([40.0, -190.0])           # ось балансира, отверстие в панели 39369
R_CRANK = 20.0                          # радиус пальца на маховике 4185a (1 шип)
L_ROD = 100.0                           # шатун 5 шипов (32005)
L_RIGHT = 60.0                          # правое плечо балансира (3 шипа)
L_LEFT = 140.0                          # левое плечо балансира (7 шипов; 3 + 7 = 10 = балка 1x11)

I = np.eye(3)
R_PZ = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)   # штифт/ось: лок. X -> +Z (назад к стенке)


def cols(cx, cy, cz):
    return np.column_stack([np.asarray(cx, float), np.asarray(cy, float), np.asarray(cz, float)])


def rz(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], float)


R_WALL = cols((0, 1, 0), (0, 0, 1), (1, 0, 0))               # панель 39369 / балка вдоль X, отверстия по Z
R_MOTOR = cols((0, -1, 0), (0, 0, 1), (-1, 0, 0))            # мотор за стенкой, корпус влево, ротор к стенке (-Z)
R_BISCUIT = cols((0, 1, 0), (-1, 0, 0), (0, 0, 1))           # 39793 ребром: высота Y 3 шипа, толщина X 1 шип, глубина Z 3 шипа
R_CONN_DN = cols((0, 0, 1), (1, 0, 0), (0, -1, 0))           # 32013: круглое отверстие (лок. X) по +Z, гнездо оси (лок. -Z) вниз (+Y)
R_AX_Y = cols((0, 1, 0), (-1, 0, 0), (0, 0, 1))              # ось 5L (32073): лок. X вертикально вниз (+Y)


def kinematics(th):
    """Точки механизма в плоскости XY для угла кривошипа th (рад, растёт против ЧС на экране).
    Возвращает: P (палец на маховике), J (шарнир шатун-балансир), head (левый конец балансира), phi (угол балансира)."""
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

    # ---------- 1. Рама (стенд 11x19 + мотор + ось балансира + устье скважины) ----------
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

    # Устье скважины внизу слева (канал x ∈ [-130..-70], стоит на столе y = 0)
    for x, side in ((-140, 'лев'), (-60, 'прав')):
        add('frame', BLACK, '39793.dat', (x, -30, 20), R_BISCUIT, f'устье {side}: блок 3x3')
        add('frame', BLACK, '2780.dat', (x, -30, 50), R_PZ, f'устье {side}: штифт к стенке')
        add('frame', BLACK, '2780.dat', (x, -30, -10), R_PZ, f'устье {side}: штифт к ободку')
    add('frame', MAGENTA, '32316.dat', (-100, -30, -20), R_WALL, 'устье: передний ободок 1x5')

    # ---------- 2. Кривошип (шкив-маховик 4185a, вращается на 360°) ----------
    Pp, J, head, phi = kinematics(th)
    Rr = rz(-th)
    add('crank', AZURE, 'u9363.dat', (O2[0], O2[1], 70), Rr @ R_MOTOR, 'мотор: ротор')
    add('crank', BLACK, '3705.dat', (O2[0], O2[1], 72), Rr @ R_PZ, 'ось 4L')
    add('crank', BLACK, '4185a.dat', (O2[0], O2[1], 40), rz(-th + np.pi / 2), 'маховик-кривошип 4185a')
    add('crank', TAN, '3749.dat', (Pp[0], Pp[1], 30), R_PZ, 'шарнир маховик-шатун')

    # ---------- 3. Шатун (тяга 1x6: origin в Pp, второе отверстие в J) ----------
    Rk = rot_along(Pp, J)
    add('rod', BLACK, '32005.dat', (Pp[0], Pp[1], 20), Rk, 'шатун 1x6')

    # ---------- 4. Балансир (коромысло 1x11, качается ±19,5°) ----------
    Rb = rot_along(head, J)
    bc = (head + J) / 2.0
    add('beam', MAGENTA, '32525.dat', (bc[0], bc[1], 40), Rb, 'балансир 1x11')
    add('beam', TAN, '3749.dat', (J[0], J[1], 30), R_PZ, 'шарнир шатун-балансир')
    add('beam', TAN, '3749.dat', (head[0], head[1], 30), R_PZ, 'шарнир балансир-шток')

    # ---------- 5. Стальной шток + реалистичный цилиндрический поршень Ø40 LDU ----------
    hx, hy = head[0], head[1]
    add('rodp', LTGREY, '32013.dat', (hx, hy, 20), R_CONN_DN, 'головка штока 32013')
    add('rodp', LTGREY, '32073.dat', (hx, hy + 70, 20), R_AX_Y, 'шток поршня: ось 5L')
    add('rodp', BLACK, '15535.dat', (hx, hy + 72, 20), I, 'крышка поршня 2x2')
    add('rodp', AZURE, '4032a.dat', (hx, hy + 80, 20), I, 'манжета верхняя 2x2')
    add('rodp', WHITE, '3941.dat', (hx, hy + 88, 20), I, 'цилиндр поршня 2x2')
    add('rodp', AZURE, '4032a.dat', (hx, hy + 112, 20), I, 'манжета нижняя 2x2')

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
    ('4185a.dat', BLACK): 2,
    ('32005.dat', BLACK): 3,
    ('32525.dat', MAGENTA): 5,
    ('39793.dat', BLACK): 6,
    ('32316.dat', MAGENTA): 5,
    ('32013.dat', LTGREY): 5,
    ('32073.dat', LTGREY): 6,
    ('15535.dat', BLACK): 4,
    ('4032a.dat', AZURE): 6,
    ('3941.dat', WHITE): 6,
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
    phis, hy, hx = [], [], []
    for th in ths:
        Pp, J, head, phi = kinematics(th)
        phis.append(np.degrees(phi))
        hy.append(head[1])
        hx.append(head[0])
    print(f'Угол балансира: {min(phis):.1f}° .. {max(phis):.1f}° (размах {max(phis)-min(phis):.1f}°)')
    print(f'Голова X: {min(hx):.1f} .. {max(hx):.1f}, Y: {min(hy):.1f} .. {max(hy):.1f} LDU (ход {max(hy)-min(hy):.1f} LDU)')
    print(f'Низ поршня (+120 LDU): {max(hy) + 120:.1f} LDU (стол = 0)')
