"""«8 механизмов из вашего набора»: сборка кадров рилса. Фон «Студия», заголовок-хук, сетка 2×4 из плашек ячеек
(frames/c<N>/f####.png), под каждой — номер и название механизма + набор LEGO Education, финальная карточка legobot.ru.
python overlay.py <папка frames> <папка вывода o0000.png…> [номера кадров через запятую]"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import timeline as TL, reelkit as K, gears8_model as M

BG = K.bg_studio().convert('RGBA')
CACHE = {}


def pop(u):
    if u <= 0: return 0
    if u >= 1: return 1
    return 1 + 0.08 * math.sin(u * math.pi) if u > 0.55 else TL.ease_out(u / 0.55) * 1.04


def pulse(u, amp=0.06):
    """Отскок на месте: всё на экране с первого кадра (обложка не пустая), каждая ячейка по очереди
    вздувается до 106 % и возвращается — ритм «поп» без пустого начала."""
    if u <= 0 or u >= 1: return 1.0
    return 1 + amp * math.sin(math.pi * u) * (1 - 0.3 * u)


def paste_scaled(img, src, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0.01: return
    w, h = max(1, int(src.width * s)), max(1, int(src.height * s))
    im = src.resize((w, h), Image.LANCZOS)
    if alpha < 1:
        im.putalpha(im.split()[-1].point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(cx - w / 2), int(cy - h / 2)))


def title_imgs():
    if 'title' not in CACHE:
        out = []
        for text, size, fill in ((TL.TITLE[0], 104, K.SUN), (TL.TITLE[1], 78, (255, 255, 255))):
            f = K.font(size)
            while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) + 3 * len(text) > 980:
                size -= 2; f = K.font(size)
            a = Image.new('RGBA', (1400, 260), (0, 0, 0, 0))
            K.tracked(a, (700, 30), text, f, fill, K.INK, 6, track=3, shadow=((35, 41, 44), (0, 12)))
            out.append(a.crop(a.getbbox()))
        CACHE['title'] = out
    return CACHE['title']


def label_img(c):
    key = ('lbl', c)
    if key not in CACHE:
        im = Image.new('RGBA', (TL.CELL_W + 40, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.text(((TL.CELL_W + 40) / 2, 4), f'{c}. {M.NAMES[c]}', font=K.font(40, 'xb'), fill=K.INK, anchor='ma')
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def chip_img(c):
    key = ('chip', c)
    if key not in CACHE:
        f = K.font(28, 'xb'); kit = M.KITS[c]
        tw = ImageDraw.Draw(Image.new('L', (1, 1))).textlength(kit, font=f)
        im = Image.new('RGBA', (int(tw) + 60, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 12, tw + 40, 12 + 42), 21, fill=(0, 0, 0, 40))
        im = im.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 8, tw + 38, 8 + 42), 21, fill=K.SUN)
        d.text((22, 8 + 21), kit, font=f, fill=K.INK, anchor='lm')
        CACHE[key] = im
    return CACHE[key]


def card_img():
    if 'card' not in CACHE:
        im = K.bg_studio().convert('RGBA')
        im = Image.alpha_composite(im, Image.new('RGBA', im.size, (255, 255, 255, 90)))
        lg = K.logo_round(size=470)
        sh = Image.new('RGBA', (560, 560), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((45, 60, 515, 530), fill=(30, 40, 60, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        im.alpha_composite(sh, (540 - 280, 760 - 245)); im.alpha_composite(lg, (540 - 235, 760 - 235))
        K.outlined(im, (540, 1100), 'Больше механизмов —', K.font(70, 'xb'), K.INK, K.INK, 0)
        K.tracked(im, (540, 1200), 'legobot.ru', K.font(124), (255, 255, 255), K.LEAF, 7, track=4, shadow=((40, 90, 30), (0, 10)))
        CACHE['card'] = im
    return CACHE['card']


def plate(frames, c, i):
    pl = Image.open(os.path.join(frames, f'c{c}', f'f{i + 1:04d}.png')).convert('RGBA')
    if pl.size != (TL.PLATE_W, TL.PLATE_H):
        pl = pl.resize((TL.PLATE_W, TL.PLATE_H), Image.LANCZOS)
    pl = K.soften_plate(pl, feather=60)
    # мягкие края ячейки: модель, обрезанная краем (рейка, кардан), гаснет, а не режется
    a = np.asarray(pl.split()[-1], float)
    h, w = a.shape; x = np.arange(w); y = np.arange(h)
    fx = np.clip(np.minimum(x, w - 1 - x) / 90.0, 0, 1); fy = np.clip((h - 1 - y) / 50.0, 0, 1)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    pl.putalpha(Image.fromarray((a * fx[None, :] * fy[:, None]).astype(np.uint8)))
    return pl.resize((TL.CELL_W, TL.CELL_H), Image.LANCZOS)


def frame(i, frames, rgba=False):
    """rgba=True — без фона (для обложек с другой раскладкой)."""
    t = i / TL.FPS
    img = Image.new('RGBA', BG.size, (0, 0, 0, 0)) if rgba else BG.copy()
    if t < TL.T_CARD + TL.CARD_FADE:
        for c in range(1, 9):
            x0, y0 = TL.cell_xy(c)
            s = pulse((t - TL.POP0 - TL.POP_STEP * (c - 1)) / 0.35)
            pl = plate(frames, c, i)
            # мягкая подложка-«карточка» ячейки: светлое пятно, чтобы сетка читалась
            paste_scaled(img, pl, x0 + TL.CELL_W / 2, y0 + TL.CELL_H / 2, s)
            lb = label_img(c)
            paste_scaled(img, lb, x0 + TL.CELL_W / 2, y0 + TL.CELL_H + TL.LABEL_DY + lb.height / 2, s)
            ch = chip_img(c)
            paste_scaled(img, ch, x0 + 22 + ch.width / 2, y0 + 4 + ch.height / 2, s)
        a, b = title_imgs()
        paste_scaled(img, a, 540, TL.TITLE_Y[0] + a.height / 2, pulse((t - 0.02) / 0.35, 0.05))
        paste_scaled(img, b, 540, TL.TITLE_Y[1] + b.height / 2, pulse((t - 0.2) / 0.35, 0.05))
    if t >= TL.T_CARD:
        c = card_img(); u = min(1, (t - TL.T_CARD) / TL.CARD_FADE)
        if u < 1:
            c = c.copy(); c.putalpha(c.split()[-1].point(lambda v: int(v * u)))
        img.alpha_composite(c)
    return img if rgba else img.convert('RGB')


if __name__ == '__main__':
    frames, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    idx = list(map(int, sys.argv[3].split(','))) if len(sys.argv) > 3 else range(TL.FRAMES)
    for i in idx:
        frame(i, frames).save(os.path.join(out, f'o{i:04d}.png'))
        if i % 60 == 0: print('overlay', i, flush=True)
    if len(sys.argv) <= 3:
        Image.open(os.path.join(out, f'o{int(3.0 * TL.FPS):04d}.png')).convert('RGB').save(os.path.join(out, '..', 'cover.jpg'), quality=93)
