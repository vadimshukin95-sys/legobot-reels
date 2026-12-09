"""«Ещё 8 механизмов из вашего набора. Часть 2». python audio.py out.wav — звук синтезирован кодом, чужой музыки нет:
маримба на заголовке, «поп» на каждой ячейке, мягкий «вжух» и нота на каждом соло (ступени по пентатонике),
тихое механическое тиканье, спокойная маримба фоном (100 уд/мин), арпеджио на карточке."""
import os, sys, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL

SR, DUR = 44100, TL.DUR
N = int(SR * DUR)
L = np.zeros(N); R = np.zeros(N)
NOTE = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}
def f(n, o): return NOTE[n] * 2 ** (o - 4)


def marimba(fr, dur=1.2, amp=0.3):
    t = np.arange(int(SR * dur)) / SR
    s = np.sin(2 * np.pi * fr * t) * np.exp(-t * 3.2) + 0.35 * np.sin(2 * np.pi * fr * 3.93 * t) * np.exp(-t * 14) \
        + 0.08 * np.sin(2 * np.pi * fr * 9.2 * t) * np.exp(-t * 40)
    return amp * np.minimum(1, t / 0.003) * s


def click(amp=0.25, fr=1700, seed=1):
    t = np.arange(int(SR * 0.05)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 160)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 80)
    return amp * (0.35 * noise + tone)


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i < 0: return
    s = sig[:N - i]
    L[i:i + len(s)] += s * (1 - pan); R[i:i + len(s)] += s * (1 + pan)


# заголовок
for k, (n, o) in enumerate([('G', 4), ('C', 5), ('E', 5)]):
    put(marimba(f(n, o), 1.4, 0.24), 0.04 + 0.18 * k, pan=-0.2 + 0.2 * k)
# ячейки: левые — левее, правые — правее
penta = [('C', 5), ('D', 5), ('E', 5), ('G', 5), ('A', 5), ('C', 6), ('D', 6), ('E', 6)]
for c in range(1, 9):
    t0 = TL.POP0 + TL.POP_STEP * (c - 1)
    n, o = penta[c - 1]
    put(marimba(f(n, o), 0.9, 0.13), t0 + 0.05, pan=-0.45 if c % 2 else 0.45)
    put(click(0.05, 2600, seed=c), t0 + 0.05, pan=-0.45 if c % 2 else 0.45)
# соло: мягкий «вжух» (шум с фильтром) на перелёте и нота механизма
def whoosh(dur=0.36, amp=0.06, seed=7):
    t = np.arange(int(SR * dur)) / SR
    n = np.random.default_rng(seed).standard_normal(len(t))
    k = np.exp(-((t - dur * 0.55) / (dur * 0.3)) ** 2)
    sm = np.convolve(n, np.ones(9) / 9, 'same')
    return amp * sm * k
penta2 = [('E', 5), ('G', 5), ('A', 5), ('C', 6), ('D', 6), ('E', 6), ('G', 6), ('A', 6)]
for k_ in range(8):
    t0 = TL.SOLO0 + k_ * TL.SOLO_D
    put(whoosh(seed=20 + k_), t0, pan=0.3 if k_ % 2 else -0.3)
    n, o = penta2[k_]
    put(marimba(f(n, o), 1.0, 0.15), t0 + TL.SWAP * 0.7)
    put(click(0.04, 2400, seed=30 + k_), t0 + TL.SWAP * 0.7)
put(whoosh(0.4, 0.07, seed=99), TL.T_BACK)
for k_, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5)]):
    put(marimba(f(n, o), 1.0, 0.12), TL.T_BACK + TL.SWAP + 0.06 * k_, pan=-0.3 + 0.3 * k_)
# тихое тиканье механизмов (часовой ход), пока сетка на экране
k = 0
for x in np.arange(1.4, TL.T_CARD, 0.15):
    put(click(0.018, 2200 + 300 * (k % 3), seed=50 + k % 40), x, pan=0.3 * np.sin(k)); k += 1
# фон: мягкая маримба
beat = 60 / 100; t = 0.5; k = 0
prog = [['C', 'E', 'G', 'E'], ['A', 'C', 'E', 'C'], ['F', 'A', 'C', 'A'], ['G', 'B', 'D', 'B']]
while t < DUR - 0.8:
    ch = prog[(k // 8) % 4]
    put(marimba(f(ch[k % 4], 4 + (1 if k % 4 else 0)), 0.8, 0.055), t, pan=0.25 if k % 2 else -0.25)
    t += beat / 2; k += 1
# карточка
for k_, n in enumerate(['C', 'E', 'G', 'C']):
    put(marimba(f(n, 5 if k_ < 3 else 6), 1.6, 0.2), TL.T_CARD + 0.08 * k_)


def reverb(x):
    y = x.copy()
    for d, g in ((0.031, 0.32), (0.047, 0.27), (0.071, 0.22), (0.113, 0.16)):
        i = int(d * SR); z = np.zeros_like(x); z[i:] = x[:-i] * g; y += z
    return y


L, R = reverb(L), reverb(R)
fade = np.ones(N); fl = int(0.6 * SR); fade[-fl:] = np.linspace(1, 0, fl)
st = np.stack([L * fade, R * fade], 1); st /= np.abs(st).max() / 0.85
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'sound.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', N / SR)
