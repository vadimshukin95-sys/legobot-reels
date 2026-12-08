"""Сценарий рилса «8 механизмов из вашего набора» — общий для scene.py, overlay.py и audio.py.
30 к/с, 1080×1920. Blender рендерит восемь плашек (по одной на ячейку) 960×530; overlay.py собирает сетку 2×4.
  0 с        всё уже на экране (кадр 0 — обложка): заголовок, восемь работающих механизмов, подписи
  0–1,4      отскок по очереди: строки заголовка, затем ячейки 1…8 (до 106 % и обратно)
  1,4–9,5    все восемь работают одновременно
  9,5–12     карточка legobot.ru
python timeline.py — таблица ячеек и камер."""
import json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FPS = 30
DUR = 12.0
FRAMES = int(round(FPS * DUR))
T_CARD, CARD_FADE = 9.5, 0.45
TITLE = ['8 МЕХАНИЗМОВ', 'ИЗ ВАШЕГО НАБОРА']
PLATE_W, PLATE_H = 960, 480             # рендер ячейки (в кадре — половина: 480×240)
CELL_W, CELL_H = 480, 240
COLS = (300, 780)                       # центры колонок в кадре 1080
ROW0, ROW_STEP = 372, 296               # верх первой картинки и шаг рядов (низ последней подписи ~1550 — над зоной подписи Instagram)
LABEL_DY = 4                            # подпись сразу под картинкой
TITLE_Y = (148, 262)                    # верх строк заголовка
TABLE_Y = 0.0
POP0, POP_STEP = 0.15, 0.14             # появление ячеек по очереди

# ракурсы ячеек: долгота/широта камеры (°), фокус (мм); расстояние и цель подбирает fitcams.py
# zoom < 1 — камера ближе, чем «всё в кадре»: края рамы уходят в мягкое затухание плашки
VIEW = {1: dict(lon=-22, lat=16, lens=50, zoom=1.0), 2: dict(lon=-38, lat=24, lens=50, zoom=1.0),
        3: dict(lon=32, lat=26, lens=50, zoom=0.86), 4: dict(lon=-34, lat=30, lens=50, zoom=0.92),
        5: dict(lon=-12, lat=16, lens=50, zoom=0.58), 6: dict(lon=-16, lat=14, lens=50, zoom=1.0),
        7: dict(lon=-28, lat=16, lens=50, zoom=0.76), 8: dict(lon=-22, lat=30, lens=50, zoom=0.72)}
CAMS_FILE = os.path.join(HERE, 'cams.json')


def cams():
    with open(CAMS_FILE) as f:
        return {int(k): v for k, v in json.load(f).items()}


def cell_xy(c):
    """Левый верхний угол картинки ячейки в кадре."""
    col, row = (c - 1) % 2, (c - 1) // 2
    return COLS[col] - CELL_W // 2, ROW0 + row * ROW_STEP


def ease_out(u):
    return 1 - (1 - u) ** 3


if __name__ == '__main__':
    print('кадров', FRAMES)
    for c in range(1, 9):
        print(c, cell_xy(c))
