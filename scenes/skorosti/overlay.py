"""«Одна ось — 6 скоростей»: сборка кадров рилса. Фон «Студия», плашка модели из Blender, заголовок,
полоска оборотов (24 · 40 · 48 · 60 · 80 · 120 заполняется по ходу), стикер «N зубьев → M об/мин»,
итог и финальная карточка legobot.ru. Только объяснение, без вопросов к зрителю.
python overlay.py <папка плашек f0001.png…> <папка вывода o0000.png…> [номера кадров через запятую]"""
import os, sys, math
from PIL import Image, ImageDraw, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier')); sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'pila'))
import timeline as TL, reelkit as K, skorosti_model as M

BG = K.bg_studio().convert('RGBA')
CACHE = {}
RPM = [round(M.rpm(i)) for i in range(len(M.ROW))]


def pop(u):
    if u <= 0: return 0
    if u >= 1: return 1
    return 1 + 0.08 * math.sin(u * math.pi) if u > 0.55 else TL.ease_out(u / 0.55) * 1.04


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
            K.sticker(im, 540, 300, text, K.font(64, 'black'), K.LIME, K.INK, pad=(42, 24), radius=32, tilt=1)
        elif style == 'sun':
            K.sticker(im, 540, 300, text, K.font(56, 'black'), K.SUN, K.INK, pad=(40, 24), radius=32, tilt=-1.2)
        else:
            K.sticker(im, 540, 300, text, K.font(44, 'xb'), (255, 255, 255), K.INK, tilt=-1)
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def title_imgs():
    if 'title' not in CACHE:
        a = Image.new('RGBA', (1300, 220), (0, 0, 0, 0))
        K.tracked(a, (650, 30), TL.TITLE[0], K.font(96), (255, 255, 255), K.INK, 6, track=3, shadow=((35, 41, 44), (0, 12)))
        b = Image.new('RGBA', (1300, 240), (0, 0, 0, 0))
        K.tracked(b, (650, 30), TL.TITLE[1], K.font(124), K.SUN, K.INK, 7, track=4, shadow=((35, 41, 44), (0, 12)))
        CACHE['title'] = (a.crop(a.getbbox()), b.crop(b.getbbox()))
    return CACHE['title']


def chip_img(k, state):
    """Фишка полоски оборотов: 0 — ещё не было, 1 — уже было, 2 — сейчас."""
    key = ('chip', k, state)
    if key not in CACHE:
        im = Image.new('RGBA', (220, 160), (0, 0, 0, 0))
        f = K.font(46 if state == 2 else 40, 'black')
        bg = {0: (255, 255, 255, 120), 1: (255, 255, 255, 255), 2: K.LIME}[state]
        fg = {0: (150, 156, 164), 1: K.INK, 2: K.INK}[state]
        K.sticker(im, 110, 80, str(RPM[k]), f, bg, fg, pad=(22, 10), radius=22, shadow=state > 0)
        CACHE[key] = im.crop(im.getbbox())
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


def current(t):
    """Номер шестерни, про которую сейчас подпись (с момента зацепления до следующего), или None."""
    cur = None
    for s in TL.SCH:
        if t >= s['t_e']:
            cur = s['i']
    return cur


def frame(i, plates):
    t = i / TL.FPS
    img = BG.copy()
    if t < TL.T_CARD + TL.CARD_FADE:
        pl = Image.open(os.path.join(plates, f'f{i + 1:04d}.png')).convert('RGBA')
        if pl.size != (TL.PLATE_W, TL.PLATE_H):
            pl = pl.resize((TL.PLATE_W, TL.PLATE_H), Image.LANCZOS)
        img.alpha_composite(K.soften_plate(pl), (0, TL.MY))
        a, b = title_imgs()
        paste_scaled(img, a, 540, 70 + a.height / 2, 1.0)
        paste_scaled(img, b, 540, 190 + b.height / 2, 1.0)
        # полоска оборотов
        cur = current(t)
        xs = [540 + (k - 2.5) * 172 for k in range(len(RPM))]
        for k, x in enumerate(xs):
            st = 0 if cur is None or k > cur else (2 if k == cur and t < TL.T_SUM0 else 1)
            sc = 1.0
            if cur == k and t < TL.T_SUM0:
                sc = pop((t - TL.SCH[k]['t_e']) / 0.3) if t - TL.SCH[k]['t_e'] < 0.3 else 1.0
            paste_scaled(img, chip_img(k, st), x, 400, max(sc, 0.6) if st else 1.0)
        # подпись «мотор»
        paste_scaled(img, sticker_img('мотор: 8 зубьев, 120 об/мин', 'white'), 540, 1795, pop((t - 0.3) / 0.3))
        # текущая шестерня
        if cur is not None and t < TL.T_SUM0:
            z = M.ROW[cur][0]
            u = (t - TL.SCH[cur]['t_e']) / 0.3
            paste_scaled(img, sticker_img(f'{z} зубьев  →  {RPM[cur]} об/мин', 'big'), 540, 1640, pop(u))
        if t >= TL.T_SUM0:
            paste_scaled(img, sticker_img('Меньше зубьев — быстрее!\n8 зубьев: в 5 раз быстрее, чем 40', 'sun'),
                         540, 1620, pop((t - TL.T_SUM0) / 0.3))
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
        cov = int((TL.SCH[-1]['t_e'] + 0.6) * TL.FPS)
        Image.open(os.path.join(out, f'o{cov:04d}.png')).convert('RGB').save(os.path.join(out, '..', 'cover.jpg'), quality=93)
