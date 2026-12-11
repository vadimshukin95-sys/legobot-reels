"""Проверка модели scenes/pump кодом:
1) состав и цвета строго в пределах набора SPIKE Prime 45678;
2) ни одна деталь не уходит под стол (y <= 0.6 LDU);
3) BVH-проверка пересечений треугольников LDraw между движущимися группами и рамой по полному обороту.
python check_model.py
"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'courier'))
sys.path.insert(0, os.path.join(HERE, '..', 'gears8b'))
sys.path.insert(0, os.path.join(HERE, '..', 'gears8b', 'tools'))
import numpy as np
import pump_model as M, meshcheck as MC, bvhmesh as B

AXLES = ('3705.dat', '3707.dat', '2780.dat', '3749.dat')


def fixed_pair(a, b):
    if a['part'] in AXLES or b['part'] in AXLES:
        return True
    if a['note'].startswith('мотор:') and b['note'].startswith('мотор:'):
        return True
    return False


print('=== 1. Состав набора SPIKE Prime 45678 ===')
inv_ok = M.check_inventory()
assert inv_ok, 'Нарушен состав или цвет деталей SPIKE Prime 45678!'

print('=== 2. Проверка геометрии 32005.dat (шатун и штанга) ===')
V32 = MC.verts('32005.dat')
print('  32005.dat local bbox min:', np.round(V32.min(0), 2), 'max:', np.round(V32.max(0), 2))
V60 = MC.verts('60483.dat')
print('  60483.dat local bbox min:', np.round(V60.min(0), 2), 'max:', np.round(V60.max(0), 2))
V37 = MC.verts('3749.dat')
print('  3749.dat  local bbox min:', np.round(V37.min(0), 2), 'max:', np.round(V37.max(0), 2))

print('=== 3. Проверка пересечений (BVH, 48 фаз оборота) и стола ===')
below = -1e9
seen = {}
THS = np.linspace(0, 2 * np.pi, 48, endpoint=False)
for th in THS:
    P = M.build(th)
    for p in P:
        below = max(below, float((MC.verts(p['part']) @ p['rot'].T + p['pos'])[:, 1].max()))
    trees = [B.tree(p['part'], p['rot'], p['pos'], 0.96) for p in P]
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            if P[i]['group'] == P[j]['group'] or fixed_pair(P[i], P[j]):
                continue
            n = len(trees[i].overlap(trees[j]))
            if n:
                k = (P[i]['note'], P[j]['note'])
                seen.setdefault(k, []).append((round(float(np.degrees(th)), 1), n))

print(f'  ниже стола (макс Y): {below:.2f} LDU', 'OK' if below <= 0.6 else 'ДЕТАЛЬ ПОД СТОЛОМ!')
if seen:
    for k, v in seen.items():
        print(f'  ПЕРЕСЕЧЕНИЕ {k[0]} × {k[1]}: {len(v)} фаз из {len(THS)}, пример {v[:3]}')
    sys.exit(1)
else:
    print('  пересечений нет (OK)')
if below > 0.6:
    sys.exit(1)
