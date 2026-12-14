"""Звук рилса «Только 1 из 4 не заклинит» (15,0 с, синтез кодом в стиле gears8b):
маримба на старте, глухие механические «тык-тык» клина при запуске, аккорд ответа №2,
ровный часовой ход работающего квадрата, мягкий «вжух» на вылете в соло и арпеджио legobot.ru."""
import os, sys, wave
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL

SR, DUR = 44100, TL.DUR
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)
NOTE = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def f(n, o):
    return NOTE[n] * 2 ** (o - 4)


def marimba(fr, dur=1.1, amp=0.28):
    t = np.arange(int(SR * dur)) / SR
    s = (np.sin(2 * np.pi * fr * t) * np.exp(-t * 3.4)
         + 0.35 * np.sin(2 * np.pi * fr * 3.93 * t) * np.exp(-t * 14)
         + 0.08 * np.sin(2 * np.pi * fr * 9.2 * t) * np.exp(-t * 40))
    return amp * np.minimum(1, t / 0.003) * s


def click(amp=0.25, fr=1800, seed=1):
    t = np.arange(int(SR * 0.055)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 150)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 75)
    return amp * (0.35 * noise + tone)


def thud(amp=0.35, fr=135, seed=9):
    t = np.arange(int(SR * 0.11)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 85)
    body = np.sin(2 * np.pi * fr * t * np.exp(-t * 6)) * np.exp(-t * 32)
    return amp * (0.25 * noise + body)


def whoosh(dur=0.38, amp=0.07, seed=7):
    t = np.arange(int(SR * dur)) / SR
    n = np.random.default_rng(seed).standard_normal(len(t))
    k = np.exp(-((t - dur * 0.55) / (dur * 0.3)) ** 2)
    sm = np.convolve(n, np.ones(9) / 9, 'same')
    return amp * sm * k


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i < 0:
        return
    s = sig[:N - i]
    L[i:i + len(s)] += s * (1 - pan)
    R[i:i + len(s)] += s * (1 + pan)


# 1) Заголовок и появление 4 ячеек (как в gears8b)
for k, (n, o) in enumerate([('G', 4), ('C', 5), ('E', 5)]):
    put(marimba(f(n, o), 1.2, 0.22), 0.04 + 0.16 * k, pan=-0.2 + 0.2 * k)
for c, (n, o) in enumerate([('C', 5), ('D', 5), ('E', 5), ('G', 5)], 1):
    t0 = TL.POP0 + TL.POP_STEP * (c - 1)
    put(marimba(f(n, o), 0.85, 0.12), t0 + 0.05, pan=-0.4 if c % 2 else 0.4)

# 2) Запуск моторов (T_START): два механических «тык-тык» клина
put(click(0.18, 1600, seed=21), TL.T_START)
put(thud(0.32, 130, seed=22), TL.T_START + 0.16, pan=-0.35)
put(thud(0.28, 120, seed=23), TL.T_START + 0.64, pan=0.35)

# 3) Момент результата (T_RESULT): мажорный аккорд на победителе №2
for k, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5), ('C', 6)]):
    put(marimba(f(n, o), 1.3, 0.21), TL.T_RESULT + 0.05 * k, pan=0.25)

# 4) Ровный часовой ход работающего квадрата (T_START .. T_CARD)
k = 0
for x in np.arange(TL.T_START + 0.2, TL.T_CARD, 0.16):
    put(click(0.024, 2300 + 200 * (k % 2), seed=40 + k % 30), x, pan=0.25 if x < TL.T_SOLO else 0.0)
    k += 1

# 5) Перелёт в соло (T_SOLO)
put(whoosh(0.40, 0.07, seed=77), TL.T_SOLO)
put(marimba(f('G', 5), 1.0, 0.17), TL.T_SOLO + 0.25)
put(marimba(f('C', 6), 1.1, 0.19), TL.T_SOLO + 0.34)

# 6) Спокойная маримба фоном (как в gears8b, 100 уд/мин)
beat = 60 / 100
t = 0.6
k = 0
prog = [['C', 'E', 'G', 'E'], ['A', 'C', 'E', 'C'], ['F', 'A', 'C', 'A'], ['G', 'B', 'D', 'B']]
while t < DUR - 0.7:
    ch = prog[(k // 8) % 4]
    put(marimba(f(ch[k % 4], 4 + (1 if k % 4 else 0)), 0.8, 0.052), t, pan=0.22 if k % 2 else -0.22)
    t += beat / 2
    k += 1

# 7) Карточка legobot.ru
for k_, n in enumerate(['C', 'E', 'G', 'C']):
    put(marimba(f(n, 5 if k_ < 3 else 6), 1.6, 0.20), TL.T_CARD + 0.08 * k_)


def reverb(x):
    y = x.copy()
    for d, g in ((0.031, 0.30), (0.047, 0.24), (0.071, 0.18)):
        i = int(d * SR)
        z = np.zeros_like(x)
        z[i:] = x[:-i] * g
        y += z
    return y


L, R = reverb(L), reverb(R)
fade = np.ones(N)
fl = int(0.55 * SR)
fade[-fl:] = np.linspace(1, 0, fl)
st = np.stack([L * fade, R * fade], 1)
st /= np.abs(st).max() / 0.85
out = sys.argv[1] if len(sys.argv) > 1 else 'sound.wav'
with wave.open(out, 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('audio ok:', round(N / SR, 2), 's ->', out)
