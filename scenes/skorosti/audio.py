"""«Одна ось — 6 скоростей». python audio.py out.wav — звук синтезирован кодом:
гул мотора (пока крутится), стрекот зацепления 8z (16 зубьев/с), «вжух» колеса — громче и выше с оборотами ряда,
щелчок на каждом зацеплении и нота маримбы, поднимающаяся от передачи к передаче (C D E G A C).
Итог — аккорд, карточка — арпеджио. Тихая маримба фоном. Чужой музыки нет."""
import os, sys, numpy as np, wave
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'courier'))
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
    t = np.arange(int(SR * 0.08)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 120)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 60) + 0.5 * np.sin(2 * np.pi * fr * 0.47 * t) * np.exp(-t * 45)
    return amp * (0.35 * noise + tone)


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N: return
    s = sig[:N - i]
    L[i:i + len(s)] += s * (1 - pan); R[i:i + len(s)] += s * (1 + pan)


# ---- непрерывные слои по огибающим (считаем на сетке 200 Гц и интерполируем)
tg = np.arange(0, DUR, 1 / 200)
m_rpm = np.array([TL.motor_speed(x) for x in tg]) * 60 / (2 * np.pi)
r_rpm = np.array([TL.row_rpm(x) for x in tg])
eng = np.array([TL.row_angle(x)[1] is not None for x in tg], float)
ts = np.arange(N) / SR
mr = np.interp(ts, tg, m_rpm); rr = np.interp(ts, tg, r_rpm); en = np.interp(ts, tg, eng)
# гул мотора: базовая частота растёт с оборотами
fm = 70 + mr * 0.9
ph = 2 * np.pi * np.cumsum(fm) / SR
hum = (np.sin(ph) + 0.45 * np.sin(2 * ph) + 0.2 * np.sin(3.01 * ph)) * (mr / 120) * 0.05
# «вжух» колеса: шум, промодулированный оборотами ряда
rng = np.random.default_rng(5)
noise = rng.standard_normal(N)
k = int(SR / 2000); noise = np.convolve(noise, np.ones(k) / k, 'same')       # мягче
wr = 2 * np.pi * np.cumsum(rr / 60 * 6) / SR                                 # 6 спиц
whoosh = noise * (0.6 + 0.4 * np.sin(wr)) * (rr / 120) ** 1.3 * 0.09
L += hum + whoosh * 0.9; R += hum + whoosh * 1.1
# стрекот зубьев 8z щупа, пока он в зацеплении
phi_prev = 0
for x in np.arange(0, DUR, 1 / 3000):
    if TL.row_angle(x)[1] is None: continue
    z = int(TL.motor_angle(x) / (2 * np.pi / 8))
    if z != phi_prev:
        put(click(0.035, 2600, seed=z), x, pan=0.25); phi_prev = z
# зацепления: щелчок + нота, ступенью вверх
notes = [('C', 5), ('D', 5), ('E', 5), ('G', 5), ('A', 5), ('C', 6)]
for s, (n, o) in zip(TL.SCH, notes):
    put(click(0.35, 900, seed=77 + s['i']), s['t_e'])
    put(marimba(f(n, o), 1.3, 0.26), s['t_e'] + 0.02, pan=-0.15)
# заголовок, итог, карточка
for k_, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5)]):
    put(marimba(f(n, o), 1.4, 0.22), 0.1 + 0.15 * k_, pan=-0.2 + 0.2 * k_)
for k_, (n, o) in enumerate([('C', 5), ('G', 5), ('C', 6), ('E', 6)]):
    put(marimba(f(n, o), 1.6, 0.2), TL.T_SUM0 + 0.06 * k_)
for k_, n in enumerate(['C', 'E', 'G', 'C']):
    put(marimba(f(n, 5 if k_ < 3 else 6), 1.6, 0.2), TL.T_CARD + 0.08 * k_)
# фон
beat = 60 / 96; t = 0.6; k_ = 0
prog = [['C', 'E', 'G', 'E'], ['A', 'C', 'E', 'C'], ['F', 'A', 'C', 'A'], ['G', 'B', 'D', 'B']]
while t < DUR - 0.8:
    ch = prog[(k_ // 8) % 4]
    put(marimba(f(ch[k_ % 4], 4 + (1 if k_ % 4 else 0)), 0.8, 0.06), t, pan=0.25 if k_ % 2 else -0.25)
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
