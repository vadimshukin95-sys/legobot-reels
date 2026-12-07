"""«+1 шестерёнка = другая сторона». python audio.py out.wav — звук синтезирован кодом, чужой музыки нет:
тихий гул мотора, стрекот зубьев 8z (зуб на каждую 1/8 оборота ёлки, 10 раз в секунду), колокольчики
на каждом полном обороте ёлок (одновременно — слева и справа), маримба на заголовке и подписях, аккорд на выводе,
арпеджио на карточке, фоном — мягкая новогодняя маримба с бубенцами."""
import os, sys, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL, elki_model as M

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


def bell(fr, dur=1.6, amp=0.2):
    t = np.arange(int(SR * dur)) / SR
    s = sum(a * np.sin(2 * np.pi * fr * k * t) * np.exp(-t * d) for k, a, d in ((1, 1, 2.2), (2.76, 0.45, 4), (5.4, 0.2, 7), (8.9, 0.08, 11)))
    return amp * np.minimum(1, t / 0.002) * s


def jingle(amp=0.05, seed=0):
    t = np.arange(int(SR * 0.12)) / SR
    n = np.random.default_rng(seed).standard_normal(len(t))
    hp = n - np.convolve(n, np.ones(6) / 6, 'same')
    return amp * hp * np.exp(-t * 40) * (1 + 0.5 * np.sin(2 * np.pi * 5200 * t))


def click(amp=0.25, fr=1700, seed=1):
    t = np.arange(int(SR * 0.06)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 140)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 70)
    return amp * (0.35 * noise + tone)


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i < 0: return
    s = sig[:N - i]
    L[i:i + len(s)] += s * (1 - pan); R[i:i + len(s)] += s * (1 + pan)


# ---- гул мотора по огибающей скорости
tg = np.arange(0, DUR, 1 / 200)
m_rpm = np.array([TL.motor_speed(x) for x in tg]) * 60 / (2 * np.pi)
ts = np.arange(N) / SR
mr = np.interp(ts, tg, m_rpm)
fm = 90 + mr * 1.6
ph = 2 * np.pi * np.cumsum(fm) / SR
hum = (np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.15 * np.sin(3.01 * ph)) * (mr / M.MOTOR_RPM) * 0.035
L += hum; R += hum
# ---- стрекот зубьев: зуб 8z проходит каждые 1/8 оборота ёлки
prev = 0
for x in np.arange(0, DUR, 1 / 2000):
    k = int(TL.motor_angle(x) * M.RATIO / (2 * np.pi / 8))
    if k != prev:
        put(click(0.03, 2400, seed=k % 50), x, pan=0.15 * (1 if k % 2 else -1)); prev = k
# ---- полные обороты ёлок во время счёта: колокольчик слева и справа одновременно
seq = [('G', 5), ('A', 5), ('B', 5), ('D', 6), ('E', 6), ('G', 6), ('A', 6), ('B', 6), ('D', 7), ('E', 7)]
n_prev = 0
for x in np.arange(TL.T_CNT0, TL.T_CARD, 1 / 1000):
    n = TL.tree_turns(x)
    if n != n_prev:
        nn, o = seq[min(n - 1, len(seq) - 1)]
        put(bell(f(nn, o), 1.2, 0.11), x, pan=-0.6); put(bell(f(nn, o), 1.2, 0.11), x, pan=0.6)
        n_prev = n
# ---- заголовок, подписи, вывод, карточка
for k_, (n, o) in enumerate([('G', 4), ('C', 5), ('E', 5)]):
    put(marimba(f(n, o), 1.4, 0.24), 0.05 + 0.18 * k_, pan=-0.2 + 0.2 * k_)
put(marimba(f('D', 5), 1.2, 0.2), TL.T_LBL0 + 0.3, pan=-0.4); put(marimba(f('F', 5), 1.2, 0.2), TL.T_LBL0 + 0.6, pan=0.4)
for k_, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5), ('C', 6)]):
    put(marimba(f(n, o), 1.6, 0.2), TL.T_SUM0 + 0.06 * k_)
put(bell(f('E', 6), 1.4, 0.12), TL.T_SUM0 + 0.5, pan=0.3)
for k_, n in enumerate(['C', 'E', 'G', 'C']):
    put(marimba(f(n, 5 if k_ < 3 else 6), 1.6, 0.2), TL.T_CARD + 0.08 * k_)
# ---- фон: мягкая маримба + бубенцы на каждую долю
beat = 60 / 100; t = 0.4; k_ = 0
prog = [['C', 'E', 'G', 'E'], ['A', 'C', 'E', 'C'], ['F', 'A', 'C', 'A'], ['G', 'B', 'D', 'B']]
while t < DUR - 0.8:
    ch = prog[(k_ // 8) % 4]
    put(marimba(f(ch[k_ % 4], 4 + (1 if k_ % 4 else 0)), 0.8, 0.055), t, pan=0.25 if k_ % 2 else -0.25)
    if k_ % 2 == 0 and t < TL.T_CARD:
        put(jingle(0.035, seed=k_), t, pan=0.1)
    t += beat / 2; k_ += 1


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
