"""Сценарий рилса «Только 1 из 4 не заклинит» (фирменный стиль «Студия» + 3D-стрелки как в pump/elki).
30 к/с, 1080×1920, 13,5 с (405 кадров). Blender рендерит 4 плашки 960×800; overlay.py собирает кадр.
  0,0–1,8 с   быстрый старт сетки 2×2 + показ ведущей оси мотора в каждой ячейке
  1,8–2,6 с   запуск моторов: 1, 3, 4 дёргаются с точками клина (×), №2 раскручивается
  2,6–7,4 с   результат в крупной сетке 2×2 с 3D-стрелками и причинами (№2 крутится)
  7,4–11,2 с  крупный разбор №2 с 3D-стрелками направлений ↻ ↺ ↻ ↺ (стиль gears8b)
  11,2–13,5 с финальная карточка legobot.ru
"""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
DUR = 13.5
FRAMES = int(round(FPS * DUR))          # 405 кадров

T_START = 1.8                           # запуск моторов (динамичный старт без скучной паузы)
T_RESULT = 2.55                         # фиксация результата (КЛИН / РАБОТАЕТ)
T_SOLO = 7.4                            # начало выезда ячейки №2 в крупный план
SWAP = 0.42                             # длительность перелёта в соло
T_CARD = 11.2                           # финальная карточка legobot.ru
CARD_FADE = 0.45

TITLE = ['ТОЛЬКО 1 ИЗ 4', 'НЕ ЗАКЛИНИТ']
WINNER = 2                              # правильный ответ — ячейка №2

PLATE_W, PLATE_H = 960, 800             # рендер одной ячейки (6:5)
CELL_W, CELL_H = 516, 430               # крупная сетка 2×2 на всю безопасную зону
BIG_W, BIG_H = 980, 816                 # крупный план №2 в соло
COLS = (274, 806)                       # центры колонок
ROW0, ROW_STEP = 398, 556               # верх первого ряда и шаг рядов (низ 2-й подписи ~1430)
LABEL_DY = 10
TITLE_Y = (132, 240)                    # заголовок как в gears8
BIG_CY = 752                            # центр крупной плашки в соло
PILL_Y = 1480                           # ряд номеров 1–4 в соло
TABLE_Y = 0.0

POP0, POP_STEP = 0.06, 0.10

# Ракурсы ячеек: долгота/широта камеры (°), фокус (мм); расстояние и цель подбирает fitcams.py
VIEW = {
    'tri':   dict(lon=-26, lat=18, lens=52, zoom=1.00),
    'sq4':   dict(lon=-26, lat=18, lens=52, zoom=1.02),
    'cross': dict(lon=-36, lat=21, lens=52, zoom=0.98),
    'worm':  dict(lon=-34, lat=22, lens=52, zoom=1.00),
}
CAMS_FILE = os.path.join(HERE, 'cams.json')
_CAMS_CACHE = None


def cams():
    global _CAMS_CACHE
    if _CAMS_CACHE is None:
        with open(CAMS_FILE, encoding='utf-8') as f:
            d = json.load(f)
        import klin4_model as M
        _CAMS_CACHE = {i + 1: d[k] for i, k in enumerate(M.ORDER) if k in d} | d
    return _CAMS_CACHE


def project_plate(cell, pts_ldraw):
    """Точная проекция 3D-точек LDraw в пиксели плашки PLATE_W×PLATE_H (совпадает с fitcams и Blender)."""
    cam = cams()[cell]
    lo, la = np.radians(cam['lon']), np.radians(cam['lat'])
    tg = np.asarray(cam['tg'], float)
    tgb = np.array([tg[0], tg[2], -tg[1]]) / 20.0
    d = cam['dist'] / 20.0
    loc = tgb + d * np.array([np.cos(la) * np.sin(lo), -np.cos(la) * np.cos(lo), np.sin(la)])
    f = tgb - loc; f /= np.linalg.norm(f)
    r = np.cross(f, [0.0, 0.0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    fpx = cam['lens'] / 36.0 * max(PLATE_W, PLATE_H)
    P = np.atleast_2d(np.asarray(pts_ldraw, float))
    Pb = np.c_[P[:, 0], P[:, 2], -P[:, 1]] / 20.0
    Q = Pb - loc
    z = Q @ f
    return np.c_[PLATE_W / 2.0 + (Q @ r) / z * fpx, PLATE_H / 2.0 - (Q @ u) / z * fpx]


def cell_xy(c):
    """Левый верхний угол картинки ячейки c (1…4) в сетке 2×2."""
    col, row = (c - 1) % 2, (c - 1) // 2
    return COLS[col] - CELL_W // 2, ROW0 + row * ROW_STEP


def ease_out(u):
    u = min(1.0, max(0.0, u))
    return 1.0 - (1.0 - u) ** 3


def ease_io(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3.0 - 2.0 * u)


if __name__ == '__main__':
    print(f'кадров: {FRAMES} ({DUR} с @ {FPS} к/с)')
    for c in range(1, 5):
        print(f'ячейка {c}: xy={cell_xy(c)}')
