"""Музыка и звуки рилса «Ёлка-карусель» (24 к/с, длина из timeline.json) -> audio.wav.
Спокойная «музыкальная шкатулка» в пентатонике + бубенцы; гул мотора и щелчки взмахов — по тому же углу вала, что в scene.py."""
import os, sys, wave, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TL = json.load(open(os.path.join(HERE, 'timeline.json')))
SR, FPS = 44100, TL['fps']
FRAMES = TL['frames']
DUR = FRAMES / FPS + 0.3
N = int(SR * DUR)
rng = np.random.default_rng(12)
L = np.zeros(N); R = np.zeros(N)


def t_(n): return np.arange(n) / SR
def sec(f): return (f - 1) / FPS


def add(sig, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= N or i < 0:
        return
    sig = sig[: N - i]
    L[i:i + len(sig)] += sig * gain * (1 - max(0, pan))
    R[i:i + len(sig)] += sig * gain * (1 + min(0, pan))


def lp(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR); y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc; y[i] = acc
    return y


def note(m): return 440.0 * 2 ** ((m - 69) / 12)


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


# ------------------------------------------------------------- угол вала (как в scene.py)
S0 = TL['start']; A0, A1, B0, B1 = TL['slow']; SLOW = TL['slow_speed']


def speed(f):
    if f < S0:
        return 0.0
    v = ease((f - S0) / 10)
    if A0 <= f < A1:
        v *= 1 - (1 - SLOW) * ease((f - A0) / (A1 - A0))
    elif A1 <= f < B0:
        v *= SLOW
    elif B0 <= f < B1:
        v *= SLOW + (1 - SLOW) * ease((f - B0) / (B1 - B0))
    return v


# ------------------------------------------------------------- музыка: шкатулка, 84 BPM, мажорная пентатоника
BPM = 84; BEAT = 60 / BPM; S8 = BEAT / 2


def musicbox(f, d=1.2):
    n = int(d * SR); t = t_(n)
    w = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 3.01 * t) * np.exp(-t * 9) + 0.12 * np.sin(2 * np.pi * f * 5.4 * t) * np.exp(-t * 20)
    return w * np.minimum(1, t / 0.002) * np.exp(-t * 3.2)


def pad(f, d):
    n = int(d * SR); t = t_(n)
    w = sum(np.sin(2 * np.pi * f * k * t + k) / k for k in (1, 2, 3)) * (1 + 0.15 * np.sin(2 * np.pi * 4.5 * t))
    env = np.minimum(1, t / 0.6) * np.minimum(1, (d - t) / 0.6)
    return lp(w * env, 1600)


def bells():
    n = int(0.22 * SR); t = t_(n); x = rng.standard_normal(n)
    return (x - lp(x, 6500)) * np.exp(-t * 22) * 0.5


prog = [(60, [67, 72, 76]), (57, [64, 69, 72]), (53, [65, 69, 72]), (55, [67, 71, 74])]
melody = [76, 79, 81, 79, 76, 74, 72, 74, 76, 79, 84, 81, 79, 76, 74, 76]


def music(t0, t1, gain=1.0, bells_on=True):
    t = t0; step = 0
    while t < t1:
        bar = int((t - t0) / (4 * BEAT)) % 4
        root, chord = prog[bar]
        if step % 8 == 0:
            add(pad(note(root - 12), min(4 * BEAT + 0.4, t1 - t + 0.4)), t, 0.06 * gain)
            add(pad(note(chord[0] - 12), min(4 * BEAT + 0.4, t1 - t + 0.4)), t, 0.04 * gain)
        add(musicbox(note(chord[step % 3] + 12), 0.9), t, 0.05 * gain, pan=-0.3 if step % 2 else 0.3)
        if step % 2 == 0:
            add(musicbox(note(melody[(step // 2) % 16] + 12)), t, 0.11 * gain)
        if bells_on and step % 2 == 1:
            add(bells(), t, 0.05 * gain, pan=0.4)
        t += S8; step += 1


music(0.0, sec(A0), 1.0)
music(sec(A0) + 0.02, sec(B1), 0.55, bells_on=False)          # тише, пока показываем замедление
music(sec(B1), DUR - 0.2, 1.0)

# ------------------------------------------------------------- мотор и взмахи руки
th, mot, last = 0.0, np.zeros(N), 0
for f in range(2, FRAMES + 1):
    sp = speed(f); th += TL['rev_per_s'] * 360 / FPS * sp
    if int(th // 360) > last:                     # рука вверху -> мягкий пластмассовый «тук»
        last = int(th // 360)
        n = int(0.08 * SR); tt = t_(n)
        add((np.sin(2 * np.pi * 820 * tt) * 0.6 + np.sin(2 * np.pi * 1500 * tt) * 0.3) * np.exp(-tt * 55), sec(f), 0.1, pan=-0.3)
    if sp > 0.01:
        mot[int(sec(f) * SR):int(sec(f + 1) * SR)] = sp
tt = t_(N); env = lp(mot, 25)
ph = 2 * np.pi * np.cumsum(110 + 80 * env + 4 * np.sin(2 * np.pi * 0.6 * tt)) / SR
motor = (np.sin(ph) + 0.3 * np.sin(2 * ph) + 0.2 * lp(rng.standard_normal(N), 1500)) * env
L += motor * 0.05; R += motor * 0.05


def blip(f0, f1, d=0.08):
    n = int(d * SR); t = t_(n); fr = f0 + (f1 - f0) * t / d
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.minimum(1, t / 0.003) * np.exp(-t / (d * 0.45))


def chime(m, d=1.3, decay=3.0):
    n = int(d * SR); t = t_(n); fr = note(m)
    return (np.sin(2 * np.pi * fr * t) + 0.3 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 6)) * np.exp(-t * decay)


R0 = TL['rings'][0]
for i in range(3):                                            # датчик видит ладонь
    add(blip(1250, 1250, 0.06), sec(R0 + 4) + i * 0.12, 0.16)
for i, m in enumerate((79, 84, 88)):                          # старт мотора
    add(chime(m), sec(S0) + i * 0.07, 0.12)
for k, (a, b) in TL['cards'].items():                         # подписи появляются
    add(blip(620, 980, 0.07), sec(a), 0.1)
for i, m in enumerate((79, 84, 88, 91)):                      # финальная карточка
    add(chime(m), sec(TL['cards']['end'][0]) + i * 0.09, 0.14)

mix = np.stack([L, R], 1)
mix *= np.clip((DUR - t_(N)) / 0.5, 0, 1)[:, None]
mix = np.tanh(mix * 1.2) / np.tanh(1.2)
mix *= 0.89 / np.max(np.abs(mix))
out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, 'audio.wav')
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype('<i2').tobytes())
print('wrote', out, round(DUR, 2), 's')
