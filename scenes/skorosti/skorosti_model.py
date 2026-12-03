"""«Одна ось — 6 скоростей» (EV3 45544, модель LEGObot).
LDraw: LDU, Y вниз, к зрителю -Z. Главный вал вдоль X (y=0, z=0):
  полувтулка | колесо-маховик 56908+41897 | стойка A | 40z 24z 20z 16z 12z 8z (вплотную) | стойка B
Щуп: средний мотор EV3 лежит вдоль X справа от ряда, на оси 12 — шестерня 8z. Щуп подводится сверху
(y = -(r_i + 10), r_i = 1.25*z_i): 8z входит в зацепление с выбранной шестернёй ряда.
Обороты ряда = мотор * 8 / z_i. Ряд по убыванию к мотору: ось щупа проходит над меньшими шестернями.
"""
import numpy as np

I = np.eye(3)
R_G = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)      # ось детали Z -> X (шестерни, колесо, мотор)
R_LEG = np.array([[0, 1, 0], [0, 0, 1], [1, 0, 0]], float)     # балка стоя: длина -> Y, отверстия -> X
R_FOOT = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1]], float)   # балка лёжа: длина -> Z, отверстия -> X
R_PIN = I                                                      # штифт/ось: вдоль X

ROW = [(40, '3649.dat', 80, 71), (24, '3648b.dat', 100, 72), (20, '32269.dat', 120, 0),
       (16, '94925.dat', 140, 71), (12, '32270.dat', 160, 0), (8, '10928.dat', 180, 72)]
TIP = {40: 52.4, 24: 32.4, 20: 27, 16: 21.6, 12: 17, 8: 12.4}
MOTOR_RPM = 120                 # средний мотор EV3 примерно на половине мощности: колесо не «стробит» на 30 к/с
PIN_R, PIN_TIP = 10.0, 12.4
TABLE_Y = 130
BETA = np.radians(45)          # щуп сверху-сзади: 0 — строго сверху, 90 — строго сзади


def rx(a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def probe_d(i):
    return 1.25 * ROW[i][0] + PIN_R


def probe_dir():
    return np.array([0.0, -np.cos(BETA), np.sin(BETA)])


def probe_y(i):
    return -probe_d(i)


def phase_offsets(i):
    """У всех шестерён LDraw зуб на локальном угле 0. Ряду — впадина к щупу, щупу — зуб к ряду."""
    z = ROW[i][0]; p = 2 * np.pi / z
    t = np.arctan2(-np.cos(BETA), -np.sin(BETA))          # направление на щуп в координатах детали ряда
    return (t % p) + p / 2, (t + np.pi) % (np.pi / 4)


def rpm(i):
    return MOTOR_RPM * 8 / ROW[i][0]


def check():
    ok = True
    for i, (z, part, x, c) in enumerate(ROW):
        d = -probe_y(i)
        # ось щупа (r 6) проходит над шестернями между щупом и мотором (справа)
        for z2, p2, x2, c2 in ROW:
            if x2 > x and TIP[z2] + 6 >= d:
                ok = False; print('ось щупа задевает', z2, 'при щупе на', z)
            if x2 == x + 20 and TIP[z2] + PIN_TIP >= d:   # 8z щупа рядом со слоем соседа — разные слои, проверка для порядка
                pass
        # стойка B (балка 20 шир.) — ось щупа идёт перед ней
        if d - 6 <= 10:
            ok = False; print('ось щупа задевает стойку при', z)
        print(f'{z:>2}z: щуп на y={-d:.0f}, {rpm(i):.0f} об/мин')
    print('итог:', 'чисто' if ok else 'ЕСТЬ ОШИБКИ')
    return ok


def build(i=0, phi=0.0, dz=0.0, dx=0.0, engaged=True, a_off=0.0, p_off=0.0, row_angle=None):
    """i — шестерня ряда под щупом; phi — угол мотора; dz — щуп поднят, dx — сдвинут (LDU)."""
    P = []
    def add(g, c, part, pos, rot=I): P.append(dict(group=g, color=c, part=part, pos=np.array(pos, float), rot=np.array(rot, float)))
    zi, _, xi, _ = ROW[i]
    a = (-phi * 8 / zi if engaged else 0.0) + a_off if row_angle is None else row_angle
    Ra = rx(a)
    add('row', 0, '3708.dat', (90, 0, 0), Ra)                         # ось 12: x -30..210
    add('row', 14, '32123b.dat', (-25, 0, 0), Ra @ R_G)
    add('row', 71, '56908.dat', (15, 0, 0), Ra @ R_G)
    add('row', 0, '41897.dat', (15, 0, 0), Ra @ R_G)
    for z, part, x, c in ROW:
        add('row', c, part, (x, 0, 0), Ra @ R_G)
    for x, fx in ((60, 40), (200, 220)):                              # стойки + опоры
        add('frame', 0, '32524.dat', (x, 60, 0), R_LEG)
        add('frame', 71, '32524.dat', (fx, 120, 0), R_FOOT)
        add('frame', 1, '43093.dat', ((x + fx) / 2, 120, 0), R_PIN)   # синий штифт с осью — условно
    # щуп
    c = (probe_d(i) + dz) * probe_dir(); xp = xi + dx
    Rp = rx(phi + p_off)
    add('probe', 72, '10928.dat', (xp, c[1], c[2]), Rp @ R_G)
    add('probe', 0, '3708.dat', (xp + 110, c[1], c[2]), Rp)                # ось 12: xp-10 .. xp+230
    add('probe', 15, '99455.dat', (xp + 210, c[1], c[2]), rx(-BETA) @ rx(np.pi) @ R_G)   # корпус от ряда
    return P


if __name__ == '__main__':
    check()
