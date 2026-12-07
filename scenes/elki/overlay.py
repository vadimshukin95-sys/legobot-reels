"""«+1 шестерёнка = другая сторона»: сборка кадров рилса. Фон «Студия», плашка модели из Blender, заголовок-хук,
подписи передач, красные стрелки направления вокруг ёлок, счётчики оборотов, вывод, «паразитная шестерня»,
финальная карточка legobot.ru. Только объяснение, без вопросов к зрителю.
python overlay.py <папка плашек f0001.png…> <папка вывода o0000.png…> [номера кадров через запятую]"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import timeline as TL, reelkit as K, elki_model as M

BG = K.bg_studio().convert('RGBA')
RED = (236, 72, 58)
CACHE = {}
SKIRT_Y = -246.0
# низ плашки плавно гаснет: на крупном плане основание обрезано краем плашки — без жёсткой линии
_ph = int(round(TL.PLATE_H * TL.PLATE_S)); _pw = int(round(TL.PLATE_W * TL.PLATE_S))
_u = np.clip((_ph - 1 - np.arange(_ph)) / 150.0, 0, 1)
BOTTOM_FADE = np.repeat((_u * _u * (3 - 2 * _u))[:, None], _pw, axis=1)
ARROW_R = 54.0


def pop(u):
    if u <= 0: return 0
    if u >= 1: return 1
    return 1 + 0.08 * math.sin(u * math.pi) if u > 0.55 else TL.ease_out(u / 0.55) * 1.04


def fade(t, t0, t1, d=0.3):
    """Прозрачность элемента, который живёт с t0 до t1 (появление и уход за d)."""
    return float(np.clip(min((t - t0) / d, (t1 - t) / d), 0, 1))


def paste_scaled(img, src, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0.01: return
    w, h = max(1, int(src.width * s)), max(1, int(src.height * s))
    im = src.resize((w, h), Image.LANCZOS)
    if alpha < 1:
        im.putalpha(im.split()[-1].point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(cx - w / 2), int(cy - h / 2)))


def sticker_img(text, style):
    key = ('st', text, style)
    if key not in CACHE:
        im = Image.new('RGBA', (1080, 600), (0, 0, 0, 0))
        if style == 'big':
            K.sticker(im, 540, 300, text, K.font(52, 'black'), K.LIME, K.INK, pad=(34, 20), radius=30, tilt=1)
        elif style == 'sun':
            K.sticker(im, 540, 300, text, K.font(56, 'black'), K.SUN, K.INK, pad=(36, 20), radius=28, tilt=-1.2)
        elif style == 'sun_r':
            K.sticker(im, 540, 300, text, K.font(56, 'black'), K.SUN, K.INK, pad=(36, 20), radius=28, tilt=1.2)
        elif style == 'chip':
            K.sticker(im, 540, 300, text, K.font(72, 'black'), (255, 255, 255), K.INK, pad=(34, 10), radius=28)
        elif style == 'chip_on':
            K.sticker(im, 540, 300, text, K.font(72, 'black'), K.LIME, K.INK, pad=(34, 10), radius=28)
        else:
            K.sticker(im, 540, 300, text, K.font(48, 'xb'), (255, 255, 255), K.INK, tilt=-1)
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def title_imgs():
    if 'title' not in CACHE:
        out = []
        for text, size, fill in ((TL.TITLE[0], 96, (255, 255, 255)), (TL.TITLE[1], 112, K.SUN)):
            f = K.font(size)
            while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) + 3 * len(text) > 1000:
                size -= 2; f = K.font(size)
            a = Image.new('RGBA', (1400, 240), (0, 0, 0, 0))
            K.tracked(a, (700, 30), text, f, fill, K.INK, 6, track=3, shadow=((35, 41, 44), (0, 12)))
            out.append(a.crop(a.getbbox()))
        CACHE['title'] = out
    return CACHE['title']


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


def turns_word(n):
    if n % 10 == 1 and n % 100 != 11: return 'оборот'
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14): return 'оборота'
    return 'оборотов'


def arc_layer(t, x_tree, direction, alpha):
    """Красная стрелка по передней половине юбки ёлки; direction +1 — угол растёт (как rot_y), -1 — убывает."""
    L = Image.new('RGBA', (K.W, K.H), (0, 0, 0, 0))
    if alpha <= 0.01: return L
    a0, a1 = np.radians(35), np.radians(145)
    al = np.linspace(a0, a1, 40)
    pts3 = np.c_[x_tree + ARROW_R * np.cos(al), np.full_like(al, SKIRT_Y + 4), -ARROW_R * np.sin(al)]
    s = TL.screen(pts3, t)
    if direction < 0:
        s = s[::-1]
    d = ImageDraw.Draw(L)
    seq = [tuple(p) for p in s[:-3]]
    d.line(seq, fill=(255, 255, 255, 255), width=17, joint='curve')
    d.line(seq, fill=RED + (255,), width=10, joint='curve')
    tip = s[-1]; back = s[-4]
    v = tip - back; v /= np.linalg.norm(v); n = np.array([-v[1], v[0]])
    tri = [tuple(tip + v * 8), tuple(tip - v * 26 + n * 18), tuple(tip - v * 26 - n * 18)]
    d.polygon([tuple(tip + v * 12), tuple(tip - v * 30 + n * 23), tuple(tip - v * 30 - n * 23)], fill=(255, 255, 255, 255))
    d.polygon(tri, fill=RED + (255,))
    if alpha < 1:
        L.putalpha(L.split()[-1].point(lambda v_: int(v_ * alpha)))
    return L


def pointer(img, start, end, alpha):
    if alpha <= 0.01: return
    L = Image.new('RGBA', (K.W, K.H), (0, 0, 0, 0)); d = ImageDraw.Draw(L)
    s, e = np.array(start, float), np.array(end, float)
    v = e - s; v /= np.linalg.norm(v); n = np.array([-v[1], v[0]])
    e2 = e - v * 6
    d.line([tuple(s), tuple(e2 - v * 20)], fill=(255, 255, 255, 255), width=14)
    d.line([tuple(s), tuple(e2 - v * 20)], fill=RED + (255,), width=8)
    d.polygon([tuple(e2 + v * 4), tuple(e2 - v * 30 + n * 20), tuple(e2 - v * 30 - n * 20)], fill=(255, 255, 255, 255))
    d.polygon([tuple(e2), tuple(e2 - v * 26 + n * 15), tuple(e2 - v * 26 - n * 15)], fill=RED + (255,))
    if alpha < 1:
        L.putalpha(L.split()[-1].point(lambda v_: int(v_ * alpha)))
    img.alpha_composite(L)


def frame(i, plates):
    t = i / TL.FPS
    img = BG.copy()
    if t < TL.T_CARD + TL.CARD_FADE:
        pl = Image.open(os.path.join(plates, f'f{i + 1:04d}.png')).convert('RGBA')
        pw, ph = int(round(TL.PLATE_W * TL.PLATE_S)), int(round(TL.PLATE_H * TL.PLATE_S))
        if pl.size != (TL.PLATE_W, TL.PLATE_H):
            pl = pl.resize((TL.PLATE_W, TL.PLATE_H), Image.LANCZOS)
        pl = K.soften_plate(pl).resize((pw, ph), Image.LANCZOS)
        pl.putalpha(Image.fromarray((np.asarray(pl.split()[-1], float) * BOTTOM_FADE).astype(np.uint8)))
        img.alpha_composite(pl, (int(round(TL.PLATE_X0)), TL.MY))
        # стрелки направления: ёлка 1 — против мотора, ёлка 2 — по мотору
        aa = fade(t, TL.T_LBL0 + 0.2, TL.T_ARR1, 0.5)
        img.alpha_composite(arc_layer(t, M.X_A, -1, aa))
        img.alpha_composite(arc_layer(t, M.X_B, +1, aa))
        # заголовок
        a, b = title_imgs()
        paste_scaled(img, a, 540, 175 + a.height / 2, pop(t / 0.35))
        paste_scaled(img, b, 540, 296 + b.height / 2, pop((t - 0.18) / 0.35))
        # подписи передач у ёлок
        if TL.T_LBL0 <= t < TL.T_LBL1 + 0.3:
            al = fade(t, TL.T_LBL0, TL.T_LBL1 + 0.3)
            pa = TL.screen([(M.X_A - 10, -150, -60)], t)[0]; pb = TL.screen([(M.X_B + 10, -150, -60)], t)[0]
            sa = pop((t - TL.T_LBL0 - 0.3) / 0.35); sb = pop((t - TL.T_LBL0 - 0.6) / 0.35)
            paste_scaled(img, sticker_img('ёлка 1:\n24 → 8', 'sun'), min(max(pa[0], 210), 300), min(pa[1] + 100, 1330), sa, al)
            paste_scaled(img, sticker_img('ёлка 2:\n24 → 8 → 8', 'sun_r'), 740, min(pb[1] + 100, 1330), sb, al)
        # счётчики оборотов над ёлками
        if TL.T_CNT0 <= t < TL.T_CARD + TL.CARD_FADE:
            n = TL.tree_turns(t)
            al = fade(t, TL.T_CNT0, TL.T_CARD + 1, 0.3)
            for x, dx in ((M.X_A, -70), (M.X_B, 70)):
                p = TL.screen([(x + dx, -300, 0)], t)[0] + np.array([0, 50])
                if n == 0:
                    paste_scaled(img, sticker_img('0', 'chip'), p[0], p[1] - 50, pop((t - TL.T_CNT0) / 0.3), al)
                else:
                    t_tick = TL.T_CNT0
                    while TL.tree_turns(t_tick + 1 / 600) < n: t_tick += 1 / 600
                    st = 'chip_on' if t - t_tick < 0.35 else 'chip'
                    paste_scaled(img, sticker_img(str(n), st), p[0], p[1] - 50,
                                 pop(0.55 + (t - t_tick) / 0.3 * 0.45) if t - t_tick < 0.3 else 1.0, al)
        # нижние подписи — по одной на такт
        if t < TL.T_LBL0 + 0.3:
            paste_scaled(img, sticker_img('Один мотор — две ёлки', 'white'), 540, 1470, pop((t - 0.35) / 0.35),
                         fade(t, 0.0, TL.T_LBL0 + 0.3, 0.01))
        elif TL.T_CNT0 <= t < TL.T_SUM0 + 0.3:
            paste_scaled(img, sticker_img('Считаем обороты: поровну', 'white'), 540, 1470, pop((t - TL.T_CNT0) / 0.35),
                         fade(t, TL.T_CNT0, TL.T_SUM0 + 0.3))
        if t >= TL.T_SUM0:
            paste_scaled(img, sticker_img('Скорость та же.\nМеняется только направление', 'big'),
                         500, 1440, pop((t - TL.T_SUM0) / 0.35))
            al = fade(t, TL.T_SUM0 + 0.5, TL.T_ARR1, 0.4)
            g = TL.screen([(M.X_I, M.GEAR_Y, -12)], t)[0]
            sx, sy = 750, g[1] + 200
            pointer(img, (sx - 40, sy - 50), g + np.array([10, 18]), al)
            paste_scaled(img, sticker_img('паразитная\nшестерня', 'white'), sx, sy, pop((t - TL.T_SUM0 - 0.5) / 0.35), al)
    if t >= TL.T_CARD:
        c = card_img()
        u = min(1, (t - TL.T_CARD) / TL.CARD_FADE)
        if u < 1:
            c = c.copy(); c.putalpha(c.split()[-1].point(lambda v: int(v * u)))
        img.alpha_composite(c)
    return img.convert('RGB')


if __name__ == '__main__':
    plates, out = sys.argv[1], sys.argv[2]
    os.makedirs(out, exist_ok=True)
    if len(sys.argv) > 3:
        for i in map(int, sys.argv[3].split(',')):
            frame(i, plates).save(os.path.join(out, f'o{i:04d}.png'))
    else:
        for i in range(TL.FRAMES):
            frame(i, plates).save(os.path.join(out, f'o{i:04d}.png'))
            if i % 60 == 0:
                print('overlay', i, flush=True)
        cov = int(2.6 * TL.FPS)
        Image.open(os.path.join(out, f'o{cov:04d}.png')).convert('RGB').save(os.path.join(out, '..', 'cover.jpg'), quality=93)
