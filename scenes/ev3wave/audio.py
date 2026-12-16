from math import pi
from timeline import spin
import sys, numpy as np, wave
from types import SimpleNamespace

TL = SimpleNamespace(
    DUR=19,
    T_CARD=16.48,
    T_SUM0=13.93,
    SCH=[dict(i=i, t_e=t) for i, t in enumerate([1.43, 4.14, 5.86, 7.49, 9.09, 10.83])],
)
SR, DUR = 48000, TL.DUR
N = int(SR * DUR)
L = np.zeros(N)
R = np.zeros(N)
NOTE = {
    n: 440 * 2 ** ((i - 9) / 12)
    for i, n in enumerate(
        ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    )
}


def f(n, o):
    return NOTE[n] * 2 ** (o - 4)


def marimba(fr, dur=1.2, amp=0.3):
    t = np.arange(int(SR * dur)) / SR
    s = (
        np.sin(2 * np.pi * fr * t) * np.exp(-t * 3.2)
        + 0.35 * np.sin(2 * np.pi * fr * 3.93 * t) * np.exp(-t * 14)
        + 0.08 * np.sin(2 * np.pi * fr * 9.2 * t) * np.exp(-t * 40)
    )
    return amp * np.minimum(1, t / 0.003) * s


def click(amp=0.25, fr=1700, seed=1):
    t = np.arange(int(SR * 0.08)) / SR
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t * 120)
    tone = np.sin(2 * np.pi * fr * t) * np.exp(-t * 60) + 0.5 * np.sin(
        2 * np.pi * fr * 0.47 * t
    ) * np.exp(-t * 45)
    return amp * (0.35 * noise + tone)


def put(sig, t0, pan=0.0):
    i = int(t0 * SR)
    if i >= N:
        return
    s = sig[: N - i]
    L[i : i + len(s)] += s * (1 - pan)
    R[i : i + len(s)] += s * (1 + pan)


def mechanism():
    rng = np.random.default_rng(7053)
    sr = 48000
    N = 502 * 1600
    sig = np.zeros((N, 2))

    def knock(at, amp, f, pan=0):
        a = int(sr * at)
        x = np.arange(int(0.182 * sr)) / sr
        n = len(x)
        if a + n > N:
            return
        noise = rng.normal(size=n)
        y = (
            np.convolve(noise, [0.14, 0.28, 0.3, 0.2, 0.08], mode="same")
            * np.exp(-x * 550)
            * 1.3
        )
        for harmonic, w, damp in [
            (1, 0.5, 90),
            (1.72, 0.36, 103),
            (3.62, 0.24, 210),
            (5.2, 0.26, 181),
            (0.36, 0.34, 65),
        ]:
            y += (
                np.sin(2 * pi * x * f * harmonic + rng.uniform(-1, 1))
                * w
                * np.exp(-x * damp)
            )
        y *= amp * np.minimum(1, x * 13000)
        sig[a : a + n, 0] += y * (1 - pan)
        sig[a : a + n, 1] += y * (1 + pan)

    ts = np.arange(0, 7, 0.001)
    crank = np.array([spin(t) for t in ts])
    for j in range(40):
        t = np.interp((j + 0.5) / 40 * 2 * pi, crank, ts)
        knock(t, 0.069 * rng.uniform(0.6, 1.3), rng.uniform(660, 870), 0.18)
        knock(t + 0.018, 0.025, 560, 0.16)
    for i, t in enumerate(
        [0.35, 1.39, 3.8, 5.57, 6.6, 7.36, 8.94, 10.48, 12.05, 13.42, 14.61, 15.48]
    ):
        level = [
            0.13,
            0.46,
            0.48,
            0.27,
            0.25,
            0.49,
            0.48,
            0.54,
            0.42,
            0.29,
            0.21,
            0.08,
        ][i]
        knock(t, level, rng.uniform(490, 770), -0.18)
        knock(t + rng.uniform(0.022, 0.066), level * 0.72, rng.uniform(530, 810), 0.2)
        knock(t + 0.094, level * 0.15, 980, 0)
    for d, amp in [(11, 0.18), (24, 0.11), (36, 0.085), (49, 0.07), (78, 0.035)]:
        i = 48 * d
        sig[i:] += sig[:-i, ::-1] * amp
    sig += 0.0015 * rng.normal(size=sig.shape)
    sig *= np.minimum(1, np.minimum(np.arange(N), np.arange(N)[::-1]) / 5200)[:, None]
    sig = np.tanh(sig * 1.8) * 0.89
    return sig


old = mechanism()
L[: len(old)] += 0.45 * old[:, 0]
R[: len(old)] += 0.45 * old[:, 1]
notes = [("C", 5), ("D", 5), ("E", 5), ("G", 5), ("A", 5), ("C", 6)]
for s, (n, o) in zip(TL.SCH, notes):
    put(click(0.19, 900, seed=77 + s["i"]), s["t_e"])
    put(marimba(f(n, o), 1.3, 0.26), s["t_e"] + 0.02, pan=-0.15)
# заголовок, итог, карточка
for k_, (n, o) in enumerate([("C", 5), ("E", 5), ("G", 5)]):
    put(marimba(f(n, o), 1.4, 0.22), 0.1 + 0.15 * k_, pan=-0.2 + 0.2 * k_)
for k_, (n, o) in enumerate([("C", 5), ("G", 5), ("C", 6), ("E", 6)]):
    put(marimba(f(n, o), 1.6, 0.2), TL.T_SUM0 + 0.06 * k_)
for k_, n in enumerate(["C", "E", "G", "C"]):
    put(marimba(f(n, 5 if k_ < 3 else 6), 1.6, 0.2), TL.T_CARD + 0.08 * k_)
# фон
beat = 60 / 96
t = 0.6
k_ = 0
prog = [
    ["C", "E", "G", "E"],
    ["A", "C", "E", "C"],
    ["F", "A", "C", "A"],
    ["G", "B", "D", "B"],
]
while t < DUR - 0.8:
    ch = prog[(k_ // 8) % 4]
    put(
        marimba(f(ch[k_ % 4], 4 + (1 if k_ % 4 else 0)), 0.8, 0.06),
        t,
        pan=0.25 if k_ % 2 else -0.25,
    )
    t += beat / 2
    k_ += 1


def reverb(x):
    y = x.copy()
    for d, g in ((0.031, 0.32), (0.047, 0.27), (0.071, 0.22), (0.113, 0.16)):
        i = int(d * SR)
        z = np.zeros_like(x)
        z[i:] = x[:-i] * g
        y += z
    return y


L, R = reverb(L), reverb(R)
fade = np.ones(N)
fl = int(0.6 * SR)
fade[-fl:] = np.linspace(1, 0, fl)
st = np.stack([L * fade, R * fade], 1)
st /= np.abs(st).max() / 0.85
with wave.open(sys.argv[1] if len(sys.argv) > 1 else "sound.wav", "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes())
print("ok", N / SR)
