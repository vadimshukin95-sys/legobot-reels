"""Проверка всех 4 ячеек кодом:
1) BVH по треугольникам LDraw (в окружении с bpy — GitHub Actions), локально — проверка габаритов и зазоров,
2) точный профиль зубьев (GearProfile из gears8b/meshcheck.py) — проникновение зубьев в покое и при вращении,
3) ничего не уходит под стол y = 0.
python check_model.py [ячейки через запятую]"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'gears8b'))
sys.path.append(os.path.join(HERE, '..', 'gears8b', 'tools'))
import numpy as np, meshcheck as MC, klin4_model as M

try:
    import bvhmesh as B
    HAS_BVH = True
except Exception:
    B = None
    HAS_BVH = False

TS_STATIC = [0.0]
TS_WORK = np.linspace(3.8, 12.6, 45)
AXLES = ('3705.dat', '3706.dat', '3707.dat', '3708.dat', '3737.dat', '4519.dat', '32073.dat', '44294.dat',
         '87083.dat', '60485.dat', '32062.dat', '2780.dat', '6558.dat', '3749.dat', '3673.dat')


def fixed_pair(a, b):
    if a['part'] in AXLES or b['part'] in AXLES:
        return True
    # мотор сидит трубками на шипах своей подставки — штатное соединение
    if {a['group'], b['group']} == {'motor', 'frame'} and ('подставка мотора' in a['note'] or 'подставка мотора' in b['note']):
        return True
    return False


def aabb_overlap(va, vb, margin=1.5):
    mn_a, mx_a = va.min(0) + margin, va.max(0) - margin
    mn_b, mx_b = vb.min(0) + margin, vb.max(0) - margin
    ov = np.minimum(mx_a, mx_b) - np.maximum(mn_a, mn_b)
    return float(ov.min()) if np.all(ov > 0) else 0.0


def check_cell(c):
    key = M.cell_key(c)
    ts = TS_WORK if M.WORKS[key] else TS_STATIC
    print(f'=== {key} ({"РАБОТАЕТ" if M.WORKS[key] else "КЛИН"}): {M.NAMES[key]}', flush=True)
    below, seen = 0.0, {}
    for t in ts:
        P = M.build(key, float(t))
        W = [MC.verts(p['part']) @ p['rot'].T + p['pos'] for p in P]
        for v in W:
            below = max(below, float(v[:, 1].max()))
        if HAS_BVH:
            trees = [B.tree(p['part'], p['rot'], p['pos'], 0.97) for p in P]
            for i in range(len(P)):
                for j in range(i + 1, len(P)):
                    if P[i]['group'] == P[j]['group'] or fixed_pair(P[i], P[j]):
                        continue
                    n = len(trees[i].overlap(trees[j]))
                    if n:
                        k = (P[i]['note'], P[j]['note'])
                        seen.setdefault(k, []).append((round(float(t), 2), n))
        else:
            for i in range(len(P)):
                for j in range(i + 1, len(P)):
                    if P[i]['group'] == P[j]['group'] or fixed_pair(P[i], P[j]):
                        continue
                    # шестерни проверяем точным профилем ниже
                    if P[i]['part'] in ('3648b.dat', '10928.dat', '4716.dat') and P[j]['part'] in ('3648b.dat', '10928.dat', '4716.dat'):
                        continue
                    ov = aabb_overlap(W[i], W[j], margin=1.5)
                    if ov > 0.5:
                        k = (P[i]['note'], P[j]['note'])
                        seen.setdefault(k, []).append((round(float(t), 2), round(ov, 1)))
    print(f'  ниже стола: {below:.1f} LDU', 'OK' if below <= 0.6 else 'ДЕТАЛЬ ПОД СТОЛОМ!')
    if seen:
        for k, v in seen.items():
            print(f'  ПЕРЕСЕЧЕНИЕ {k[0]} × {k[1]}: {len(v)} моментов, пример {v[:3]}')
    else:
        print(f'  {"BVH" if HAS_BVH else "AABB"} пересечений нет — OK')

    # Точная проверка зубьев шестерён в покое и на ходу
    profs = {'3648b.dat': MC.GearProfile('3648b.dat', 24), '10928.dat': MC.GearProfile('10928.dat', 8)}
    max_pen = 0.0
    for t in (ts[::4] if len(ts) > 5 else ts):
        Pt = M.build(key, float(t))
        gt = [p for p in Pt if p['part'] in ('3648b.dat', '10928.dat')]
        for i in range(len(gt)):
            for j in range(i + 1, len(gt)):
                if gt[i]['group'] == gt[j]['group']:
                    continue
                if abs(gt[i]['pos'][2] - gt[j]['pos'][2]) > 15:
                    continue
                d_xy = np.linalg.norm(gt[i]['pos'][:2] - gt[j]['pos'][:2])
                if d_xy > 70:
                    continue
                W_j = MC.world(gt[j]['part'], gt[j]['pos'], gt[j]['rot'])
                pen = profs[gt[i]['part']].penetration(MC.local(W_j, gt[i]['pos'], gt[i]['rot']))
                max_pen = max(max_pen, pen)
                if pen > 0.35:
                    print(f'  ЗУБЬЯ t={t:.2f} {gt[i]["note"]} × {gt[j]["note"]}: проникновение {pen:.2f} LDU')
    print(f'  макс. проникновение зубьев: {max_pen:.2f} LDU', 'OK' if max_pen <= 0.35 else 'НУЖНА ФАЗА!')


if __name__ == '__main__':
    cells = sys.argv[1].split(',') if len(sys.argv) > 1 else M.ORDER
    for c in cells:
        check_cell(c)
