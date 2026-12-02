"""Сценарий рилса «Скорость падает — сила растёт» (лебёдка WeDo 2.0) — общий для scene.py, overlay.py и audio.py.
14,4 с, 30 к/с, 1080×1920. Только факт, без вопросов к зрителю.
  0,0–3,4  мотор стоит прямо на оси барабана: дёргается, шнур натянут, гиря не отрывается от стола
  3,4–5,6  мотор переезжает на 4 шипа влево, на место падают ось M (8z), ось A (24z + 8z) и 24z на барабан
  5,8–11,5 тот же мотор через 9:1 — гиря медленно ползёт вверх. Скорость реальная (~90 об/мин на моторе,
           ≈18°/кадр — меньше половины шага зуба 8z, поэтому шестерня не «стробит» назад)
  11,9–14,4 карточка «Больше механизмов — legobot.ru»
Камера: общий план (видно и механизм, и гирю), на сборке шестерён — наезд на механизм и обратно."""
import os
import numpy as np
import lebedka_model as M

FPS, DUR = 30, 14.4
FRAMES = int(round(FPS * DUR))                # 432
PLATE_W, PLATE_H, MY = 1080, 1920, 0          # плашка модели и её верх в кадре
PLATE_FIRST, PLATE_LAST = 0, FRAMES - 1

# --- фаза 1: напрямую
T1_ON, T1_OFF = 0.6, 3.0                      # мотор включён
TAKEUP = np.radians(7.0)                      # выбирает слабину шнура и упирается
# --- переход
T_SLIDE0, T_SLIDE1 = 3.4, 4.2                 # мотор едет с оси D на ось M
DROPS = [('M', 4.15, 0.45), ('A', 4.55, 0.45), ('D24', 4.95, 0.45)]   # (группа, начало, длительность падения)
DROP_H = 260.0                                # с какой высоты падают детали (LDU)
# --- фаза 2: подъём
T2_ON, T2_RAMP, T2_STOP0, T2_STOP1 = 5.8, 0.5, 11.0, 11.5
LIFT = 70.0                                   # на сколько поднимается гиря (LDU, 2,8 см)
SPEEDUP = 1                                   # без ускорения
T_CARD, CARD_FADE = 11.9, 0.45

TITLE = ['СКОРОСТЬ ПАДАЕТ —', 'СИЛА РАСТЁТ']
BADGES = [  # (ось, текст, время появления)
    ('A', '÷3', 6.3), ('D', '÷9', 6.8),
]
CAPS = [  # (начало, конец, текст, стиль)
    (0.5, 3.2, 'Мотор напрямую —\nгруз не поднимается', 'white'),
    (3.5, 5.6, '2 пары шестерёнок\n8 зубьев → 24 зуба', 'sun'),
    (6.0, 8.0, 'Каждая пара медленнее\nв 3 раза: 3 × 3 = 9', 'big'),
    (8.2, 9.9, 'Скорость ниже в 9 раз —\nсила больше в 9 раз', 'sun'),
    (10.1, 11.8, 'Так работают лебёдки,\nкраны и подъёмники', 'white'),
]

# камера: общий план и наезд на механизм на время сборки
WIDE = dict(lat=14.0, lon=-12.0, dist=1270.0, target=np.array([-5.0, 80.0, -60.0]), fov=32.4)
CLOSE = dict(lat=17.0, lon=-16.0, dist=620.0, target=np.array([5.0, -30.0, -80.0]), fov=32.4)
T_IN0, T_IN1, T_OUT0, T_OUT1 = 4.1, 4.65, 5.6, 6.2   # наезд — после переезда мотора (его видно на общем плане)


def smooth(u):
    u = float(np.clip(u, 0, 1))
    return u * u * (3 - 2 * u)


def ease_out(u):
    u = float(np.clip(u, 0, 1))
    return 1 - (1 - u) ** 3


def _ramp_int(x, a0, ramp, s0, s1):
    """∫ скорости (1 — полная) от 0 до x: линейный разгон a0..a0+ramp, плавная остановка s0..s1."""
    if x <= a0:
        return 0.0
    a1 = a0 + ramp
    if x <= a1:
        return 0.5 * (x - a0) ** 2 / ramp
    base = 0.5 * ramp
    if x <= s0:
        return base + (x - a1)
    base += s0 - a1
    d = s1 - s0
    if x <= s1:
        u = x - s0
        return base + u - 0.5 * u * u / d
    return base + 0.5 * d


_FULL2 = _ramp_int(99, T2_ON, T2_RAMP, T2_STOP0, T2_STOP1)
OMEGA2 = (LIFT / M.R_ROPE) / M.RATIO['D'] / _FULL2     # рад/с мотора на подъёме (в ролике, с ускорением)


def state(t):
    """-> dict: th (угол мотора), geared, motor_x, drop, lift."""
    if t < T_SLIDE0:                           # фаза 1: упёрся и дрожит
        if t < T1_ON:
            th = 0.0
        elif t < T1_ON + 0.35:
            th = TAKEUP * ease_out((t - T1_ON) / 0.35)
        elif t < T1_OFF:
            th = TAKEUP + np.radians(0.9) * np.sin(2 * np.pi * 11 * (t - T1_ON)) * (0.6 + 0.4 * np.sin(7 * t))
        else:
            th = TAKEUP * (1 - smooth((t - T1_OFF) / 0.3))   # мотор выключили — шнур отпустил
        return dict(th=th, geared=False, motor_x=M.MOTOR_X0, drop={}, lift=0.0)
    u = smooth((t - T_SLIDE0) / (T_SLIDE1 - T_SLIDE0))
    mx = M.MOTOR_X0 + (M.MOTOR_X1 - M.MOTOR_X0) * u
    drop = {}
    for g, t0, d in DROPS:
        v = np.clip((t - t0) / d, 0, 1)
        drop[g] = DROP_H * (1 - v) ** 2 if v < 1 else 0.0       # падение с ускорением, без отскока
        if t < t0:
            drop[g] = 1e4                                        # ещё не появилась (убрана за кадр)
    drop['M'] = max(drop.get('M', 0), 0)
    th = OMEGA2 * _ramp_int(t, T2_ON, T2_RAMP, T2_STOP0, T2_STOP1)
    lift = th * M.RATIO['D'] * M.R_ROPE
    return dict(th=th, geared=True, motor_x=mx, drop=drop, lift=lift)


def parts_at(t):
    s = state(t)
    return M.build(s['th'], motor_x=s['motor_x'], geared=s['geared'], drop=s['drop']), s


def cam(t):
    if t < T_IN0 or t >= T_OUT1:
        u = 0.0
    elif t < T_IN1:
        u = smooth((t - T_IN0) / (T_IN1 - T_IN0))
    elif t < T_OUT0:
        u = 1.0
    else:
        u = 1 - smooth((t - T_OUT0) / (T_OUT1 - T_OUT0))
    if os.environ.get('CAM') == 'close':
        u = 1.0
    c = {k: (WIDE[k] * (1 - u) + CLOSE[k] * u) for k in ('lat', 'lon', 'dist', 'fov')}
    c['target'] = WIDE['target'] * (1 - u) + CLOSE['target'] * u
    return c


def eye_target(t):
    c = cam(t)
    tg = c['target']
    la, lo = np.radians(c['lat']), np.radians(c['lon'])
    eye = tg + c['dist'] * np.array([np.sin(lo) * np.cos(la), -np.sin(la), -np.cos(lo) * np.cos(la)])
    return eye, tg


def look_at(eye, target, up=(0, -1, 0)):
    eye, target, up = map(lambda v: np.array(v, float), (eye, target, up))
    f = target - eye; f /= np.linalg.norm(f)
    s = np.cross(f, up); s /= np.linalg.norm(s)
    u = np.cross(s, f)
    V = np.eye(4)
    V[0, :3], V[1, :3], V[2, :3] = s, u, -f
    V[:3, 3] = -V[:3, :3] @ eye
    return V


def perspective(fovy, aspect, near=50, far=8000):
    f = 1 / np.tan(np.radians(fovy) / 2)
    P = np.zeros((4, 4))
    P[0, 0] = f / aspect; P[1, 1] = f
    P[2, 2] = (far + near) / (near - far); P[2, 3] = 2 * far * near / (near - far); P[3, 2] = -1
    return P


def VP_at(t):
    eye, tg = eye_target(t)
    return perspective(cam(t)['fov'], PLATE_W / PLATE_H) @ look_at(eye, tg)


def project(t, pts):
    """LDraw-точки -> пиксели кадра 1080×1920 (с учётом места плашки)."""
    pts = np.atleast_2d(np.asarray(pts, float))
    hp = np.c_[pts, np.ones(len(pts))] @ VP_at(t).T
    ndc = hp[:, :3] / hp[:, 3:4]
    return np.c_[(ndc[:, 0] + 1) / 2 * PLATE_W, (1 - ndc[:, 1]) / 2 * PLATE_H + MY]


if __name__ == '__main__':
    print('кадров', FRAMES, 'мотор на подъёме', round(OMEGA2 / 2 / np.pi, 2), 'об/с в ролике,',
          round(OMEGA2 / 2 / np.pi / SPEEDUP * 60), 'об/мин реально')
    for t in np.arange(0, DUR + 0.01, 0.5):
        s = state(t)
        print(f"{t:5.1f}  мотор {np.degrees(s['th']):8.1f}°  x {s['motor_x']:6.1f}  подъём {s['lift']:6.1f}  "
              f"падают {({k: round(v) for k, v in s['drop'].items() if v})}")
