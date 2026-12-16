"""Composite the studio Reel, a clean loop and the cover."""

from pathlib import Path
import sys
import numpy as np
from math import sin, cos, pi
from timeline import lens, poses, smooth, unit, screen, PLATES, FRAMES

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skorosti"))
from PIL import Image, ImageDraw, ImageFilter
import math, reelkit as K
from types import SimpleNamespace

TL = SimpleNamespace(
    TITLE=["12 БАЛОК —", "ОДНА ВОЛНА"], ease_out=lambda s: 1 - (1 - s) ** 3
)
CACHE = {}


def pop(u):
    if u <= 0:
        return 0
    if u >= 1:
        return 1
    return (
        1 + 0.08 * math.sin(u * math.pi) if u > 0.55 else TL.ease_out(u / 0.55) * 1.04
    )


def paste_scaled(img, src, cx, cy, s, alpha=1.0):
    if s <= 0.01 or alpha <= 0.01:
        return
    w, h = max(1, int(src.width * s)), max(1, int(src.height * s))
    im = src.resize((w, h), Image.LANCZOS)
    if alpha < 1:
        im.putalpha(im.split()[-1].point(lambda v: int(v * alpha)))
    img.alpha_composite(im, (int(cx - w / 2), int(cy - h / 2)))


def sticker_img(text, style):
    key = ("st", text, style)
    if key not in CACHE:
        im = Image.new("RGBA", (1080, 600), (0, 0, 0, 0))
        if style == "big":
            K.sticker(
                im,
                540,
                300,
                text,
                K.font(54, "black"),
                K.LIME,
                K.INK,
                pad=(42, 24),
                radius=32,
                tilt=1,
            )
        elif style == "sun":
            K.sticker(
                im,
                540,
                300,
                text,
                K.font(52, "black"),
                K.SUN,
                K.INK,
                pad=(40, 24),
                radius=32,
                tilt=-1.2,
            )
        else:
            K.sticker(
                im, 540, 300, text, K.font(44, "xb"), (255, 255, 255), K.INK, tilt=-1
            )
        CACHE[key] = im.crop(im.getbbox())
    return CACHE[key]


def title_imgs():
    if "title" not in CACHE:
        a = Image.new("RGBA", (1300, 220), (0, 0, 0, 0))
        K.tracked(
            a,
            (650, 30),
            TL.TITLE[0],
            K.font(105),
            (255, 255, 255),
            K.INK,
            6,
            track=3,
            shadow=((35, 41, 44), (0, 12)),
        )
        b = Image.new("RGBA", (1300, 240), (0, 0, 0, 0))
        K.tracked(
            b,
            (650, 30),
            TL.TITLE[1],
            K.font(117),
            K.SUN,
            K.INK,
            7,
            track=4,
            shadow=((35, 41, 44), (0, 12)),
        )
        CACHE["title"] = (a.crop(a.getbbox()), b.crop(b.getbbox()))
    return CACHE["title"]


def card_img():
    if "card" not in CACHE:
        im = K.bg_studio().convert("RGBA")
        im = Image.alpha_composite(im, Image.new("RGBA", im.size, (255, 255, 255, 90)))
        lg = K.logo_round(size=470)
        sh = Image.new("RGBA", (560, 560), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse((45, 60, 515, 530), fill=(30, 40, 60, 70))
        sh = sh.filter(ImageFilter.GaussianBlur(16))
        im.alpha_composite(sh, (540 - 280, 760 - 245))
        im.alpha_composite(lg, (540 - 235, 760 - 235))
        K.outlined(
            im, (540, 1100), "Больше механизмов —", K.font(70, "xb"), K.INK, K.INK, 0
        )
        K.tracked(
            im,
            (540, 1200),
            "legobot.ru",
            K.font(124),
            (255, 255, 255),
            K.LEAF,
            7,
            track=4,
            shadow=((40, 90, 30), (0, 10)),
        )
        CACHE["card"] = im
    return CACHE["card"]


def arrow(im, path, color):
    p = np.array(path)
    u = unit(p[-1] - p[-3])
    t = np.array([-u[1], u[0]])
    lt = p[-1] - u * 38 + t * 21
    rt = lt - t * 42
    x, y = (p.min(0) - 54).astype(int)
    ex, ey = (p.max(0) + 54).astype(int)

    def pt(q):
        return tuple((q - [x, y]) * 2)

    top = Image.new("RGBA", ((ex - x) * 2, (ey - y) * 2))
    d = ImageDraw.Draw(top)
    for w, co in [(26, "#ffffff"), (14, color)]:
        d.line(
            [pt(q) for q in p[:-1] if np.linalg.norm(q - p[-1]) >= 23]
            + [pt(p[-1] - u * 21)],
            fill=co,
            width=w,
            joint="curve",
        )
        a, b, c = p[-1], lt, rt
        if w > 20:
            a = a + u * 7
            b = b - u * 4 + t * 6
            c = c - u * 4 - t * 6
        d.polygon([pt(q) for q in (a, b, c)], fill=co)
    im.alpha_composite(top.resize((ex - x, ey - y), Image.Resampling.LANCZOS), (x, y))


def draw(im, t):
    c = lens(t)
    a, b = title_imgs()
    paste_scaled(im, a, 540, 119, 1)
    paste_scaled(im, b, 540, 265, 1.08)
    if t < 3.41:
        u = smooth((t - 0.05) / 0.5) * (1 - smooth((t - 3.03) / 0.38))
        if u > 0.19:
            a0 = 1.75 + poses(t)[1]
            path = [
                screen(c, [11, 3.37 * cos(q), 16.5 + 3.37 * sin(q)])
                for q in np.linspace(a0, a0 + u * 4.4, 64)
            ]
            arrow(im, path, "#ef4a39")
    if 4.12 < t < 13.75:
        a = smooth((t - 4.12) / 0.5) * (1 - smooth((t - 13.35) / 0.4))
        if a > 0.3:
            x, y = screen(c, [0, 0, 16.5])
            for sign, col in [(-1, "#009bdf"), (1, "#993db1")]:
                ext = (112 + 52 * smooth((t - 4) / 8) + 11 * sin(3.9 * t)) * a
                path = [
                    np.array(
                        [
                            x + sign * (48 + q * ext),
                            y + q * sign * 32 - 16 * sin(q * pi),
                        ]
                    )
                    for q in np.linspace(0, 1, 39)
                ]
                arrow(im, path, col)
    if t < 3.62:
        caption = "Крутим ручку"
        style = "big"
        st = 0.06
    elif t < 7.2:
        caption = "Штифт толкает соседнюю балку"
        style = "sun"
        st = 3.62
    elif t < 13.75:
        caption = "От центра к краям"
        style = "big"
        st = 7.2
    else:
        caption = "6 пар — одна волна"
        style = "sun"
        st = 13.75
    tag = sticker_img(caption, style)
    paste_scaled(im, tag, 540, 1640, min(1, 965 / tag.width) * pop((t - st) / 0.32))
    tag = sticker_img("LEGO Education · EV3", "white")
    paste_scaled(im, tag, 540, 1784, 1)
    if t >= 16.24:
        im = Image.blend(im, card_img(), smooth((t - 16.24) / 0.42))
    return im


if __name__ == "__main__":
    bg = K.bg_studio().convert("RGBA")
    plates, out = map(Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    for i in range(FRAMES):
        if i < PLATES:
            pl = Image.open(plates / f"f{i + 1:04d}.png").convert("RGBA")
            assert pl.size == (1080, 1350)
            clean = bg.copy()
            clean.alpha_composite(K.soften_plate(pl), (0, 285))
            clean.convert("RGB").save(out / f"c{i:04d}.jpg", quality=97, subsampling=0)
        im = (draw(clean.copy(), i / 30) if i < 500 else card_img()).convert("RGB")
        if i == 150:
            im.save(out / "EV3_Wave_Cycles.jpg", quality=97, subsampling=0)
        im.save(out / f"o{i:04d}.png", compress_level=2)
