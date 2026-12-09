"""Проверка модели кодом по всему ролику (BVH по треугольникам LDraw):
1) движущиеся группы не пересекаются с рамой и друг с другом (детали уменьшены на 3 % — касание и посадка на ось не считаются),
2) ничего не уходит под стол.
Пары, которые соединены по замыслу (ось в отверстии, штифт в балке), перечислены в ALLOW.
python check_model.py [ячейки через запятую]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'tools'))
import numpy as np, meshcheck as MC, g2_model as M
import bvhmesh as B

TS = np.linspace(0, 18.6, 63)
AXLES = ('3705.dat', '3706.dat', '3707.dat', '3708.dat', '3737.dat', '4519.dat', '32073.dat', '44294.dat', '87083.dat',
         '60485.dat', '32062.dat', '2780.dat', '6558.dat', '3749.dat', '3673.dat')


def fixed_pair(a, b):
    """Ось/штифт в отверстии — соединение по конструкции, не столкновение."""
    if a['part'] in AXLES or b['part'] in AXLES:
        return True
    if a['note'].startswith('мотор:') and b['note'].startswith('мотор:'):
        return True                                   # корпус и ротор мотора — одна деталь
    if {a['part'], b['part']} == {'33299a.dat', '32524.dat'}:
        return True                                   # палец кривошипа в отверстии тяги
    return False


def check(c):
    key = M.cell_key(c)
    print(f'=== {key}: {M.NAMES[key]} ({M.KITS[key]})', flush=True)
    below, seen = 0.0, {}
    for t in TS:
        P = [p for p in M.build(key, t) if p['part'] != 'ROPE']
        for p in P:
            below = max(below, (MC.verts(p['part']) @ p['rot'].T + p['pos'])[:, 1].max())
        trees = [B.tree(p['part'], p['rot'], p['pos'], 0.97) for p in P]
        for i in range(len(P)):
            for j in range(i + 1, len(P)):
                if P[i]['group'] == P[j]['group'] or fixed_pair(P[i], P[j]):
                    continue
                n = len(trees[i].overlap(trees[j]))
                if n:
                    k = (P[i]['note'], P[j]['note'])
                    seen.setdefault(k, []).append((round(float(t), 2), n))
    print(f'  ниже стола: {below:.1f} LDU', 'OK' if below <= 0.6 else 'ДЕТАЛЬ ПОД СТОЛОМ')
    for k, v in seen.items():
        print(f'  ПЕРЕСЕЧЕНИЕ {k[0]} × {k[1]}: {len(v)} моментов из {len(TS)}, пример {v[:3]}')
    if not seen:
        print('  пересечений нет')


if __name__ == '__main__':
    cells = sys.argv[1].split(',') if len(sys.argv) > 1 else M.ORDER
    for c in cells:
        check(c)
