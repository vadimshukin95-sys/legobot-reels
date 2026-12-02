"""Скорость падает — сила растёт. python audio.py out.wav — синтез звука рилса (всё кодом, чужой музыки нет):
фон — спокойная маримба; в начале мотор натужно гудит и упирается (гиря стоит); переезд мотора — мягкий «вжик»,
каждая упавшая шестерня — стук; на подъёме ровный гул и щелчки зубьев: 8z мотора — частые тихие, 24z барабана — редкие низкие.
В конце — аккорд под карточку с логотипом и затухание."""
import os, sys, numpy as np, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import timeline as TL
import lebedka_model as M

SR, DUR = 44100, TL.DUR
N = int(SR * DUR)
L = np.zeros(N); Rr = np.zeros(N)
NOTE = {n: 440 * 2 ** ((i - 9) / 12) for i, n in enumerate(['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B'])}


def f(name, octv):
    return NOTE[name] * 2 ** (octv - 4)


def marimba(fr, dur=1.2, amp=0.3):
    t = np.arange(int(SR * dur)) / SR
    env = np.minimum(1, t / 0.003)
    s = np.sin(2 * np.pi * fr * t) * np.exp(-t * 3.2) + 0.35 * np.sin(2 * np.pi * fr * 3.93 * t) * np.exp(-t * 14) \
        + 0.08 * np.sin(2 * np.pi * fr * 9.2 * t) * np.exp(-t * 40)
    return amp * env * s


def click(amp=0.25, fr=1700, seed=1):
    t = np.arange(int(SR * 0.08)) / SR
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(len(t)) * np.exp(-t * 120)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 60) + 0.5 * np.sin(2 * np.pi * fr * 0.47 * t) * np.exp(-t * 45)
    return amp * (0.35 * noise + tone)


def thud(amp=0.4, fr=180, seed=3):
    """Деталь встала на место: короткий пластиковый стук."""
    t = np.arange(int(SR * 0.18)) / SR
    rng = np.random.default_rng(seed)
    s = np.sin(2 * np.pi * fr * t) * np.exp(-t * 30) + 0.6 * np.sin(2 * np.pi * fr * 2.7 * t) * np.exp(-t * 55) \
        + 0.25 * rng.standard_normal(len(t)) * np.exp(-t * 200)
    return amp * s


def hum(t0, t1, amp=0.05, base=110, strain=0.0):
    """Гул мотора. strain > 0 — мотор упёрся: ниже тон и дрожание."""
    n = int((t1 - t0) * SR); t = np.arange(n) / SR
    env = np.minimum(1, np.minimum(t / 0.15, (t[-1] - t + 1e-9) / 0.2))
    fr = base * (1 - 0.25 * strain) * (1 + 0.03 * strain * np.sin(2 * np.pi * 11 * t))
    ph = 2 * np.pi * np.cumsum(fr) / SR
    s = np.sin(ph) + 0.6 * np.sin(2 * ph) + 0.35 * np.sin(3 * ph) + 0.15 * strain * np.sign(np.sin(ph))
    return amp * env * s


def whoosh(t0, dur=0.8, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR
    rng = np.random.default_rng(9)
    nz = np.convolve(rng.standard_normal(n), np.ones(40) / 40, 'same')
    env = np.sin(np.pi * t / dur) ** 2
    return amp * env * nz * 6


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N:
        return
    s = sig[:N - i]
    L[i:i + len(s)] += s * (1 - pan); Rr[i:i + len(s)] += s * (1 + pan)


# заголовок
for k, (n, o) in enumerate([('C', 5), ('E', 5), ('G', 5)]):
    put(marimba(f(n, o), 1.4, 0.3), 0.08 + 0.15 * k, pan=-0.2 + 0.2 * k)
# фаза 1: мотор упирается
put(hum(TL.T1_ON, TL.T1_OFF, 0.07, 120, strain=1.0), TL.T1_ON, pan=0.25)
put(thud(0.25, 140, 5), TL.T1_ON + 0.35, pan=0.3)                      # шнур натянулся
# переезд мотора и падение деталей
put(whoosh(TL.T_SLIDE0, TL.T_SLIDE1 - TL.T_SLIDE0, 0.05), TL.T_SLIDE0)
for k, (g, t0, d) in enumerate(TL.DROPS):
    put(thud(0.45, 200 + 40 * k, 11 + k), t0 + d, pan=-0.2 + 0.2 * k)
    put(marimba(f(['E', 'G', 'C'][k], 5 if k < 2 else 6), 0.9, 0.12), t0 + d + 0.02)
# фаза 2: ровный гул и зубья
put(hum(TL.T2_ON, TL.T2_STOP1, 0.045, 150), TL.T2_ON, pan=-0.2)


def teeth(ratio, n_teeth, amp, fr, pan, seed0, step=1 / 2000):
    prev = 0
    for t in np.arange(TL.T2_ON, TL.T2_STOP1 + 0.1, step):
        z = int(np.floor(abs(TL.state(t)['th'] * ratio) / (2 * np.pi / n_teeth) + 1e-9))
        if z != prev:
            put(click(amp, fr, seed=seed0 + z), t, pan=pan)
            prev = z


teeth(1.0, 8, 0.03, 3000, -0.35, 1000)                # 8z мотора
teeth(abs(M.RATIO['D']), 24, 0.22, 420, 0.35, 5000)    # 24z барабана
# карточка с логотипом
for k, n in enumerate(['C', 'E', 'G', 'C']):
    put(marimba(f(n, 5 if k < 3 else 6), 1.6, 0.2), TL.T_CARD + 0.08 * k)
# фон: спокойное арпеджио маримбы
bpm = 96; beat = 60 / bpm
prog = [['C', 'E', 'G', 'E'], ['A', 'C', 'E', 'C'], ['F', 'A', 'C', 'A'], ['G', 'B', 'D', 'B']]
t = 0.6; k = 0
while t < DUR - 0.8:
    ch = prog[(k // 8) % 4]; n = ch[k % 4]
    put(marimba(f(n, 4 + (1 if k % 4 else 0)), 0.8, 0.07), t, pan=0.25 if k % 2 else -0.25)
    t += beat / 2; k += 1
# подписи
for a, b, text, st in TL.CAPS:
    put(marimba(f('G', 5) if st != 'big' else f('C', 6), 1.0, 0.16), a + 0.05)
    if st == 'big':
        put(marimba(f('E', 6), 1.0, 0.13), a + 0.12); put(marimba(f('G', 6), 1.2, 0.1), a + 0.19)


def reverb(x):
    y = x.copy()
    for d, g in ((0.031, 0.32), (0.047, 0.27), (0.071, 0.22), (0.113, 0.16)):
        i = int(d * SR); z = np.zeros_like(x); z[i:] = x[:-i] * g; y += z
    return y


L, Rr = reverb(L), reverb(Rr)
fade = np.ones(N); fl = int(0.5 * SR); fade[-fl:] = np.linspace(1, 0, fl)
st = np.stack([L * fade, Rr * fade], 1)
st /= np.abs(st).max() / 0.85
pcm = (st * 32767).astype(np.int16)
with wave.open(sys.argv[1] if len(sys.argv) > 1 else 'sound.wav', 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('ok', N / SR)
