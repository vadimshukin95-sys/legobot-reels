"""Проверка пересечений по габаритам деталей LDraw (оси пропускаем — они проходят сквозь отверстия)."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'courier')); sys.path.insert(0, HERE)
import ldr, numpy as np, lebedka_model as M
BB = {}
def bb(part):
    if part not in BB:
        pts = np.array([q for c, poly in ldr.part_polys(part, 8) for q in poly]) * 20
        BB[part] = np.c_[pts[:, 0], -pts[:, 2], pts[:, 1]]
    return BB[part]
AX = {'44294.dat', '3706.dat', '87083.dat', '3737.dat'}
STUD = 4.5   # шипы входят в низ детали сверху — перекрытие по Y до 4 LDU нормально
bad = 0
for name, kw in [('напрямую', dict(motor_x=M.MOTOR_X0, geared=False)), ('передача', dict(motor_x=M.MOTOR_X1, geared=True))]:
    for th in np.linspace(0, 2 * np.pi, 7):
        P = M.build(th, **kw); boxes = []
        for p in P:
            w = bb(p['part']) @ p['rot'].T + p['pos']; boxes.append((w.min(0), w.max(0)))
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                a, b = P[i], P[j]
                if a['part'] in AX or b['part'] in AX or a['pos'][1] < -5000 or b['pos'][1] < -5000:
                    continue
                ov = np.minimum(boxes[i][1], boxes[j][1]) - np.maximum(boxes[i][0], boxes[j][0])
                if (ov > 1.5).all() and ov[1] > STUD and {a['group'], b['group']} not in ({'M', 'A'}, {'A', 'D24'}):
                    print(f"  [{name}] {a['note']} <-> {b['note']}  перекрытие {ov.round(1)}"); bad += 1
print('пересечений:', bad)
