"""«Ёлка-карусель»: снегопад, объёмные заголовки, подписи-стикеры, след кривошипа и руки, кольца датчика, логотип -> out/oNNNN.png
  python overlay.py <первый кадр> <последний кадр>"""
import os, sys, json, math, random
from PIL import Image, ImageDraw, ImageFilter, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
import importlib.util
_spec = importlib.util.spec_from_file_location('reel_style', os.path.join(HERE, '..', '..', 'common', 'reel_style.py'))
H = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(H)
volume_title, pill, place, rings = H.volume_title, H.pill, H.place, H.rings
GRAPH, WHITE, YEL = H.GRAPH, H.WHITE, H.YEL

W, Hh = 1080, 1920
TL = json.load(open(os.path.join(HERE, 'timeline.json')))
LOGO_PATH = os.path.join(HERE, '..', '..', 'assets', 'logo.png')

# ---- шрифты заголовков и подписей (OFL), как в courier/overlay.py
_FD = os.path.join(HERE, '..', '..', 'common', 'fonts')
FONTSETS = {'nunito': ('Nunito-Variable.ttf', 'Black', 'ExtraBold', (240, 150, 110), (190, 92, 66)),
            'unbounded': ('Unbounded-Variable.ttf', 'Black', 'Bold', (110, 175, 225), (52, 110, 170))}
_fs = FONTSETS[TL.get('title_font', 'unbounded')]
H.GREEN, H.GREEN_D = _fs[3], _fs[4]
_cache = {}


def _font(weight, size, kind):
    if kind == 'sym':
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    k = (weight, size)
    if k not in _cache:
        f = ImageFont.truetype(os.path.join(_FD, _fs[0]), size)
        f.set_variation_by_name(_fs[1] if weight >= 900 else _fs[2]); _cache[k] = f
    return _cache[k]


H.font = _font
CAPF = 'Nunito-Variable.ttf'      # подписи — округлый Nunito, заголовки — Unbounded
_ccache = {}


def cap_font(weight, size, kind):
    if kind == 'sym':
        return ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', size)
    k = (weight, size)
    if k not in _ccache:
        f = ImageFont.truetype(os.path.join(_FD, CAPF), size); f.set_variation_by_name('ExtraBold'); _ccache[k] = f
    return _ccache[k]


ICE, SNOW, BERRY, PINE, GOLD = (205, 232, 250), (255, 255, 255), (255, 214, 214), (214, 240, 222), (255, 224, 150)


def cap(lines, bg, size=58):
    keep = H.font; H.font = cap_font
    try:
        return pill(lines, bg, GRAPH, size)
    finally:
        H.font = keep


def title(lines, size):
    return volume_title(lines, size)


# ---- снегопад: детерминированные хлопья, три слоя глубины
def flake_sprite(r, blur):
    s = int(r * 2 + blur * 6 + 4)
    im = Image.new('RGBA', (s, s), (255, 255, 255, 0)); d = ImageDraw.Draw(im)
    c = s / 2; d.ellipse((c - r, c - r, c + r, c + r), fill=(255, 255, 255, 235))
    return im.filter(ImageFilter.GaussianBlur(blur)) if blur else im


rnd = random.Random(11)
FLAKES = []
for layer, n, (r0, r1), blur, (v0, v1) in (('far', 70, (2, 3.5), 0.6, (1.6, 2.6)), ('mid', 34, (4, 6), 1.4, (2.8, 4.0)),
                                           ('near', 9, (10, 15), 5.0, (5.0, 7.0))):
    for _ in range(n):
        r = rnd.uniform(r0, r1)
        FLAKES.append(dict(layer=layer, x=rnd.uniform(0, W), y=rnd.uniform(0, Hh), v=rnd.uniform(v0, v1),
                           sw=rnd.uniform(8, 30), ph=rnd.uniform(0, 6.3), om=rnd.uniform(0.02, 0.05),
                           spr=flake_sprite(r, blur)))


def snowfall(cv, f, keep_out=None):
    for fl in FLAKES:
        y = (fl['y'] + fl['v'] * f) % (Hh + 80) - 40
        x = (fl['x'] + fl['sw'] * math.sin(fl['ph'] + fl['om'] * f)) % W
        if fl['layer'] == 'near' and keep_out and keep_out[0] < x < keep_out[2] and keep_out[1] < y < keep_out[3]:
            continue                       # крупные хлопья не закрывают механизм
        sp = fl['spr']; cv.alpha_composite(sp, (int(x - sp.width / 2), int(y - sp.height / 2)))


def dashed(cv, pts, f, col=YEL, width=9, closed=True):
    lay = Image.new('RGBA', cv.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    n = len(pts)
    for pass_, (c, w) in enumerate(((GRAPH + (230,), width + 8), (col + (255,), width))):
        for k in range(n - 1):
            if (k + f // 3) % 3 == 0:
                continue
            d.line([pts[k], pts[k + 1]], fill=c, width=w)
    cv.alpha_composite(lay)


def dot(cv, x, y, r=17, col=YEL):
    d = ImageDraw.Draw(cv)
    d.ellipse([x - r - 5, y - r - 5, x + r + 5, y + r + 5], fill=GRAPH + (255,))
    d.ellipse([x - r, y - r, x + r, y + r], fill=col + (255,))
    d.ellipse([x - r * 0.45, y - r * 0.55, x - r * 0.05, y - r * 0.15], fill=(255, 255, 255, 200))


def logo_tile():
    lg = Image.open(LOGO_PATH).convert('RGBA')
    lg = lg.resize((300, int(lg.height * 300 / lg.width)), Image.LANCZOS)
    T = Image.new('RGBA', (lg.width + 60, lg.height + 50), (0, 0, 0, 0)); d = ImageDraw.Draw(T)
    d.rounded_rectangle([8, 12, T.width - 2, T.height - 2], 40, fill=(0, 0, 0, 80))
    d.rounded_rectangle([0, 0, T.width - 10, T.height - 14], 40, fill=(255, 255, 255, 245))
    T.alpha_composite(lg, (25, 18))
    return T


def scr(p):
    return p[0] * W, (1 - p[1]) * Hh


def main(s, e):
    proj = json.load(open(os.path.join(HERE, 'proj.json')))
    out_dir = os.path.join(HERE, os.environ.get('OVL_OUT_DIR', 'out')); os.makedirs(out_dir, exist_ok=True)
    K = TL['cards']; R0, R1 = TL['rings']; T0, T1 = TL['trace']
    T_hook = title(['ОДИН МОТОР,', 'ДВА ДВИЖЕНИЯ'], 80)
    T_slow = title(['ЗАМЕДЛИМ ×4'], 86)
    T_end = title(['БЕСПЛАТНЫЙ', 'УРОК'], 104)
    C = {
        'hook': cap(['В наборе WeDo 2.0', 'всего один мотор'], ICE, 60),
        'sensor': cap(['Ладонь к датчику —', 'и поехали!'], GOLD, 62),
        'two': cap(['Ёлка кружится,', 'Снегурочка машет. Как?'], SNOW, 58),
        'worm1': cap(['Червяк крутит', 'шестерню 24z'], ICE, 62),
        'worm2': cap(['1 оборот ёлки =', '24 оборота мотора'], PINE, 62),
        'crank1': cap(['Кривошип', 'ходит по кругу…'], GOLD, 62),
        'crank2': cap(['…а тяга превращает', 'круг во взмах руки'], BERRY, 60),
        'both': cap(['Один мотор —', 'два движения!'], ICE, 64),
        'end': cap(['Инструкция, методичка,', 'рабочий лист:', 'legobot.ru/free'], GOLD, 58),
    }
    LOGO = logo_tile()
    for f in range(s, e + 1):
        src = os.path.join(HERE, os.environ.get('OVL_FRAMES_DIR', 'frames'), f'f{f:04d}.png')
        cv = Image.open(src).convert('RGB').resize((W, Hh), Image.LANCZOS).convert('RGBA')
        p = proj[str(f)]
        keep = (W * 0.08, Hh * 0.30, W * 0.95, Hh * 0.78) if 100 <= f <= 352 else (W * 0.1, Hh * 0.45, W * 0.9, Hh * 0.78)
        snowfall(cv, f, keep)
        if R0 <= f <= R1 + 10:
            sx, sy = scr(p['sensor']); rings(cv, sx, sy, f, R0, rmax=140, col=(61, 224, 122))
        # след кривошипа и руки — только в замедленном куске
        if T0 + 4 <= f <= T1 - 2 and 'circle' in p:
            dashed(cv, [scr(q) for q in p['circle']], f, col=YEL)
            x, y = scr(p['pin']); dot(cv, x, y, col=YEL)
            if f >= K['crank2'][0] - 2:
                arc = [scr(q) for q in p['arc']]
                dashed(cv, arc, f, col=(255, 120, 140), width=11)
                x, y = scr(p['joint']); dot(cv, x, y, r=16, col=(255, 120, 140))
        place(cv, T_hook, W / 2, 280, f, 4, 104, rot=-2, wobble=0.5)
        place(cv, T_slow, W / 2, 250, f, TL['slow'][0] - 6, TL['slow'][3] - 10, rot=-2, wobble=0.5)
        for i, (k, (a, b)) in enumerate(K.items()):
            if k == 'end':
                continue
            place(cv, C[k], W / 2, 1630, f, a, b, rot=(1.2 if i % 2 else -1.2), wobble=0.6)
        a = K['end'][0]
        place(cv, LOGO, W / 2, 230, f, a, 9999, rot=-3, wobble=0.8, intro=9)
        place(cv, T_end, W / 2, 470, f, a + 6, 9999, rot=-2, wobble=0.5)
        place(cv, C['end'], W / 2, 1600, f, a + 12, 9999, rot=1.2, wobble=0.5)
        cv.convert('RGB').save(os.path.join(out_dir, f'o{f:04d}.png'), compress_level=1)


if __name__ == '__main__':
    main(int(sys.argv[1]), int(sys.argv[2]))
