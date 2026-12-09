"""Сценарий рилса «Ещё 8 механизмов из вашего набора. Часть 2» — общий для scene.py, overlay.py и audio.py.
30 к/с, 1080×1920. Blender рендерит восемь плашек 1280×640 (по одной на ячейку); overlay.py собирает кадр.
  0 с          всё на экране (кадр 0 — обложка): заголовок, плашка «Часть 2», сетка 2×4 из работающих механизмов
  0–1,4        отскок по очереди: строки заголовка, затем ячейки 1…8
  1,8–16,6     «соло»: механизм по очереди выезжает из сетки крупно (название, набор, где встречается),
               остальные сворачиваются в ряд номеров 1–8 (активный — жёлтый)
  16,6–17,0    всё возвращается в сетку
  17,0–19,2    сетка (время на скриншот)
  19,2–22,0    карточка legobot.ru
python timeline.py — таблица отрезков."""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
DUR = 22.0
FRAMES = int(round(FPS * DUR))
T_CARD, CARD_FADE = 19.2, 0.45
TITLE = ['ЕЩЁ 8 МЕХАНИЗМОВ', 'ИЗ ВАШЕГО НАБОРА']
BADGE = 'ЧАСТЬ 2'
PLATE_W, PLATE_H = 1120, 560           # рендер ячейки
CELL_W, CELL_H = 480, 240              # в сетке
BIG_W, BIG_H = 1080, 540               # крупно (во всю ширину кадра)
COLS = (300, 780)
ROW0, ROW_STEP = 384, 296
LABEL_DY = 4
TITLE_Y = (148, 262)
TABLE_Y = 0.0
POP0, POP_STEP = 0.15, 0.14
BIG_CY = 716                           # центр крупной плашки
SOLO0, SOLO_D, SWAP = 1.8, 1.85, 0.38  # первое соло, длительность одного, время перелёта
T_BACK = SOLO0 + 8 * SOLO_D            # 16.6 — возврат в сетку
PILL_Y = 1372                          # ряд номеров во время соло

# ракурсы ячеек: долгота/широта камеры (°), фокус (мм); расстояние и цель подбирает fitcams.py
VIEW = {'diff': dict(lon=-30, lat=26, lens=50, zoom=1.0), 'maltese': dict(lon=-20, lat=34, lens=50, zoom=0.94),
        'slider': dict(lon=-18, lat=16, lens=50, zoom=1.0), 'ratchet': dict(lon=-30, lat=16, lens=50, zoom=1.0),
        'block': dict(lon=-20, lat=8, lens=50, zoom=1.0), 'pump': dict(lon=-24, lat=14, lens=50, zoom=0.76),
        'friction': dict(lon=-24, lat=14, lens=50, zoom=1.0), 'loco': dict(lon=-22, lat=14, lens=50, zoom=1.0)}
CAMS_FILE = os.path.join(HERE, 'cams.json')


def cams():
    with open(CAMS_FILE) as f:
        d = json.load(f)
    import g2_model as M
    return {i + 1: d[k] for i, k in enumerate(M.ORDER) if k in d} | d


def cell_xy(c):
    """Левый верхний угол картинки ячейки c (1…8) в сетке."""
    col, row = (c - 1) % 2, (c - 1) // 2
    return COLS[col] - CELL_W // 2, ROW0 + row * ROW_STEP


def ease_out(u):
    return 1 - (1 - u) ** 3


def ease_io(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def solo_index(t):
    """Какая ячейка (1…8) крупно в момент t, или None."""
    if t < SOLO0 or t >= T_BACK:
        return None
    return int((t - SOLO0) // SOLO_D) + 1


if __name__ == '__main__':
    print('кадров', FRAMES)
    for k in range(8):
        print('соло', k + 1, round(SOLO0 + k * SOLO_D, 2), '…', round(SOLO0 + (k + 1) * SOLO_D, 2))
    print('возврат', T_BACK, 'карточка', T_CARD)
