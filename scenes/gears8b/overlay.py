"""«Ещё 8 механизмов из вашего набора. Часть 2»: сборка кадров рилса (образ «Студия», MOTION.md).
Фон, заголовок-хук + стикер «ЧАСТЬ 2», сетка 2×4 из плашек (frames/c<N>/f####.png), затем «соло»: механизм крупно
(название, набор, вывод, где встречается), остальные — в ряду номеров 1–8; возврат в сетку; карточка legobot.ru.
python overlay.py <папка frames> <папка вывода o0000.png…> [номера кадров через запятую]"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import timeline as TL, reelkit as K, g2_model as M

BG = K.bg_studio().convert('RGBA')
CACHE = {}
PLATES = {}
WHITE = (255, 255, 255)


def pulse(u, amp=0.06):
    """Отскок на месте (кадр 0 уже полный): до 106 % и обратно."""
    if u <= 0 or u >= 1: return 1.0
    return 1 + amp * math.sin(math.pi * u) * (1 - 0.3 * u)


def pop(u):
    """«Поп»: 0 → 104 % → 100 % за 0,35 с."""
    if u <= 0: return 0.0
    if u >= 1: return 1.0
    return TL.ease_out(u / 0.55) * 1.04 if u < 0.55 else 1.04 - 0.04 * TL.ease_io((u - 0.55) / 0.45)


def paste_scaled(img, src, cx, cy, s, alpha=1.0, w=None, h=None, rot=0.0):
    if s <= 0.01 or alpha <= 0.01: return
    w = w or src.width; h = h or src.height
    W2, H2 = max(1, int(w * s)), max(1, int(h * s))
    im = src.resize((W2, H2), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        im.putalpha(im.split()[-1].point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def text_img(text, size, weight='black', fill=K.INK, maxw=None, stroke=0, stroke_fill=None, minsize=30):
    key = ('t', text, size, weight, fill, maxw, stroke)
    if key not in CACHE:
        f = K.font(size, weight)
        d = ImageDraw.Draw(Image.new('L', (1, 1)))
        while maxw and d.textlength(text, font=f) > maxw and size > minsize:
            size -= 2; f = K.font(size, weight)
        im = Image.new('RGBA', (1400, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((700, size // 3), text, font=f, fill=fill, anchor='ma', stroke_width=stroke, stroke_fill=stroke_fill)
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def sticker_img(text, size, bg, fg=K.INK, weight='xb', pad=(30, 16), radius=26):
    key = ('s', text, size, bg, fg, weight)
    if key not in CACHE:
        im = Image.new('RGBA', (1300, 300), (0, 0, 0, 0))
        box = K.sticker(im, 650, 150, text, K.font(size, weight), bg, fg, pad=pad, radius=radius)
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


# ---------------------------------------------------------------- заголовок
BADGE_W = 214                                      # ширина стикера «ЧАСТЬ 2» с промежутком


def title_imgs():
    if 'title' not in CACHE:
        out = []
        for text, size, fill, room in ((TL.TITLE[0], 100, K.SUN, 980), (TL.TITLE[1], 72, WHITE, 960 - BADGE_W)):
            f = K.font(size)
            while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) + 3 * len(text) > room:
                size -= 2; f = K.font(size)
            a = Image.new('RGBA', (1400, 260), (0, 0, 0, 0))
            K.tracked(a, (700, 30), text, f, fill, K.INK, 6, track=3, shadow=((35, 41, 44), (0, 12)))
            out.append(a.crop(a.getbbox()))
        CACHE['title'] = out
    return CACHE['title']


def title_layout():
    """Строка 2 сдвинута влево, справа от неё — стикер «ЧАСТЬ 2» (без наслоений)."""
    a, b = title_imgs(); badge = sticker_img(TL.BADGE, 46, K.LIME, K.INK, 'black', pad=(24, 12), radius=22)
    gap = 26
    total = b.width + gap + badge.width
    x0 = 540 - total / 2
    return dict(a=(540, TL.TITLE_Y[0] + a.height / 2), b=(x0 + b.width / 2, TL.TITLE_Y[1] + b.height / 2),
                badge=(x0 + b.width + gap + badge.width / 2, TL.TITLE_Y[1] + b.height / 2 - 4), badge_img=badge)


# ---------------------------------------------------------------- подписи сетки
def label_img(c):
    key = ('lbl', c)
    if key not in CACHE:
        k = M.ORDER[c - 1]
        CACHE[key] = text_img(f'{c}. {M.NAMES[k]}', 38, 'xb', K.INK, maxw=TL.CELL_W - 10, minsize=28)
    return CACHE[key]


def chip_img(text, size=28):
    key = ('chip', text, size)
    if key not in CACHE:
        f = K.font(size, 'xb')
        tw = ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f)
        hh = int(size * 1.5)
        im = Image.new('RGBA', (int(tw) + 60, hh + 30), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 12, tw + 40, 12 + hh), hh // 2, fill=(0, 0, 0, 40))
        im = im.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 8, tw + 38, 8 + hh), hh // 2, fill=K.SUN)
        d.text((22, 8 + hh / 2), text, font=f, fill=K.INK, anchor='lm')
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def pill_img(n, active):
    key = ('pill', n, active)
    if key not in CACHE:
        r = 34; im = Image.new('RGBA', (2 * r + 20, 2 * r + 24), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.ellipse((12, 16, 12 + 2 * r, 16 + 2 * r), fill=(0, 0, 0, 55))
        im = im.filter(ImageFilter.GaussianBlur(3)); d = ImageDraw.Draw(im)
        d.ellipse((10, 10, 10 + 2 * r, 10 + 2 * r), fill=K.SUN if active else WHITE)
        d.text((10 + r, 10 + r), str(n), font=K.font(36, 'black'), fill=K.INK, anchor='mm')
        CACHE[key] = im
    return CACHE[key]


def card_img():
    if 'card' not in CACHE:
        im = K.bg_studio().convert('RGBA')
        im = Image.alpha_composite(im, Image.new('RGBA', im.size, (255, 255, 255, 90)))
        lg = K.logo_round(size=470)
        sh = Image.new('RGBA', (560, 560), (0, 0, 0, 0)); ImageDraw.Draw(sh).ellipse((45, 60, 515, 530), fill=(30, 40, 60, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        im.alpha_composite(sh, (540 - 280, 740 - 245)); im.alpha_composite(lg, (540 - 235, 740 - 235))
        K.outlined(im, (540, 1080), 'Больше механизмов —', K.font(70, 'xb'), K.INK, K.INK, 0)
        K.tracked(im, (540, 1180), 'legobot.ru', K.font(124), WHITE, K.LEAF, 7, track=4, shadow=((40, 90, 30), (0, 10)))
        st = sticker_img('Часть 1 — в профиле', 50, WHITE, K.INK, 'xb')
        paste_scaled(im, st, 540, 1400, 1.0, rot=1.5)
        CACHE['card'] = im
    return CACHE['card']


# ---------------------------------------------------------------- плашки
def plate(frames, c, i):
    key = (c, i)
    if key in PLATES:
        return PLATES[key]
    p = os.path.join(frames, f'c{c}', f'f{i + 1:04d}.png')
    pl = Image.open(p).convert('RGBA')
    if pl.size != (TL.PLATE_W, TL.PLATE_H):
        pl = pl.resize((TL.PLATE_W, TL.PLATE_H), Image.LANCZOS)
    pl = K.soften_plate(pl, feather=110)
    a = np.asarray(pl.split()[-1], float)
    h, w = a.shape; x = np.arange(w); y = np.arange(h)
    fx = np.clip(np.minimum(x, w - 1 - x) / 160.0, 0, 1); fy = np.clip((h - 1 - y) / 90.0, 0, 1)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    pl.putalpha(Image.fromarray((a * fx[None, :] * fy[:, None]).astype(np.uint8)))
    if len(PLATES) > 24:
        PLATES.clear()
    PLATES[key] = pl
    return pl


def grid_rect(c):
    x0, y0 = TL.cell_xy(c); return np.array([x0 + TL.CELL_W / 2, y0 + TL.CELL_H / 2, TL.CELL_W, TL.CELL_H], float)


BIG = np.array([540, TL.BIG_CY, TL.BIG_W, TL.BIG_H], float)


def pill_xy(c):
    return 540 + (c - 4.5) * 104, TL.PILL_Y


def pill_rect(c):
    x, y = pill_xy(c); return np.array([x, y, 96, 48], float)


def lerp(a, b, u):
    return a + (b - a) * u


def cell_state(c, t):
    """(прямоугольник плашки cx, cy, w, h; прозрачность; видимость подписей сетки 0…1)."""
    g = grid_rect(c)
    if t < TL.SOLO0:
        return g, 1.0, 1.0
    if t < TL.T_BACK:
        k = TL.solo_index(t); u = (t - (TL.SOLO0 + (k - 1) * TL.SOLO_D)) / TL.SWAP
        e = TL.ease_io(u)
        if k == 1 and u < 1 and c != 1:                     # сетка → ряд номеров
            return lerp(g, pill_rect(c), e), (1 - e) ** 2, max(0.0, 1 - 2.5 * e)
        if c == k:
            if u >= 1: return BIG, 1.0, 0.0
            src, a0 = (g, 1.0) if k == 1 else (pill_rect(c), 0.0)
            return lerp(src, BIG, e), lerp(a0, 1.0, min(1, e * 1.6)), max(0.0, 1 - 2.5 * e) if k == 1 else 0.0
        if c == k - 1 and u < 1:                            # крупно → в свой номер
            return lerp(BIG, pill_rect(c), e), 1 - e, 0.0
        return pill_rect(c), 0.0, 0.0
    u = (t - TL.T_BACK) / TL.SWAP
    if u < 1:
        e = TL.ease_io(u)
        if c == 8:
            return lerp(BIG, g, e), 1.0, max(0.0, (e - 0.6) / 0.4)
        return lerp(pill_rect(c), g, e), min(1.0, e * 1.6), max(0.0, (e - 0.6) / 0.4)
    return g, 1.0, 1.0


def needed(c, i):
    """Нужна ли плашка ячейки c в кадре i (для рендера только нужных кадров)."""
    t = i / TL.FPS
    if t >= TL.T_CARD + TL.CARD_FADE + 0.05:
        return False
    for dt in (0.0, 1.0 / TL.FPS):
        _, a, _ = cell_state(c, max(0.0, t - dt))
        if a > 0.004:
            return True
    return False


# ---------------------------------------------------------------- соло: тексты
def solo_texts(img, k, t):
    S = TL.SOLO0 + (k - 1) * TL.SOLO_D
    u = t - S
    end = TL.SOLO_D + 0.12
    if u < TL.SWAP * 0.7 or u > end:
        return
    fade = 1.0 if u < TL.SOLO_D else max(0.0, 1 - (u - TL.SOLO_D) / 0.12)
    key = M.ORDER[k - 1]
    x0, y0 = BIG[0] - BIG[2] / 2, BIG[1] - BIG[3] / 2
    t0 = TL.SWAP * 0.7
    ch = chip_img(M.KITS[key], 34)
    paste_scaled(img, ch, x0 + 44 + ch.width / 2, y0 + 14 + ch.height / 2, pop((u - t0) / 0.35), fade)
    cnt = sticker_img(f'{k} / 8', 34, K.INK, WHITE, 'black', pad=(20, 10), radius=20)
    paste_scaled(img, cnt, BIG[0] + BIG[2] / 2 - 44 - cnt.width / 2, y0 + 16 + cnt.height / 2, pop((u - t0) / 0.35), fade)
    name = text_img(M.NAMES[key], 84, 'black', K.INK, maxw=980)
    paste_scaled(img, name, 540, 1046, pop((u - t0 - 0.05) / 0.35), fade)
    what = sticker_img(M.WHAT[key], 50, K.LIME, K.INK, 'xb')
    paste_scaled(img, what, 540, 1152, pop((u - t0 - 0.16) / 0.35), fade, rot=-1.2)
    where = sticker_img('Где: ' + M.WHERE[key], 46, WHITE, K.INK, 'xb')
    paste_scaled(img, where, 540, 1256, pop((u - t0 - 0.28) / 0.35), fade, rot=1.0)


def pills(img, t):
    if t < TL.SOLO0 or t > TL.T_BACK + TL.SWAP:
        return
    if t < TL.SOLO0 + TL.SWAP:
        a = TL.ease_io((t - TL.SOLO0) / TL.SWAP)
    elif t > TL.T_BACK:
        a = 1 - TL.ease_io((t - TL.T_BACK) / TL.SWAP)
    else:
        a = 1.0
    k = TL.solo_index(min(t, TL.T_BACK - 1e-3))
    for c in range(1, 9):
        x, y = pill_xy(c)
        act = c == k
        s = 1.0
        if act:
            u = (t - (TL.SOLO0 + (k - 1) * TL.SOLO_D)) / 0.3
            s = 1.0 + 0.12 * math.sin(math.pi * min(1, max(0, u))) if u < 1 else 1.0
        paste_scaled(img, pill_img(c, act), x, y, s, a)


# ---------------------------------------------------------------- кадр
def frame(i, frames, rgba=False):
    t = i / TL.FPS
    img = Image.new('RGBA', BG.size, (0, 0, 0, 0)) if rgba else BG.copy()
    if t < TL.T_CARD + TL.CARD_FADE:
        pills(img, t)
        order = list(range(1, 9))
        k = TL.solo_index(t)
        if k:                                       # крупная плашка — поверх остальных
            order.remove(k); order.append(k)
        if t >= TL.T_BACK:
            order.remove(8); order.append(8)
        for c in order:
            r, a, la = cell_state(c, t)
            if a <= 0.004:
                continue
            s = pulse((t - TL.POP0 - TL.POP_STEP * (c - 1)) / 0.35) if t < TL.SOLO0 else 1.0
            pl = plate(frames, c, i)
            paste_scaled(img, pl, r[0], r[1], s, a, w=r[2], h=r[3])
            if la > 0.01:
                g = grid_rect(c); sc = r[2] / g[2] * s
                lb = label_img(c)
                paste_scaled(img, lb, r[0], r[1] + (TL.CELL_H / 2 + TL.LABEL_DY + lb.height / 2) * sc, sc, la)
                ch = chip_img(M.KITS[M.ORDER[c - 1]])
                paste_scaled(img, ch, r[0] - (TL.CELL_W / 2 - 22 - ch.width / 2) * sc, r[1] - (TL.CELL_H / 2 - 4 - ch.height / 2) * sc, sc, la)
        if k:
            solo_texts(img, k, t)
            if k > 1:
                solo_texts(img, k - 1, t)
        elif TL.T_BACK <= t < TL.T_BACK + 0.2:
            solo_texts(img, 8, t)
        L = title_layout(); a, b = title_imgs()
        paste_scaled(img, a, *L['a'], pulse((t - 0.02) / 0.35, 0.05))
        paste_scaled(img, b, *L['b'], pulse((t - 0.2) / 0.35, 0.05))
        paste_scaled(img, L['badge_img'], *L['badge'], pulse((t - 0.34) / 0.35, 0.08), rot=-4)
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
        Image.open(os.path.join(out, 'o0000.png')).convert('RGB').save(os.path.join(out, '..', 'cover.jpg'), quality=93)
