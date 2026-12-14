"""«Только 1 из 4 не заклинит»: сборка кадров 1080×1920 в фирменном стиле gears8b + 3D-стрелки как в pump/elki.
Чистый фон «Студия», модели прямо на фоне без коробок, строгий гротеск Inter,
3D-стрелки направлений и точки клина (×) в проекции камеры каждой ячейки, соло-разбор №2 и карточка legobot.ru.
python overlay.py <папка frames> <папка вывода> [кадры через запятую]
python overlay.py --map <папка frames> <out_map.png>
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'gears8b'))
import timeline as TL, klin4_model as M, reelkit as K

# На Linux Actions — ровно Inter из reelkit.py; на Windows в превью — строгий неогротеск Arial Black / Bold.
_WIN_FONTS = {
    'black': ['C:/Windows/Fonts/ariblk.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
    'xb':    ['C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/segoeuib.ttf'],
    'b':     ['C:/Windows/Fonts/arialbd.ttf', 'C:/Windows/Fonts/segoeuib.ttf'],
    'sb':    ['C:/Windows/Fonts/segoeuib.ttf', 'C:/Windows/Fonts/arialbd.ttf'],
    'r':     ['C:/Windows/Fonts/segoeui.ttf', 'C:/Windows/Fonts/arial.ttf'],
}
_ORIG_FONT = K.font


def safe_font(size, w='black'):
    try:
        return _ORIG_FONT(size, w)
    except SystemExit:
        for p in _WIN_FONTS.get(w, _WIN_FONTS['black']):
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
        return ImageFont.load_default()


K.font = safe_font

BG = K.bg_studio().convert('RGBA')
WHITE = (255, 255, 255)
CORAL = (229, 64, 56)
GREEN = (38, 178, 108)
BLUE = (30, 136, 229)
ORANGE = (242, 138, 26)
CACHE = {}
PLATES = {}


def pop(u):
    if u <= 0:
        return 0.0
    if u >= 1:
        return 1.0
    return TL.ease_out(u / 0.55) * 1.04 if u < 0.55 else 1.04 - 0.04 * TL.ease_io((u - 0.55) / 0.45)


def pulse(u, amp=0.05):
    if u <= 0 or u >= 1:
        return 1.0
    return 1.0 + amp * math.sin(math.pi * u) * (1.0 - 0.3 * u)


def fade(t, t0, t1, d=0.25):
    return float(np.clip(min((t - t0) / d, (t1 - t) / d), 0.0, 1.0))


def paste_scaled(img, src, cx, cy, s, alpha=1.0, w=None, h=None, rot=0.0):
    if s <= 0.01 or alpha <= 0.01:
        return
    w = w or src.width
    h = h or src.height
    W2, H2 = max(1, int(w * s)), max(1, int(h * s))
    im = src.resize((W2, H2), Image.LANCZOS)
    if rot:
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        im.putalpha(im.split()[-1].point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))


def text_img(text, size, weight='black', fill=K.INK, maxw=None, minsize=26):
    key = ('t', text, size, weight, fill, maxw)
    if key not in CACHE:
        f = K.font(size, weight)
        d = ImageDraw.Draw(Image.new('L', (1, 1)))
        while maxw and d.textlength(text, font=f) > maxw and size > minsize:
            size -= 2
            f = K.font(size, weight)
        im = Image.new('RGBA', (1400, size * 2), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((700, size // 3), text, font=f, fill=fill, anchor='ma')
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def sticker_img(text, size, bg, fg=K.INK, weight='xb', pad=(30, 16), radius=26):
    key = ('s', text, size, bg, fg, weight, pad, radius)
    if key not in CACHE:
        im = Image.new('RGBA', (1300, 300), (0, 0, 0, 0))
        K.sticker(im, 650, 150, text, K.font(size, weight), bg, fg, pad=pad, radius=radius)
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def title_imgs():
    if 'title' not in CACHE:
        out = []
        for text, size, fill in ((TL.TITLE[0], 102, K.SUN), (TL.TITLE[1], 86, WHITE)):
            f = K.font(size, 'black')
            while ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f) + 3 * len(text) > 980:
                size -= 2
                f = K.font(size, 'black')
            a = Image.new('RGBA', (1400, 260), (0, 0, 0, 0))
            K.tracked(a, (700, 30), text, f, fill, K.INK, 5, track=3, shadow=((35, 41, 44), (0, 10)))
            out.append(a.crop(a.getbbox()))
        CACHE['title'] = out
    return CACHE['title']


def pill_img(n, state='sun'):
    key = ('pill', n, state)
    if key not in CACHE:
        r = 32
        im = Image.new('RGBA', (2 * r + 20, 2 * r + 24), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse((12, 16, 12 + 2 * r, 16 + 2 * r), fill=(0, 0, 0, 48))
        im = im.filter(ImageFilter.GaussianBlur(3))
        d = ImageDraw.Draw(im)
        bg = K.SUN if state == 'sun' else (K.LIME if state == 'ok' else (WHITE if state == 'white' else CORAL))
        fg = WHITE if state == 'jam' else K.INK
        d.ellipse((10, 10, 10 + 2 * r, 10 + 2 * r), fill=bg)
        d.text((10 + r, 10 + r), str(n), font=K.font(34, 'black'), fill=fg, anchor='mm')
        CACHE[key] = im
    return CACHE[key]


def chip_img(text, bg=K.SUN, fg=K.INK, size=28):
    key = ('chip', text, bg, fg, size)
    if key not in CACHE:
        f = K.font(size, 'xb')
        tw = ImageDraw.Draw(Image.new('L', (1, 1))).textlength(text, font=f)
        hh = int(size * 1.55)
        im = Image.new('RGBA', (int(tw) + 64, hh + 28), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 12, tw + 44, 12 + hh), hh // 2, fill=(0, 0, 0, 38))
        im = im.filter(ImageFilter.GaussianBlur(3))
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((6, 8, tw + 42, 8 + hh), hh // 2, fill=bg)
        d.text((24, 8 + hh / 2), text, font=f, fill=fg, anchor='lm')
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def label_img(c):
    key = ('lbl', c)
    if key not in CACHE:
        k = M.ORDER[c - 1]
        CACHE[key] = text_img(f'{c}. {M.NAMES[k]}', 38, 'xb', K.INK, maxw=TL.CELL_W - 10, minsize=28)
    return CACHE[key]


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
        K.tracked(im, (540, 1200), 'legobot.ru', K.font(124, 'black'), WHITE, K.LEAF, 7, track=4, shadow=((40, 90, 30), (0, 10)))
        CACHE['card'] = im
    return CACHE['card']


# ---------------------------------------------------------------- 3D-стрелки и точки клина (как в pump/elki)
def _arrowhead(d, tip, direction, col, size=24):
    v = np.asarray(direction, float)
    nrm = np.linalg.norm(v)
    if nrm < 1e-6:
        return
    v /= nrm
    n = np.array([-v[1], v[0]])
    a = np.asarray(tip, float)
    d.polygon([tuple(a + v * 6), tuple(a - v * (size + 5) + n * (size * 0.72 + 5)),
               tuple(a - v * (size + 5) - n * (size * 0.72 + 5))], fill=(255, 255, 255, 255))
    d.polygon([tuple(a), tuple(a - v * size + n * size * 0.65),
               tuple(a - v * size - n * size * 0.65)], fill=col + (255,))


def _draw_arc_3d(d, cell, cx, cy, z, r, a0_deg, a1_deg, col, w=11, arrow=26):
    """Рисует 3D-дугу со стрелкой в плоскости XY в координатах плашки PLATE_W×PLATE_H."""
    aa = np.radians(np.linspace(a0_deg, a1_deg, 24))
    pts3 = np.c_[cx + r * np.cos(aa), cy - r * np.sin(aa), np.full_like(aa, z)]
    pts2 = TL.project_plate(cell, pts3)
    seq = [tuple(p) for p in pts2[:-2]]
    d.line(seq, fill=(255, 255, 255, 240), width=w + 8, joint='curve')
    d.line(seq, fill=col + (255,), width=w, joint='curve')
    _arrowhead(d, pts2[-1], pts2[-1] - pts2[-4], col, size=arrow)


def _draw_conflict_x(d, cell, pos3, scale=1.0, radius=26):
    """Красная круглая точка-маркер клина «×» с белой обводкой в 3D-точке упора зубьев."""
    pt = TL.project_plate(cell, [pos3])[0]
    x, y = float(pt[0]), float(pt[1])
    rr = radius * scale
    if rr < 4:
        return
    d.ellipse((x - rr - 5, y - rr - 5, x + rr + 5, y + rr + 5), fill=(255, 255, 255, 245))
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=CORAL + (255,))
    s = rr * 0.48
    lw = max(4, int(rr * 0.28))
    d.line([(x - s, y - s), (x + s, y + s)], fill=WHITE + (255,), width=lw)
    d.line([(x - s, y + s), (x + s, y - s)], fill=WHITE + (255,), width=lw)


def cell_arrows_layer(cell, t, is_big=False):
    """3D-инфографика для ячейки в координатах плашки PLATE_W×PLATE_H."""
    lay = Image.new('RGBA', (TL.PLATE_W, TL.PLATE_H), (0, 0, 0, 0))
    if t < 0.45:
        return lay
    d = ImageDraw.Draw(lay)
    k = M.ORDER[cell - 1]
    w_line = 11 if is_big else 14
    arr_sz = 26 if is_big else 32

    # 0.45..T_START: показываем красную дугу ведущего вала мотора в каждой ячейке
    if t < TL.T_START:
        al = fade(t, 0.45, TL.T_START + 0.2, 0.25) * (0.78 + 0.22 * math.sin((t - 0.45) * 7.0))
        if k in ('tri', 'sq4'):
            _draw_arc_3d(d, cell, -20, -62, -48, 28, 200, 105, CORAL, w=w_line, arrow=arr_sz)
        elif k == 'cross':
            _draw_arc_3d(d, cell, -20, -62, -58, 22, 210, 105, CORAL, w=w_line, arrow=arr_sz)
        elif k == 'worm':
            _draw_arc_3d(d, cell, 0, -62, -38, 29, 200, 105, CORAL, w=w_line, arrow=arr_sz)
        if al < 1.0:
            lay.putalpha(lay.split()[-1].point(lambda v: int(v * al)))
        return lay

    # t >= T_START: полная картина направлений и точек клина
    al = min(1.0, (t - TL.T_START) / 0.25)
    # Лёгкая пульсация точки клина при двух ударах мотора
    xpulse = 1.0 + 0.16 * max(0.0, math.sin((t - TL.T_START) * 10.0)) if t < TL.T_RESULT + 0.6 else 1.0

    if k == 'tri':
        pC_y = -62.0 - 60.0 * math.sin(math.pi / 3.0)
        _draw_arc_3d(d, cell, -20, -62, -48, 28, 200, 105, CORAL, w=w_line, arrow=arr_sz)          # A: по часовой
        _draw_arc_3d(d, cell, 40, -62, -48, 28, -20, 62, BLUE, w=w_line, arrow=arr_sz)             # B: против (в стык с C!)
        _draw_arc_3d(d, cell, 10, pC_y, -48, 28, 95, 185, BLUE, w=w_line, arrow=arr_sz)            # C: против (в стык с B!)
        _draw_conflict_x(d, cell, (25.0, (-62.0 + pC_y) / 2.0, -52.0), scale=xpulse, radius=32)
    elif k == 'sq4':
        # 4 чистые чередующиеся дуги + / − (на соло чуть плавно «дышат» в такт вращению)
        spin_off = math.degrees(M.work_angle(t)) * 0.0    # стрелки стоят на удобных секторах, не мешая друг другу
        _draw_arc_3d(d, cell, -20, -62, -48, 29, 215 - spin_off, 120 - spin_off, GREEN, w=w_line, arrow=arr_sz)
        _draw_arc_3d(d, cell, 40, -62, -48, 29, -35, 60, BLUE, w=w_line, arrow=arr_sz)
        _draw_arc_3d(d, cell, 40, -122, -48, 29, 130, 35, GREEN, w=w_line, arrow=arr_sz)
        _draw_arc_3d(d, cell, -20, -122, -48, 29, 145, 240, BLUE, w=w_line, arrow=arr_sz)
    elif k == 'cross':
        _draw_arc_3d(d, cell, -20, -62, -58, 22, 210, 105, CORAL, w=w_line, arrow=arr_sz)          # левый вал (мотор)
        _draw_arc_3d(d, cell, 20, -62, -58, 30, -35, 55, BLUE, w=w_line, arrow=arr_sz)             # передняя 24z (медл.)
        _draw_arc_3d(d, cell, 20, -62, -24, 24, -45, 65, ORANGE, w=w_line - 2, arrow=arr_sz - 4)   # задняя 8z (быстр.)
        _draw_conflict_x(d, cell, (20.0, -84.0, -31.0), scale=xpulse, radius=30)
    elif k == 'worm':
        _draw_arc_3d(d, cell, 0, -62, -38, 29, 200, 105, CORAL, w=w_line, arrow=arr_sz)            # ведущая 24z
        _draw_conflict_x(d, cell, (0.0, -92.0, -32.0), scale=xpulse, radius=32)                    # упор в червяк

    if al < 1.0:
        lay.putalpha(lay.split()[-1].point(lambda v: int(v * al)))
    return lay


def plate(frames, c, i):
    key = (c, i)
    if key in PLATES:
        return PLATES[key]
    p = os.path.join(frames, f'c{c}', f'f{i + 1:04d}.png')
    if not os.path.exists(p):
        p = os.path.join(frames, f'c{c}', 'f0001.png')
    pl = Image.open(p).convert('RGBA')
    if pl.size != (TL.PLATE_W, TL.PLATE_H):
        pl = pl.resize((TL.PLATE_W, TL.PLATE_H), Image.LANCZOS)
    pl = K.soften_plate(pl, feather=80)
    a = np.asarray(pl.split()[-1], float)
    h, w = a.shape
    x = np.arange(w); y = np.arange(h)
    fx = np.clip(np.minimum(x, w - 1 - x) / 95.0, 0, 1)
    fy = np.clip((h - 1 - y) / 65.0, 0, 1)
    fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy)
    pl.putalpha(Image.fromarray((a * fx[None, :] * fy[:, None]).astype(np.uint8)))
    if len(PLATES) > 20:
        PLATES.clear()
    PLATES[key] = pl
    return pl


def grid_rect(c):
    x0, y0 = TL.cell_xy(c)
    return np.array([x0 + TL.CELL_W / 2, y0 + TL.CELL_H / 2, TL.CELL_W, TL.CELL_H], float)


BIG = np.array([540.0, TL.BIG_CY, TL.BIG_W, TL.BIG_H], float)


def pill_xy(c):
    return 540.0 + (c - 2.5) * 124.0, TL.PILL_Y


def pill_rect(c):
    x, y = pill_xy(c)
    return np.array([x, y, 96.0, 80.0], float)


def lerp(a, b, u):
    return a + (b - a) * u


def cell_state(c, t):
    g = grid_rect(c)
    if t < TL.T_SOLO:
        return g, 1.0, 1.0
    u = min(1.0, (t - TL.T_SOLO) / TL.SWAP)
    e = TL.ease_io(u)
    if c == TL.WINNER:
        return lerp(g, BIG, e), 1.0, max(0.0, 1.0 - 2.5 * e)
    return lerp(g, pill_rect(c), e), max(0.0, (1.0 - e) ** 2), max(0.0, 1.0 - 2.5 * e)


def needed(c, i):
    t = i / TL.FPS
    if t >= TL.T_CARD + TL.CARD_FADE + 0.05:
        return False
    for dt in (0.0, 1.0 / TL.FPS):
        _, a, _ = cell_state(c, max(0.0, t - dt))
        if a > 0.004:
            return True
    return False


def render_frame(frames, i):
    t = i / TL.FPS
    im = BG.copy()

    if t < TL.T_CARD + TL.CARD_FADE:
        if t >= TL.T_SOLO:
            a_p = TL.ease_io((t - TL.T_SOLO) / TL.SWAP)
            for c in range(1, 5):
                px, py = pill_xy(c)
                act = c == TL.WINNER
                paste_scaled(im, pill_img(c, 'sun' if act else 'white'), px, py, 1.12 if act else 1.0, a_p)

        for c in (1, 3, 4, 2):
            r, a, la = cell_state(c, t)
            if a <= 0.004:
                continue
            k = M.ORDER[c - 1]
            is_ok = M.WORKS[k]
            s = pulse((t - TL.POP0 - TL.POP_STEP * (c - 1)) / 0.32) if t < TL.T_START else 1.0
            dim = 1.0
            if not is_ok and t >= TL.T_RESULT:
                u_dim = min(1.0, (t - TL.T_RESULT) / 0.30)
                dim = 1.0 - 0.36 * TL.ease_io(u_dim)

            # Комбинируем 3D-плашку с её точными 3D-стрелками и маркерами клина
            pl = plate(frames, c, i)
            arr = cell_arrows_layer(c, t, is_big=(r[2] > 650))
            # Стрелки и красный «×» остаются яркими даже на слегка приглушённой заклинившей модели!
            paste_scaled(im, pl, r[0], r[1], s, a * dim, w=r[2], h=r[3])
            paste_scaled(im, arr, r[0], r[1], s, a, w=r[2], h=r[3])

            if la > 0.01:
                g = grid_rect(c)
                sc = r[2] / g[2] * s
                p_state = 'sun' if t < TL.T_RESULT else ('ok' if is_ok else 'jam')
                nb = pill_img(c, p_state)
                nx = r[0] - (TL.CELL_W / 2 - 42) * sc
                ny = r[1] - (TL.CELL_H / 2 - 34) * sc
                paste_scaled(im, nb, nx, ny, sc, la)
                if t >= TL.T_RESULT:
                    u_r = (t - TL.T_RESULT) / 0.26
                    ch = chip_img('РАБОТАЕТ' if is_ok else 'КЛИН', K.LIME if is_ok else CORAL, K.INK if is_ok else WHITE, 26)
                    paste_scaled(im, ch, nx + (42 + ch.width / 2) * sc, ny, sc * pop(u_r), la)
                    lb = label_img(c)
                    paste_scaled(im, lb, r[0], r[1] + (TL.CELL_H / 2 + TL.LABEL_DY + lb.height / 2) * sc, sc, la * min(1.0, u_r))

        if t >= TL.T_SOLO + TL.SWAP * 0.65:
            u = t - (TL.T_SOLO + TL.SWAP * 0.65)
            ch_ok = chip_img('РАБОТАЕТ', K.LIME, K.INK, 32)
            paste_scaled(im, ch_ok, BIG[0] - BIG[2] / 2 + 54 + ch_ok.width / 2, BIG[1] - BIG[3] / 2 + 22 + ch_ok.height / 2, pop(u / 0.30))
            cnt = sticker_img('№2 из 4', 32, K.INK, WHITE, 'black', pad=(22, 10), radius=20)
            paste_scaled(im, cnt, BIG[0] + BIG[2] / 2 - 54 - cnt.width / 2, BIG[1] - BIG[3] / 2 + 24 + cnt.height / 2, pop(u / 0.30))
            name = text_img('Чётное кольцо', 78, 'black', K.INK, maxw=980)
            paste_scaled(im, name, 540, 1172, pop((u - 0.04) / 0.30))
            what = sticker_img('4 шестерни не спорят', 48, K.LIME, K.INK, 'xb')
            paste_scaled(im, what, 540, 1280, pop((u - 0.14) / 0.30), rot=-1.2)
            where = sticker_img('Направления:  +  −  +  −', 44, WHITE, K.INK, 'xb')
            paste_scaled(im, where, 540, 1380, pop((u - 0.24) / 0.30), rot=1.0)

        a_t, b_t = title_imgs()
        paste_scaled(im, a_t, 540, TL.TITLE_Y[0] + a_t.height / 2, pulse((t - 0.02) / 0.32, 0.05))
        paste_scaled(im, b_t, 540, TL.TITLE_Y[1] + b_t.height / 2, pulse((t - 0.16) / 0.32, 0.05))

    if t >= TL.T_CARD:
        c_im = card_img()
        u = min(1.0, (t - TL.T_CARD) / TL.CARD_FADE)
        if u < 1.0:
            c_im = c_im.copy()
            c_im.putalpha(c_im.split()[-1].point(lambda v: int(v * u)))
        im.alpha_composite(c_im)

    return im.convert('RGB')


def compose_map(frames, out_path):
    im = BG.copy()
    t1 = text_img('КАРТА ДВИЖЕНИЯ · ТОЛЬКО 1 ИЗ 4', 44, 'black', K.INK, maxw=980)
    paste_scaled(im, t1, 540, 126, 1.0)
    leg = sticker_img('Серый = рама  ·  Белый = мотор WeDo 2.0\nКрасный = ось мотора  ·  Синий/Жёлтый/Зелёный = шестерни',
                      24, WHITE, K.INK, 'xb', pad=(28, 14), radius=22)
    paste_scaled(im, leg, 540, 226, 1.0)
    for c in range(1, 5):
        cx, cy, cw, ch = grid_rect(c)
        cy -= 42
        k = M.ORDER[c - 1]
        is_ok = M.WORKS[k]
        mp = os.path.join(frames, f'c{c}', 'map0001.png')
        pl = Image.open(mp).convert('RGBA').resize((int(cw), int(ch)), Image.LANCZOS)
        paste_scaled(im, pl, cx, cy, 1.0)
        nx, ny = cx - cw / 2 + 42, cy - ch / 2 + 34
        paste_scaled(im, pill_img(c, 'ok' if is_ok else 'jam'), nx, ny, 1.0)
        ch_im = chip_img('РАБОТАЕТ' if is_ok else 'КЛИН', K.LIME if is_ok else CORAL, K.INK if is_ok else WHITE, 24)
        paste_scaled(im, ch_im, nx + 42 + ch_im.width / 2, ny, 1.0)
        paste_scaled(im, label_img(c), cx, cy + ch / 2 + 24, 1.0)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    im.convert('RGB').save(out_path, quality=95)
    print('saved map:', out_path)


if __name__ == '__main__':
    if len(sys.argv) >= 2 and sys.argv[1] == '--map':
        compose_map(sys.argv[2], sys.argv[3])
        sys.exit(0)
    frames_dir, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    idx = list(map(int, sys.argv[3].split(','))) if len(sys.argv) > 3 else list(range(TL.FRAMES))
    for i in idx:
        im = render_frame(frames_dir, i)
        im.save(os.path.join(out_dir, f'o{i:04d}.png'))
        if i == 30 or (i == 0 and 30 not in idx):
            im.save('cover.jpg', quality=93)
    print('overlay ok:', len(idx), 'frames')
