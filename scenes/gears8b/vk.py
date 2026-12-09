"""Обложка для ВК: заголовок + «ЧАСТЬ 2», сетка 2×4 из плашек кадра 0.
python vk.py <папка frames> <out.jpg> [кадр] [clip]
  без clip — пост 1080×1350 (4:5);
  clip — клип ВК 1080×1920: та же раскладка по центру, всё важное в полосе y 285–1635 —
         ВК показывает обложку клипа в рамке ≈3:4 и срезает верх и низ."""
import os, sys
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import overlay as O, reelkit as K, timeline as TL, g2_model as M

W, H = 1080, 1350
CLIP = len(sys.argv) > 4 and sys.argv[4] == 'clip'
CW, CH = 420, 210                       # ячейка
COLS = (296, 784)
ROW0, STEP = 284, 262
frames = sys.argv[1]; out = sys.argv[2]; i = int(sys.argv[3]) if len(sys.argv) > 3 else 0
H2 = 1920 if CLIP else H
OFF = (H2 - H) // 2

img = K.vgrad((226, 232, 238), (196, 205, 214), W, H2)
img = K.radial_glow(img, (W / 2, 760 + OFF), 700, (246, 248, 250), 0.85).convert('RGBA')
L = O.title_layout(); a, b = O.title_imgs()
dy = 50 + OFF - TL.TITLE_Y[0]                 # заголовок выше, чем в рилсе: в ленте ВК нет верхней панели
O.paste_scaled(img, a, L['a'][0], L['a'][1] + dy, 1.0)
O.paste_scaled(img, b, L['b'][0], L['b'][1] + dy, 1.0)
O.paste_scaled(img, L['badge_img'], L['badge'][0], L['badge'][1] + dy, 1.0, rot=-4)
def center(c):
    col, row = (c - 1) % 2, (c - 1) // 2
    return COLS[col], OFF + ROW0 + row * STEP + CH / 2


for c in range(1, 9):                   # сначала все плашки, потом подписи — поля плашек не закрывают текст
    O.paste_scaled(img, O.plate(frames, c, i), *center(c), 1.0, w=CW, h=CH)
for c in range(1, 9):
    cx, cy = center(c)
    lb = O.text_img(f'{c}. {M.NAMES[M.ORDER[c - 1]]}', 36, 'xb', K.INK, maxw=CW + 40, minsize=28)
    O.paste_scaled(img, lb, cx, cy + CH / 2 + 2 + lb.height / 2, 1.0)
    ch = O.chip_img(M.KITS[M.ORDER[c - 1]])
    O.paste_scaled(img, ch, cx - CW / 2 + 20 + ch.width / 2, cy - CH / 2 + 4 + ch.height / 2, 1.0)
img.convert('RGB').save(out, quality=94)
print('ok', out)
