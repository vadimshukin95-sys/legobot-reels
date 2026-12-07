"""Сценарий рилса «+1 шестерёнка = другая сторона» (WeDo 2.0) — общий для scene.py, overlay.py и audio.py.
30 к/с, 1080×1920; Blender рендерит плашку 1080×1350, в кадре она 92 % (x 43..1037, y 420..1662). Без вопросов к зрителю.
  0–1,3 с   ёлки уже крутятся в разные стороны, заголовок-хук
  1,3–4,3   камера ближе к шестерням: подписи «24 → 8» и «24 → 8 → 8», красные стрелки направления
  4,3–8,4   общий план: счётчики оборотов над ёлками тикают одинаково
  8,4–11,3  вывод: «Скорость та же. Меняется только направление» + «паразитная шестерня»
  11,3–14   карточка legobot.ru
python timeline.py — таблица событий и проверка проекции."""
import os
import numpy as np
import elki_model as M

FPS = 30
PLATE_W, PLATE_H = 1080, 1350
PLATE_S, MY = 0.92, 420                     # плашка в кадре: масштаб и верх (безопасная зона 9:16)
PLATE_X0 = (1080 - PLATE_W * PLATE_S) / 2
W_M = M.MOTOR_RPM * 2 * np.pi / 60          # рад/с вала мотора
T_LBL0, T_LBL1 = 1.3, 4.3                   # подписи передач
T_CNT0, T_CNT1 = 4.3, 8.4                   # счётчики оборотов
T_SUM0 = 8.4                                # вывод
T_ARR1 = 10.8                               # стрелки гаснут за 0,5 с до карточки
T_CARD, CARD_FADE = 11.3, 0.45
DUR = 14.0
FRAMES = int(round(FPS * DUR))
TITLE = ['+1 ШЕСТЕРЁНКА =', 'ДРУГАЯ СТОРОНА']
TREE_RPM = M.MOTOR_RPM * M.RATIO
TABLE_Y = 0.0

CAM_WIDE = dict(lon=-14.0, lat=17.0, dist=575.0, tg=(10.0, -190.0, 0.0), lens=50.0)
CAM_GEAR = dict(lon=-10.0, lat=22.0, dist=470.0, tg=(14.0, -205.0, 0.0), lens=50.0)
CAM_MAIN = CAM_WIDE


def smooth(u):
    u = float(np.clip(u, 0, 1)); return u * u * (3 - 2 * u)


def ease_out(u):
    return 1 - (1 - u) ** 3


def motor_angle(t):
    """Мотор крутится с первого кадра (хук: ёлки уже в движении), на карточке плавно останавливается."""
    t_off, d = T_CARD + 0.2, 0.8
    if t <= t_off:
        return W_M * (t + 0.35)
    u = min(t - t_off, d)
    return W_M * (t_off + 0.35 + u - 0.5 * u * u / d)


def motor_speed(t, h=1e-3):
    return (motor_angle(t + h) - motor_angle(t - h)) / (2 * h)


def tree_turns(t):
    """Сколько полных оборотов сделала ёлка с начала счёта (одинаково для обеих)."""
    if t < T_CNT0:
        return 0
    return int((motor_angle(t) - motor_angle(T_CNT0)) * M.RATIO / (2 * np.pi))


def parts_at(t):
    th = motor_angle(t)
    return M.build(th), dict(theta=th)


def _lerp_cam(a, b, u):
    c = {k: a[k] + (b[k] - a[k]) * u for k in ('lon', 'lat', 'dist', 'lens')}
    c['tg'] = tuple(np.array(a['tg']) + (np.array(b['tg']) - np.array(a['tg'])) * u)
    return c


def cam_at(t):
    if t < T_LBL0:
        u = 0.0
    elif t < T_LBL0 + 1.0:
        u = smooth((t - T_LBL0) / 1.0)
    elif t < T_CNT0 - 0.2:
        u = 1.0
    else:
        u = 1 - smooth((t - (T_CNT0 - 0.2)) / 1.0)
    c = _lerp_cam(CAM_WIDE, CAM_GEAR, u)
    c['lon'] += 2.0 * np.sin(t / DUR * np.pi)        # едва заметный дрейф: кадр живой
    return c


# ---------- проекция LDraw-точки на плашку (та же камера, что в scene.py)
def _b(p):                                            # LDraw -> Blender (в шипах)
    p = np.asarray(p, float); return np.array([p[0], p[2], -p[1]]) / 20.0


def project(pts, t):
    c = cam_at(t)
    tg = _b(c['tg']); d = c['dist'] / 20
    lo, la = np.radians(c['lon']), np.radians(c['lat'])
    loc = tg + np.array([d * np.cos(la) * np.sin(lo), -d * np.cos(la) * np.cos(lo), d * np.sin(la)])
    f = tg - loc; f /= np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r)
    u = np.cross(r, f)
    fpx = c['lens'] / 36.0 * max(PLATE_W, PLATE_H)
    out = []
    for p in np.atleast_2d(pts):
        q = _b(p) - loc
        z = q @ f
        out.append((PLATE_W / 2 + (q @ r) / z * fpx, PLATE_H / 2 - (q @ u) / z * fpx))
    return np.array(out)


def screen(pts, t):
    """В координатах кадра 1080×1920."""
    s = project(pts, t) * PLATE_S; s[:, 0] += PLATE_X0; s[:, 1] += MY; return s


if __name__ == '__main__':
    print('кадров', FRAMES, 'длительность', DUR, 'ёлки', TREE_RPM, 'об/мин')
    for t in np.arange(0, DUR, 0.5):
        print(f'{t:5.2f} мотор {motor_speed(t) * 60 / 2 / np.pi:5.1f} об/мин  оборотов ёлки {tree_turns(t)}')
    for t in (0.0, 2.5, 6.0):
        pts = {'верх ёлки 1': (M.X_A, -369, 0), 'верх ёлки 2': (M.X_B, -369, 0), 'стол слева': (-160, 0, 40),
               'стол справа': (160, 0, -40), '24z': (0, M.GEAR_Y, 0), 'паразитная': (M.X_I, M.GEAR_Y, 0)}
        print(t, {k: tuple(np.round(project([v], t)[0])) for k, v in pts.items()})
