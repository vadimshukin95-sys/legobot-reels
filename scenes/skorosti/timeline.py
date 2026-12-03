"""Сценарий рилса «Одна ось — 6 скоростей» (EV3 45544) — общий для scene.py, overlay.py и audio.py.
30 к/с, 1080×1920. Мотор с шестерёнкой 8z по очереди касается шестерён ряда 40 → 24 → 20 → 16 → 12 → 8,
колесо-маховик разгоняется ступенями. Пока щуп переезжает, ряд крутится по инерции (затухает),
зацепление — в момент, когда зубья совпали по фазе (без проникновения). В конце — карточка legobot.ru.
python timeline.py — таблица событий."""
import os
import numpy as np
import skorosti_model as M

FPS = 30
PLATE_W, PLATE_H, MY = 1080, 1350, 330
W_M = M.MOTOR_RPM * 2 * np.pi / 60            # рад/с мотора
T_M0, T_M1 = 0.35, 0.75                       # разгон мотора
T_G0, STEP = 1.0, 1.75                        # первая шестерня и шаг между шестернями
T_APP, T_HOLD, T_LIFT, T_MOVE = 0.3, 1.05, 0.2, 0.2
LIFT = 34.0                                   # на сколько поднят щуп, LDU
TAU = 1.6                                     # затухание ряда без привода, с
T_SUM0, T_SUM1 = 11.35, 13.6                  # итог
T_CARD, CARD_FADE = 13.6, 0.45
DUR = T_CARD + 2.7
FRAMES = int(round(FPS * DUR))
PLATE_FIRST, PLATE_LAST = 0, FRAMES - 1
TITLE = ['ОДНА ОСЬ —', '6 СКОРОСТЕЙ']
NG = len(M.ROW)

CAM_MAIN = dict(lon=55.0, lat=21.0, dist=500.0, tg=(115.0, 25.0, 0.0), lens=50.0)
CAM_WIDE = dict(lon=50.0, lat=24.0, dist=820.0, tg=(200.0, 10.0, 0.0), lens=50.0)


def smooth(u):
    u = float(np.clip(u, 0, 1)); return u * u * (3 - 2 * u)


def ease_out(u):
    return 1 - (1 - u) ** 3


def motor_angle(t):
    """phi(t): разгон T_M0..T_M1, ровно до конца последнего касания, затем остановка за 0,4 с."""
    a, b = T_M0, T_M1
    t_off = T_G0 + (NG - 1) * STEP + T_APP + T_HOLD + 0.35
    def integ(x):
        if x <= a: return 0.0
        if x <= b: return 0.5 * (x - a) ** 2 / (b - a)
        base = 0.5 * (b - a)
        if x <= t_off: return base + (x - b)
        base += t_off - b; d = 0.4
        u = min(x - t_off, d)
        return base + u - 0.5 * u * u / d
    return W_M * integ(t)


def motor_speed(t, h=1e-3):
    return (motor_angle(t + h) - motor_angle(t - h)) / (2 * h)


# ---------- расписание касаний: время зацепления подбирается по фазе зубьев
def _build_schedule():
    sch = []
    dt = 1 / 2000
    a_row, w_row, t = 0.0, 0.0, 0.0
    for i in range(NG):
        z = M.ROW[i][0]; p = 2 * np.pi / z
        ao, po = M.phase_offsets(i)
        t_plan = T_G0 + i * STEP + T_APP
        # выбег до планового момента
        while t < t_plan:
            a_row += w_row * dt; w_row *= np.exp(-dt / TAU); t += dt
        # ждём, пока фаза совпадёт: a_row ≡ -phi*8/z + ao (mod p)
        while True:
            want = -(motor_angle(t) + po) * 8 / z + ao
            d = (a_row - want) % p
            if d < 0.02 or p - d < 0.02:
                break
            a_row += w_row * dt; w_row *= np.exp(-dt / TAU); t += dt
        t_e = t
        k = np.round((a_row - want) / p)
        C = ao + k * p                      # a_row = -(phi+po)*8/z + C при зацеплении
        t_r = t_e + T_HOLD                  # отрыв
        sch.append(dict(i=i, t_e=t_e, t_r=t_r, C=C))
        # состояние в момент отрыва
        while t < t_r:
            t += dt
        a_row = -(motor_angle(t) + po) * 8 / z + C
        w_row = -motor_speed(t) * 8 / z
    return sch, (t, a_row, w_row)


SCH, _END = _build_schedule()


def row_angle(t):
    """Угол вала ряда (рад) и номер включённой шестерни (или None)."""
    a_prev, w_prev, t_prev = 0.0, 0.0, 0.0
    for s in SCH:
        z = M.ROW[s['i']][0]; po = M.phase_offsets(s['i'])[1]
        if t < s['t_e']:
            dtt = t - t_prev
            return a_prev + w_prev * TAU * (1 - np.exp(-dtt / TAU)), None
        if t <= s['t_r']:
            return -(motor_angle(t) + po) * 8 / z + s['C'], s['i']
        a_prev = -(motor_angle(s['t_r']) + po) * 8 / z + s['C']
        w_prev = -motor_speed(s['t_r']) * 8 / z
        t_prev = s['t_r']
    dtt = t - t_prev
    return a_prev + w_prev * TAU * (1 - np.exp(-dtt / TAU)), None


def row_rpm(t, h=1e-3):
    return abs(row_angle(t + h)[0] - row_angle(t - h)[0]) / (2 * h) * 60 / (2 * np.pi)


def probe_state(t):
    """(номер шестерни под щупом, подъём dz, сдвиг dx) — щуп опускается к t_e, поднимается после t_r, едет к следующей."""
    if t < SCH[0]['t_e'] - T_APP:
        return 0, LIFT, 0.0
    for k, s in enumerate(SCH):
        t_dn0 = s['t_e'] - T_APP
        if t < t_dn0:                                    # переезд от предыдущей
            prev = SCH[k - 1]
            u = smooth((t - (prev['t_r'] + T_LIFT)) / T_MOVE)
            x0 = M.ROW[prev['i']][2]; x1 = M.ROW[s['i']][2]
            return s['i'], LIFT, (x0 - x1) * (1 - u)
        if t < s['t_e']:
            return s['i'], LIFT * (1 - smooth((t - t_dn0) / T_APP)), 0.0
        if t <= s['t_r']:
            return s['i'], 0.0, 0.0
        if k == len(SCH) - 1 or t < s['t_r'] + T_LIFT:
            lift = LIFT * smooth((t - s['t_r']) / T_LIFT)
            if k == len(SCH) - 1:
                lift = LIFT * 1.6 * smooth((t - s['t_r']) / 0.5)
            return s['i'], lift, 0.0
    return SCH[-1]['i'], LIFT, 0.0


def probe_radius_dz(i, dz):
    """Щуп стоит на радиусе своей шестерни; при переезде радиус плавно меняется (из dx видно, куда едет)."""
    return dz


def parts_at(t):
    i, dz, dx = probe_state(t)
    a, eng = row_angle(t)
    phi = motor_angle(t)
    ao, po = M.phase_offsets(i)
    # переезд: радиус щупа плавно переходит от предыдущей шестерни к новой
    if dx != 0.0:
        k = [s['i'] for s in SCH].index(i)
        d_prev, d_new = M.probe_d(SCH[k - 1]['i']), M.probe_d(i)
        u = 1 - dx / (M.ROW[SCH[k - 1]['i']][2] - M.ROW[i][2])
        dz = dz + (d_prev - d_new) * (1 - u)
    return M.build(i, phi, dz=dz, dx=dx, row_angle=a, p_off=po), dict(i=i, eng=eng, rpm=row_rpm(t))


def cam_at(t):
    if os.environ.get('CAM_CLOSE'):                       # проверка зацепления крупно: CAM_CLOSE=номер шестерни
        x = M.ROW[int(os.environ['CAM_CLOSE'])][2]
        return dict(lon=90.0, lat=0.0, dist=150.0, tg=(x, -30.0, 30.0), lens=30.0)
    u = smooth((t - 0.2) / 1.1)
    def lerp(a, b): return a + (b - a) * u
    c = {k: lerp(CAM_WIDE[k], CAM_MAIN[k]) for k in ('lon', 'lat', 'dist', 'lens')}
    c['tg'] = tuple(lerp(np.array(CAM_WIDE['tg']), np.array(CAM_MAIN['tg'])))
    return c


if __name__ == '__main__':
    print('кадров', FRAMES, 'длительность', DUR)
    for s in SCH:
        z = M.ROW[s['i']][0]
        print(f"{z:>2}z: зацепление {s['t_e']:.3f} с, отрыв {s['t_r']:.3f} с, обороты {row_rpm((s['t_e'] + s['t_r']) / 2):.0f}")
    for t in np.arange(0, DUR, 0.5):
        print(f'{t:5.2f}  щуп {probe_state(t)}  ряд {row_rpm(t):6.1f} об/мин  мотор {motor_speed(t) * 60 / 2 / np.pi:5.0f}')
