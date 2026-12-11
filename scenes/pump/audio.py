"""«Мотор по кругу — качает вверх-вниз». python audio.py out.wav — синтез звука:
мягкий гул мотора SPIKE Prime, маримба в такт крайним точкам качания балансира (верх — выше, низ — ниже),
акценты на заголовке, стикерах и «Где в жизни?», фирменное арпеджио на финальной карточке legobot.ru."""
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL, pump_model as M

SR, DUR = 44100, TL.DUR
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)
NOTE = {n: 440.0 * 2 ** ((i - 9) / 12) for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def f(n, o):
    return NOTE[n] * 2 ** (o - 4)


def marimba(fr, dur=1.2, amp=0.3):
    t = np.arange(int(SR * dur)) / SR
    s = (np.sin(2 * np.pi * fr * t) * np.exp(-t * 3.2)
         + 0.35 * np.sin(2 * np.pi * fr * 3.93 * t) * np.exp(-t * 14)
         + 0.08 * np.sin(2 * np.pi * fr * 9.2 * t) * np.exp(-t * 40))
    return amp * np.minimum(1.0, t / 0.003) * s


def click(amp=0.16, fr=1200, seed=1):
    t = np.arange(int(SR * 0.06)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 130)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 65)
    return amp * (0.3 * noise + tone)


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N or i < 0:
        return
    s = sig[:N - i]
    L[i:i + len(s)] += s * (1.0 - pan)
    R[i:i + len(s)] += s * (1.0 + pan)


# ---- 1. Гул мотора по кривой скорости
tg = np.arange(0, DUR, 1 / 200)
m_rpm = np.array([TL.motor_speed(x) for x in tg]) * 60.0 / (2 * np.pi)
ts = np.arange(N) / SR
mr = np.interp(ts, tg, m_rpm)
fm = 82.0 + mr * 1.4
ph = 2 * np.pi * np.cumsum(fm) / SR
hum = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3.01 * ph)) * np.clip(mr / TL.RPM_FAST, 0, 1) * 0.032
L += hum
R += hum

# ---- 2. Мягкий ритм в крайних точках качания головы (верхняя и нижняя мёртвые точки)
dt = 1 / 240.0
tt = np.arange(0, TL.T_CARD, dt)
hy = np.array([M.kinematics(TL.motor_angle(x))[2][1] for x in tt])
dy = np.diff(hy)
for k in range(1, len(dy)):
    if dy[k - 1] < 0 and dy[k] >= 0:       # верхняя точка (min Y в LDraw)
        t_ev = tt[k]
        put(click(0.08, 1350, seed=k), t_ev, pan=-0.35)
        put(marimba(f('G', 5), 0.7, 0.09), t_ev, pan=-0.35)
    elif dy[k - 1] > 0 and dy[k] <= 0:     # нижняя точка (max Y в LDraw)
        t_ev = tt[k]
        put(click(0.10, 880, seed=k + 100), t_ev, pan=-0.35)
        put(marimba(f('C', 5), 0.7, 0.10), t_ev, pan=-0.35)

# ---- 3. Заголовок, стикеры, вывод, «Где в жизни?», карточка
for k, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5)]):
    put(marimba(f(n, o), 1.3, 0.24), 0.08 + 0.17 * k, pan=-0.2 + 0.2 * k)

put(marimba(f('E', 5), 1.0, 0.18), TL.T_ZOOM0 + 0.15, pan=0.25)
put(marimba(f('G', 5), 1.0, 0.18), TL.T_ROD + 0.1, pan=0.2)

for k, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5), ('C', 6)]):
    put(marimba(f(n, o), 1.5, 0.19), TL.T_OUT0 + 0.15 + 0.06 * k)

for k, (n, o) in enumerate([('D', 5), ('E', 5), ('G', 5)]):
    put(marimba(f(n, o), 0.9, 0.18), TL.T_WHERE + 0.35 + 0.38 * k, pan=-0.25 + 0.25 * k)

for k, (n, o) in enumerate([('C', 4), ('E', 4), ('G', 4), ('C', 5), ('E', 5), ('G', 5), ('C', 6)]):
    put(marimba(f(n, o), 2.2, 0.19), TL.T_CARD + 0.05 + 0.06 * k, pan=-0.4 + 0.13 * k)

# ---- 4. Фон: спокойное арпеджио маримбы
beat = 60.0 / 96.0
t = 0.45
k = 0
prog = [['C', 'E', 'G', 'E'], ['A', 'C', 'E', 'C'], ['F', 'A', 'C', 'A'], ['G', 'B', 'D', 'B']]
while t < TL.T_CARD + 0.3:
    ch = prog[(k // 8) % 4]
    put(marimba(f(ch[k % 4], 4 + (1 if k % 4 else 0)), 0.75, 0.065), t, pan=0.22 if k % 2 else -0.22)
    t += beat / 2.0
    k += 1


def reverb(x):
    y = x.copy()
    for d, g in ((0.031, 0.30), (0.047, 0.25), (0.071, 0.20), (0.113, 0.14)):
        i = int(d * SR)
        z = np.zeros_like(x)
        z[i:] = x[:-i] * g
        y += z
    return y


L, R = reverb(L), reverb(R)
fade = np.ones(N)
fl = int(0.6 * SR)
fade[-fl:] = np.linspace(1.0, 0.0, fl)
st = np.stack([L * fade, R * fade], 1)
st /= np.abs(st).max() / 0.85
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'sound.wav', 'wb') as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print('ok', N / SR)
