"""«Мотор по кругу — качает вверх-вниз» (SPIKE Prime): сборка кадров рилса 1080×1920.
Фон «Студия», плашка модели из Blender (с мягкой тенью), заголовок-хук, 3D-стрелки поверх механизма,
подписи-стикеры в безопасной зоне 9:16 и финальная карточка legobot.ru.
  python overlay.py <plates_dir> <out_dir> [15,95,145,225,325]
  python overlay.py --map <map_plate.png> <out_map.png>
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'elki'))
import timeline as TL, pump_model as M, reelkit as K

BG = K.bg_studio().convert('RGBA')
RED = (236, 72, 58)
GREEN = (43, 182, 115)
PURPLE = (142, 68, 173)
BLUE = (30, 136, 229)
CACHE = {}


# мягкий фейд низа плашки (160 px): тень под стендом никогда не лезет пятном на нижний стикер
_u = np.clip((TL.PLATE_H - 1 - np.arange(TL.PLATE_H)) / 160.0, 0.0, 1.0)
BOTTOM_FADE = np.repeat((_u * _u * (3.0 - 2.0 * _u))[:, None], TL.PLATE_W, axis=1)


def pop(u):
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return 1.0 + 0.08 * math.sin(u * math.pi) if u > 0.55 else TL.ease_out(u / 0.55) * 1.04


def fade(t, t0, t1, d=0.28):
    return float(np.clip(min((t - t0) / d, (t1 - t) / d), 0.0, 1.0))


def paste_scaled(img, src, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0.01:
        return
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
            K.sticker(im, 540, 300, text, K.font(52, 'black'), K.LIME, K.INK, pad=(34, 22), radius=30, tilt=0.8)
        elif style == 'sun':
            K.sticker(im, 540, 300, text, K.font(52, 'black'), K.SUN, K.INK, pad=(34, 20), radius=28, tilt=-1.0)
        elif style == 'sun_r':
            K.sticker(im, 540, 300, text, K.font(52, 'black'), K.SUN, K.INK, pad=(34, 20), radius=28, tilt=1.0)
        elif style == 'chip':
            K.sticker(im, 540, 300, text, K.font(46, 'black'), K.SUN, K.INK, pad=(30, 18), radius=26, tilt=0)
        elif style == 'white_sm':
            K.sticker(im, 540, 300, text, K.font(48, 'xb'), (255, 255, 255), K.INK, pad=(32, 16), radius=24, tilt=0)
        else:
            K.sticker(im, 540, 300, text, K.font(46, 'xb'), (255, 255, 255), K.INK, pad=(34, 18), radius=26, tilt=-0.8)
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def title_imgs():
    if 'title' not in CACHE:
        out = []
        for text, size, fill in ((TL.TITLE[0], 96, (255, 255, 255)), (TL.TITLE[1], 104, K.SUN)):
            f = K.font(size)
            while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) + 3 * len(text) > 990:
                size -= 2
                f = K.font(size)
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
        sh = Image.new('RGBA', (560, 560), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((45, 60, 515, 530), fill=(30, 40, 60, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        im.alpha_composite(sh, (540 - 280, 760 - 245))
        im.alpha_composite(lg, (540 - 235, 760 - 235))
        K.outlined(im, (540, 1100), 'Больше механизмов —', K.font(70, 'xb'), K.INK, K.INK, 0)
        K.tracked(im, (540, 1200), 'legobot.ru', K.font(124), (255, 255, 255), K.LEAF, 7, track=4, shadow=((40, 90, 30), (0, 10)))
        CACHE['card'] = im
    return CACHE['card']


def _arrowhead(d, tip, direction, col, size=28, outline=True):
    v = np.asarray(direction, float)
    nrm = np.linalg.norm(v)
    if nrm < 1e-6:
        return
    v /= nrm
    n = np.array([-v[1], v[0]])
    a = np.asarray(tip, float)
    if outline:
        d.polygon([tuple(a + v * 5), tuple(a - v * (size + 4) + n * (size * 0.72 + 4)),
                   tuple(a - v * (size + 4) - n * (size * 0.72 + 4))], fill=(255, 255, 255, 255))
    d.polygon([tuple(a), tuple(a - v * size + n * size * 0.65),
               tuple(a - v * size - n * size * 0.65)], fill=col + (255,))


def _dashed(d, pts, col, w=8, on=2):
    for k in range(len(pts) - 1):
        if (k // on) % 2 == 0:
            d.line([tuple(pts[k]), tuple(pts[k + 1])], fill=(255, 255, 255, 220), width=w + 5)
            d.line([tuple(pts[k]), tuple(pts[k + 1])], fill=col + (255,), width=w)


def _curved_arrow(d, pts, col, w=10, both=False, size=28):
    seq = [tuple(p) for p in pts]
    d.line(seq, fill=(255, 255, 255, 235), width=w + 7, joint='curve')
    d.line(seq, fill=col + (255,), width=w, joint='curve')
    if len(pts) >= 4:
        _arrowhead(d, pts[-1], pts[-1] - pts[-4], col, size=size)
        if both:
            _arrowhead(d, pts[0], pts[0] - pts[3], col, size=size)


def draw_overlays(img, t, th):
    Pp, J, head, phi = M.kinematics(th)
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    Z_OV = 8.0                                  # чуть перед слоем шатуна/штанги

    # 1) 2.2–5.5 с: окружность кривошипа + стрелка вращения + точка пальца
    al_c = fade(t, TL.T_ZOOM0 + 0.1, TL.T_OUT0 + 0.2, 0.35)
    if al_c > 0.01:
        lc = Image.new('RGBA', img.size, (0, 0, 0, 0))
        dc = ImageDraw.Draw(lc)
        ang = np.radians(np.arange(0, 361, 6))
        pts3 = np.c_[M.O2[0] + M.R_CRANK * np.cos(ang), M.O2[1] - M.R_CRANK * np.sin(ang), np.full_like(ang, Z_OV)]
        pts2 = TL.screen(pts3, t)
        n = max(2, int(len(pts2) * min(1.0, (t - TL.T_ZOOM0) / 0.8)))
        _dashed(dc, pts2[:n], RED, w=7, on=2)
        # дуга направления вращения маховика (чуть снаружи шкива 4185a радиуса 30 LDU)
        r_arc = 38.0
        aa = th + np.radians(np.linspace(15, 115, 24))
        pa = TL.screen(np.c_[M.O2[0] + r_arc * np.cos(aa), M.O2[1] - r_arc * np.sin(aa), np.full_like(aa, Z_OV)], t)
        _curved_arrow(dc, pa, RED, w=9, size=26)
        # яркая точка пальца кривошипа
        cp = TL.screen([[Pp[0], Pp[1], Z_OV]], t)[0]
        dc.ellipse((cp[0] - 13, cp[1] - 13, cp[0] + 13, cp[1] + 13),
                   fill=RED + (255,), outline=(255, 255, 255, 255), width=4)
        if al_c < 1:
            lc.putalpha(lc.split()[-1].point(lambda v: int(v * al_c)))
        lay.alpha_composite(lc)

    # 2) 3.8–5.5 с: зелёная стрелка вдоль шатуна (правее шатуна на 24 LDU)
    al_r = fade(t, TL.T_ROD, TL.T_OUT0 + 0.2, 0.3)
    if al_r > 0.01:
        lr = Image.new('RGBA', img.size, (0, 0, 0, 0))
        dr = ImageDraw.Draw(lr)
        u = J - Pp
        u /= np.linalg.norm(u)
        off = np.array([26.0, 0.0])
        p1 = Pp + u * 18.0 + off
        p2 = J - u * 18.0 + off
        s_rod = TL.screen([[p1[0], p1[1], Z_OV], [p2[0], p2[1], Z_OV]], t)
        # интерполируем 6 точек, чтобы _curved_arrow отработала двустороннюю стрелку
        s6 = np.linspace(s_rod[0], s_rod[1], 6)
        _curved_arrow(dr, s6, GREEN, w=9, both=True, size=26)
        if al_r < 1:
            lr.putalpha(lr.split()[-1].point(lambda v: int(v * al_r)))
        lay.alpha_composite(lr)

    # 3) 5.5–9.2 с: фиолетовая дуга качания балансира + голубая стрелка хода штанги слева
    al_b = fade(t, TL.T_OUT0 + 0.3, TL.T_WHERE + 0.2, 0.35)
    if al_b > 0.01:
        lb = Image.new('RGBA', img.size, (0, 0, 0, 0))
        db = ImageDraw.Draw(lb)
        # фиолетовая дуга у правого плеча балансира
        r_b = 92.0
        bb = np.radians(np.linspace(-26, 26, 24))
        pb = TL.screen(np.c_[M.O4[0] + r_b * np.cos(bb), M.O4[1] + r_b * np.sin(bb), np.full_like(bb, Z_OV)], t)
        _curved_arrow(db, pb, PURPLE, w=9, both=True, size=24)
        # голубая двусторонняя вертикальная стрелка слева — точно по диапазону хода штанги и поршня
        x_st = -168.0
        ps = TL.screen([[x_st, -215.0, Z_OV], [x_st, -65.0, Z_OV]], t)
        s6 = np.linspace(ps[0], ps[1], 6)
        _curved_arrow(db, s6, BLUE, w=9, both=True, size=26)
        if al_b < 1:
            lb.putalpha(lb.split()[-1].point(lambda v: int(v * al_b)))
        lay.alpha_composite(lb)

    img.alpha_composite(lay)


def draw_captions(img, t):
    # 0.0–2.2: вводная подпись
    if t < TL.T_ZOOM0 + 0.25:
        paste_scaled(img, sticker_img('Один мотор · набор SPIKE Prime', 'white'),
                     540, 1435, pop((t - 0.3) / 0.35), fade(t, 0.0, TL.T_ZOOM0 + 0.25, 0.2))
    # 2.2–3.8: кривошип
    if TL.T_ZOOM0 <= t < TL.T_ROD + 0.25:
        paste_scaled(img, sticker_img('Кривошип крутится по кругу', 'sun'),
                     540, 1445, pop((t - TL.T_ZOOM0) / 0.32), fade(t, TL.T_ZOOM0, TL.T_ROD + 0.25, 0.25))
    # 3.8–5.5: шатун
    if TL.T_ROD <= t < TL.T_OUT0 + 0.25:
        paste_scaled(img, sticker_img('Шатун толкает балансир', 'sun_r'),
                     540, 1445, pop((t - TL.T_ROD) / 0.32), fade(t, TL.T_ROD, TL.T_OUT0 + 0.25, 0.25))
    # 5.5–9.2: название механизма
    if TL.T_OUT0 <= t < TL.T_WHERE + 0.25:
        paste_scaled(img, sticker_img('Кривошипно-коромысловый\nмеханизм', 'big'),
                     540, 1440, pop((t - TL.T_OUT0 - 0.1) / 0.35), fade(t, TL.T_OUT0, TL.T_WHERE + 0.25, 0.25))
    # 9.2–11.8: «Где в жизни?» + 3 чипа
    if TL.T_WHERE <= t < TL.T_CARD + TL.CARD_FADE:
        al = fade(t, TL.T_WHERE, TL.T_CARD + 0.35, 0.25)
        paste_scaled(img, sticker_img('Где в жизни?', 'white_sm'), 540, 1320, pop((t - TL.T_WHERE) / 0.3), al)
        chips = [
            (TL.T_WHERE + 0.35, 'Нефтекачалка', 300, 1445),
            (TL.T_WHERE + 0.72, 'Дворники авто', 780, 1445),
            (TL.T_WHERE + 1.10, 'Швейная машинка', 540, 1570),
        ]
        for t0, txt, cx, cy in chips:
            if t >= t0:
                paste_scaled(img, sticker_img(txt, 'chip'), cx, cy, pop((t - t0) / 0.3), al)


def frame(i, plates):
    t = i / TL.FPS
    img = BG.copy()
    if t < TL.T_CARD + TL.CARD_FADE:
        th = TL.motor_angle(t)
        pl = Image.open(os.path.join(plates, f'f{i + 1:04d}.png')).convert('RGBA')
        if pl.size != (TL.PLATE_W, TL.PLATE_H):
            pl = pl.resize((TL.PLATE_W, TL.PLATE_H), Image.LANCZOS)
        pl = K.soften_plate(pl)
        pl.putalpha(Image.fromarray((np.asarray(pl.split()[-1], float) * BOTTOM_FADE).astype(np.uint8)))
        img.alpha_composite(pl, (int(round(TL.PLATE_X0)), TL.MY))
        draw_overlays(img, t, th)
        a, b = title_imgs()
        paste_scaled(img, a, 540, 175 + a.height / 2, pop(t / 0.35))
        paste_scaled(img, b, 540, 296 + b.height / 2, pop((t - 0.16) / 0.35))
        draw_captions(img, t)
    if t >= TL.T_CARD:
        c = card_img()
        u = min(1.0, (t - TL.T_CARD) / TL.CARD_FADE)
        if u < 1:
            c = c.copy()
            c.putalpha(c.split()[-1].point(lambda v: int(v * u)))
        img.alpha_composite(c)
    return img.convert('RGB')


def compose_map(plate_path, out_path):
    """Карта движения 1080×1920 с цветной легендой всех 5 групп для согласования."""
    img = BG.copy()
    pl = Image.open(plate_path).convert('RGBA')
    img.alpha_composite(K.soften_plate(pl), (0, TL.MY))
    K.outlined(img, (540, 165), 'КАРТА ДВИЖЕНИЯ', K.font(82, 'black'), K.INK, (255, 255, 255), 5)
    K.outlined(img, (540, 265), 'SPIKE Prime 45678 · кривошипно-коромысловый', K.font(38, 'b'), K.INK, K.INK, 0)
    legend = [
        ('#B2B8BF', 'Рама (неподвижна): стенки 11×19, стойки, мотор, устье'),
        ('#F28C28', 'Кривошип (360°): ротор, ось 4L, маховик 4185, шарнир'),
        ('#2BB673', 'Шатун (плоское движение): чёрная тяга 1×6'),
        ('#8E44AD', 'Балансир (качается ±19,5°): балка 1×11, плечи 3 : 7'),
        ('#1E88E5', 'Шток + поршень (ход 4,7 шипа): ось 5L + цилиндр Ø2×2'),
    ]
    d = ImageDraw.Draw(img)
    f_leg = K.font(30, 'b')
    y0 = 1360
    for idx, (hx, txt) in enumerate(legend):
        y = y0 + idx * 72
        col = tuple(int(hx[j:j + 2], 16) for j in (1, 3, 5)) + (255,)
        d.rounded_rectangle((65, y, 1015, y + 58), 16, fill=(255, 255, 255, 235))
        d.rounded_rectangle((82, y + 11, 118, y + 47), 10, fill=col, outline=K.INK + (255,), width=2)
        d.text((136, y + 12), txt, font=f_leg, fill=K.INK + (255,))
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    img.convert('RGB').save(out_path)
    print('saved map:', out_path)


if __name__ == '__main__':
    if sys.argv[1] == '--map':
        compose_map(sys.argv[2], sys.argv[3])
        sys.exit(0)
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
        # обложка рилса — кадр на общем плане с дугой качания и лаймовым стикером (t = 7.4 с -> кадр 222)
        cov = int(7.4 * TL.FPS)
        Image.open(os.path.join(out, f'o{cov:04d}.png')).convert('RGB').save(os.path.join(out, '..', 'cover.jpg'), quality=94)
