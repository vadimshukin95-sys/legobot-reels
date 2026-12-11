"""Сценарий рилса «Мотор по кругу — качает вверх-вниз» (SPIKE Prime, кривошипно-коромысловый механизм).
14,5 с, 30 к/с, 1080×1920. Blender рендерит прозрачную плашку 1080×1100 с тенью (верх в кадре MY = 410).
  0,0–2,2 с   хук, общий план, механизм уже плавно работает (24 об/мин)
  2,2–5,5 с   наезд на правую часть: пунктирный круг кривошипа + стрелка, затем стрелка шатуна
  5,5–9,2 с   отъезд на общий план: дуга качания балансира + стрелка хода штанги, «Кривошипно-коромысловый механизм»
  9,2–11,8 с  разгон до 42 об/мин, «Где в жизни?»: Нефтекачалка · Дворники авто · Швейная машинка
  11,8–14,5 с финальная карточка legobot.ru (2,7 с)
"""
import numpy as np
import pump_model as M

FPS = 30
DUR = 14.5
FRAMES = int(round(FPS * DUR))                # 435
PLATE_W, PLATE_H = 1080, 1100
PLATE_S, MY = 1.0, 340                        # полная ширина плашки: воздух под заголовком и 490 px снизу под стикеры
PLATE_X0 = 0.0
TABLE_Y = 0.0

RPM_SLOW = 24.0                               # спокойный темп для понимания (оборот за 2,5 с)
RPM_FAST = 42.0                               # бодрый финал на «Где в жизни?»
W_SLOW = RPM_SLOW * 2 * np.pi / 60.0
W_FAST = RPM_FAST * 2 * np.pi / 60.0

T_ZOOM0 = 2.2                                 # начало наезда на кривошип + шатун
T_ROD = 3.8                                   # смена акцента с кривошипа на шатун
T_OUT0 = 5.5                                  # отъезд на общий план + вывод
T_WHERE = 9.2                                 # «Где в жизни?» + ускорение
T_CARD, CARD_FADE = 11.8, 0.45

TITLE = ['МОТОР ПО КРУГУ —', 'КАЧАЕТ ВВЕРХ-ВНИЗ']

CAM_WIDE = dict(lon=-18.0, lat=14.0, dist=730.0, tg=(-4.0, -124.0, 82.0), lens=50.0)
CAM_CRANK = dict(lon=-13.0, lat=12.0, dist=555.0, tg=(46.0, -132.0, 56.0), lens=50.0)
CAM_MAIN = CAM_WIDE


def smooth(u):
    u = float(np.clip(u, 0.0, 1.0))
    return u * u * (3.0 - 2.0 * u)


def ease_out(u):
    u = float(np.clip(u, 0.0, 1.0))
    return 1.0 - (1.0 - u) ** 3


def motor_angle(t):
    """Угол кривошипа th (рад): ровно 24 об/мин до T_WHERE, плавный разгон до 42 об/мин, остановка на карточке."""
    th0 = 0.55                                # стартовая фаза: кривошип хорошо виден спереди-справа
    if t <= T_WHERE:
        return th0 + W_SLOW * t
    th = th0 + W_SLOW * T_WHERE
    dt_acc = 0.7
    if t <= T_WHERE + dt_acc:
        u = t - T_WHERE
        return th + W_SLOW * u + (W_FAST - W_SLOW) * u * u / (2.0 * dt_acc)
    th += (W_SLOW + W_FAST) * 0.5 * dt_acc
    t_off = T_CARD + 0.15
    if t <= t_off:
        return th + W_FAST * (t - T_WHERE - dt_acc)
    th += W_FAST * (t_off - T_WHERE - dt_acc)
    d = 0.8
    u = min(t - t_off, d)
    return th + W_FAST * (u - 0.5 * u * u / d)


def motor_speed(t, h=1e-3):
    return (motor_angle(t + h) - motor_angle(t - h)) / (2.0 * h)


def parts_at(t):
    th = motor_angle(t)
    return M.build(th), dict(theta=th)


def _lerp_cam(a, b, u):
    c = {k: a[k] + (b[k] - a[k]) * u for k in ('lon', 'lat', 'dist', 'lens')}
    c['tg'] = tuple(np.array(a['tg']) + (np.array(b['tg']) - np.array(a['tg'])) * u)
    return c


def cam_at(t):
    if t < T_ZOOM0:
        u = 0.0
    elif t < T_ZOOM0 + 0.9:
        u = smooth((t - T_ZOOM0) / 0.9)
    elif t < T_OUT0:
        u = 1.0
    elif t < T_OUT0 + 0.9:
        u = 1.0 - smooth((t - T_OUT0) / 0.9)
    else:
        u = 0.0
    c = _lerp_cam(CAM_WIDE, CAM_CRANK, u)
    c['lon'] += 1.6 * np.sin(t / DUR * np.pi)
    return c


def _b(p):
    p = np.asarray(p, float)
    return np.array([p[0], p[2], -p[1]]) / 20.0


def project(pts, t):
    c = cam_at(t)
    tg = _b(c['tg'])
    d = c['dist'] / 20.0
    lo, la = np.radians(c['lon']), np.radians(c['lat'])
    loc = tg + np.array([d * np.cos(la) * np.sin(lo), -d * np.cos(la) * np.cos(lo), d * np.sin(la)])
    f = tg - loc
    f /= np.linalg.norm(f)
    r = np.cross(f, [0.0, 0.0, 1.0])
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    fpx = c['lens'] / 36.0 * max(PLATE_W, PLATE_H)
    out = []
    for p in np.atleast_2d(pts):
        q = _b(p) - loc
        z = q @ f
        out.append((PLATE_W / 2.0 + (q @ r) / z * fpx, PLATE_H / 2.0 - (q @ u) / z * fpx))
    return np.array(out)


def screen(pts, t):
    s = project(pts, t) * PLATE_S
    s[:, 0] += PLATE_X0
    s[:, 1] += MY
    return s


if __name__ == '__main__':
    print('кадров:', FRAMES, 'длительность:', DUR, 'с')
    for t in (0.0, 3.0, 7.0, 10.5):
        pts = {'Л-В': (-190, -220, 50), 'П-В': (190, -220, 50), 'Л-Н': (-190, 0, 50),
               'O2': (M.O2[0], M.O2[1], 30), 'O4': (M.O4[0], M.O4[1], 30)}
        print(f't={t:4.1f}', {k: tuple(np.round(screen([v], t)[0])) for k, v in pts.items()})
