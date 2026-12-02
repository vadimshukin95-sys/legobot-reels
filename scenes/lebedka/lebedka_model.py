"""Лебёдка «Скорость падает — сила растёт» — модель LEGObot из набора LEGO Education WeDo 2.0 (45300).
LDraw: LDU (1 шип = 20), Y вниз; вперёд (к зрителю) = -Z, вправо = +X. Верх опорных пластин y = 0.

Механизм (оси шестерён вдоль Z, все на высоте HW = -62 — центр отверстий техно-кирпичей).
Шестерни стоят впереди переднего подшипника, чтобы камера видела их целиком:
  ось M (x = -40): вал мотора (ось 7), 8z                       слой z = -60
  ось A (x =   0): ось 6, 24z (слой -60) + 8z (слой -80)
  ось D (x = +40): ось 10, 24z (слой -80), барабан лебёдки 32012 (z = -130)
  Опоры оси D: задний и передний подшипники (техно-кирпичи 1x8) и третья опора — техно-кирпич 1x2 прямо за барабаном,
  чтобы ось с грузом не работала консолью.
  M 8z -> A 24z (÷3), A 8z -> D 24z (÷3): барабан в 9 раз медленнее мотора и в 9 раз сильнее.
Режим «напрямую»: мотор стоит на месте оси D и крутит барабан сам, шестерён нет.
Режим «через передачу»: мотор переставлен на ось M (на 4 шипа левее), добавлены оси M и A и 24z на D.

Модель стоит на деревянном подиуме, передняя часть (подшипник, барабан) выступает за край.
Шнур с барабана идёт вниз к грузу на столе перед подиумом.
"""
import numpy as np

BLACK, WHITE, LTGREY, DKGREY = 0, 15, 71, 72
LIME, GREEN, AZURE, ORANGE, YELLOW = 27, 10, 322, 191, 14
I = np.eye(3)
R_PZ = np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], float)   # ось/штифт/барабан: лок. X -> Z
R_Y90 = np.array([[0, 0, 1], [0, 1, 0], [-1, 0, 0]], float)  # длина детали X -> Z

HW = -62.0                      # высота осей
X = {'M': -40.0, 'A': 0.0, 'D': 40.0}
TEETH = {'10928.dat': 8, '3648b.dat': 24}
RATIO = {'M': 1.0, 'A': -1 / 3, 'D': 1 / 9}      # угол оси = RATIO * угол мотора (со знаком)
GEARS = {'M': [('10928.dat', -60)], 'A': [('3648b.dat', -60), ('10928.dat', -80)], 'D': [('3648b.dat', -80)]}
MESH = [('M', '10928.dat', 'A', '3648b.dat'), ('A', '10928.dat', 'D', '3648b.dat')]
DRUM_Z = -130.0                 # барабан 32012: длина 40 (z -150..-110), сердечник r 10, щёки r 25
R_ROPE = 12.0                   # радиус навивки шнура (сердечник 10 + полтолщины шнура)
ROPE_X = X['D'] + R_ROPE        # шнур сходит с правой стороны барабана
PODIUM = dict(x0=-130, x1=130, z0=-50, z1=340, top=8, h=270)   # деревянный подиум под пластинами
DESK_Y = PODIUM['top'] + PODIUM['h']                           # стол, на котором стоит груз
WEIGHT = dict(r=62.0, h=130.0, knob_r=16.0, knob_h=14.0, eye_r=11.0)  # стальная гиря ~1 кг (Ø50 × 65 мм)
MOTOR_X0, MOTOR_X1 = X['D'], X['M']


def rz(phi):
    c, s = np.cos(phi), np.sin(phi)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def _offsets():
    """Начальные углы осей, чтобы зуб входил во впадину (у 10928 и 3648b зуб на локальном 0°)."""
    off = {'M': 0.0}
    for a, ga, b, gb in MESH:
        na, nb = TEETH[ga], TEETH[gb]
        pa, pb = 2 * np.pi / na, 2 * np.pi / nb
        alpha = np.arctan2(0.0, X[b] - X[a])          # направление a -> b (матем.)
        delta = (-off[a] - alpha) % pa
        off[b] = -(alpha + np.pi - delta * na / nb + pb / 2)
    return off


OFF = _offsets()


def build(th=0.0, motor_x=MOTOR_X1, geared=True, drop=None):
    """th — угол мотора (рад). motor_x — положение мотора (40 — напрямую на D, -40 — на оси M).
    geared — есть ли оси M, A и 24z на D. drop — {группа: подъём по Y} для анимации «детали падают на место»."""
    drop = dict(drop or {})
    if not geared:                       # шестерён ещё нет: детали в списке остаются (для анимации), но убраны далеко вверх
        for g in ('M', 'A', 'D24'):
            drop[g] = 1e4
    P = []

    def add(group, color, part, pos, rot=I, note=''):
        pos = np.array(pos, float)
        pos[1] -= drop.get(group, 0.0)
        P.append(dict(group=group, color=color, part=part, pos=pos, rot=np.array(rot, float), note=note))

    # ---------- рама: опорные пластины, стойки, подшипники ----------
    for x in (-60, 60):
        add('frame', BLACK, '4282.dat', (x, 0, 50), R_Y90, 'пластина 2x16 вдоль модели')
        add('frame', ORANGE, '32001.dat', (x, 0, 270), R_Y90, 'пластина 2x6 под хаб')
    for x in (-60, 60):
        for y in (-24, -48):
            add('frame', BLACK, '3003.dat', (x, y, -40), I, 'стойка переднего подшипника: кирпич 2x2')
            add('frame', AZURE, '3004.dat', (x, y, 20), I, 'стойка заднего подшипника: кирпич 1x2')
    add('frame', LIME, '3702.dat', (0, -72, -40), I, 'передний подшипник: техно-кирпич 1x8')
    add('frame', LIME, '3702.dat', (0, -72, 20), I, 'задний подшипник: техно-кирпич 1x8')
    for y in (-24, -48):
        add('frame', AZURE, '3004.dat', (X['D'], y, -100), I, 'стойка опоры барабана: кирпич 1x2')
    add('frame', LIME, '3700.dat', (X['D'], -72, -100), I, 'опора барабана: техно-кирпич 1x2')
    for z in (60, 140):
        for x in (-40, 40):
            add('frame', ORANGE, '3001.dat', (x, -24, z), I, 'подставка мотора: кирпич 2x4')
        add('frame', GREEN, '3738.dat', (0, -32, z), I, 'подставка мотора: пластина 2x8')
    add('frame', WHITE, '19071c01.dat', (0, -72, 220), R_Y90, 'смартхаб')
    # ---------- мотор (вал вперёд, на высоте HW) ----------
    add('motor', WHITE, '21980.dat', (motor_x, -88, 60), I, 'мотор WeDo 2.0')
    # ---------- ось барабана D ----------
    tD = OFF['D'] + RATIO['D'] * th if geared else th
    RD = rz(tD)
    add('D', BLACK, '3737.dat', (X['D'], HW, -50), RD @ R_PZ, 'D: ось 10')
    add('D', DKGREY, '32012.dat', (X['D'], HW, DRUM_Z), RD @ R_PZ, 'D: барабан лебёдки')
    add('D', YELLOW, '4265c.dat', (X['D'], HW, 35), RD, 'D: полувтулка сзади')
    if True:
        add('D24', DKGREY, '3648b.dat', (X['D'], HW, -80), RD, 'D: шестерня 24z')
        RA = rz(OFF['A'] + RATIO['A'] * th)
        add('A', BLACK, '3706.dat', (X['A'], HW, -30), RA @ R_PZ, 'A: ось 6')
        add('A', DKGREY, '3648b.dat', (X['A'], HW, -60), RA, 'A: шестерня 24z')
        add('A', DKGREY, '10928.dat', (X['A'], HW, -80), RA, 'A: шестерня 8z')
        add('A', YELLOW, '4265c.dat', (X['A'], HW, 35), RA, 'A: полувтулка сзади')
        RM = rz(OFF['M'] + th)
        add('M', LTGREY, '44294.dat', (X['M'], HW, -5), RM @ R_PZ, 'M: ось 7 (в мотор)')
        add('M', DKGREY, '10928.dat', (X['M'], HW, -60), RM, 'M: шестерня 8z')
    return P


def drum_angle(th, geared=True):
    return RATIO['D'] * th if geared else th


def rope_and_weight(lift):
    """lift — подъём груза над столом (LDU). Возвращает точки шнура (сверху вниз) и центр низа гири."""
    top = np.array([ROPE_X, HW, DRUM_Z])
    base_y = DESK_Y - lift                       # низ гири
    eye_y = base_y - WEIGHT['h'] - WEIGHT['knob_h'] - WEIGHT['eye_r']
    bottom = np.array([ROPE_X, eye_y, DRUM_Z])
    return top, bottom, np.array([ROPE_X, base_y, DRUM_Z])


# ---------------------------------------------------------------- проверки
SET_45300 = {  # (деталь, цвет) -> сколько есть в наборе (kb/sets/wedo2_45300.md)
    ('4282.dat', BLACK): 2, ('3004.dat', AZURE): 6, ('3700.dat', LIME): 4, ('3702.dat', LIME): 2,
    ('3001.dat', ORANGE): 4, ('3738.dat', GREEN): 2, ('19071c01.dat', WHITE): 1, ('21980.dat', WHITE): 1,
    ('44294.dat', LTGREY): 2, ('32012.dat', DKGREY): 1, ('4265c.dat', YELLOW): 4, ('3648b.dat', DKGREY): 2,
    ('3706.dat', BLACK): 2, ('10928.dat', DKGREY): 4, ('3737.dat', BLACK): 2, ('3003.dat', BLACK): 4,
    ('32001.dat', ORANGE): 4,
}


def check():
    from collections import Counter
    ok = True
    cnt = Counter((p['part'], p['color']) for p in build(0.0))
    for k, n in cnt.items():
        have = SET_45300.get(k, 0)
        flag = 'OK' if n <= have else 'НЕ ХВАТАЕТ'
        ok &= n <= have
        print(f'  {k[0]:14s} цвет {k[1]:3d}: нужно {n}, в наборе {have}  {flag}')
    pitch = {'10928.dat': 10.0, '3648b.dat': 30.0}
    tip = {'10928.dat': 12.45, '3648b.dat': 32.4}
    for a, ga, b, gb in MESH:
        d = abs(X[a] - X[b])
        za = dict((p, z) for p, z in GEARS[a])[ga]; zb = dict((p, z) for p, z in GEARS[b])[gb]
        good = abs(d - pitch[ga] - pitch[gb]) < 1e-6 and za == zb
        ok &= good
        print(f'  пара {a} {TEETH[ga]}z -> {b} {TEETH[gb]}z: межосевое {d}, слой {za}/{zb}', 'OK' if good else 'ОШИБКА')
    for g, gl in GEARS.items():          # чужая ось не проходит сквозь шестерню
        for part, z in gl:
            for o in X:
                if o != g and abs(X[o] - X[g]) <= tip[part] + 6:
                    print('  КОЛЛИЗИЯ: ось', o, 'сквозь', g, part); ok = False
    # шнур не задевает раму: перед передней стойкой (z <= -50) и правее щеки барабана нет деталей
    print('  шнур: x =', ROPE_X, 'z =', DRUM_Z, '(опора барабана начинается с z = -110, подиум с z =', PODIUM['z0'], ')')
    w_front = DRUM_Z + WEIGHT['r']
    print('  гиря: задний край z =', w_front, '< подиум', PODIUM['z0'], 'OK' if w_front < PODIUM['z0'] else 'ЗАДЕВАЕТ')
    ok &= w_front < PODIUM['z0']
    print('итог:', 'всё сходится' if ok else 'ЕСТЬ ОШИБКИ')
    return ok


if __name__ == '__main__':
    check()
    print('итог по передаче: барабан =', RATIO['D'], 'от мотора -> в 9 раз медленнее')
