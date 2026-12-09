"""Проверка пересечения деталей по треугольникам (mathutils BVH): пересекаются ли поверхности."""
import sys; sys.path.insert(0, '/home/claude/legobot-reels/scenes/courier')
import numpy as np, ldr
import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
TRI = {}
def tris(part):
    if part not in TRI:
        V, F, idx = [], [], {}
        for c, pts in ldr.flatten(part):
            f = []
            for p in pts:
                q = tuple(round(x, 3) for x in p)
                if q not in idx: idx[q] = len(V); V.append(q)
                f.append(idx[q])
            if len(set(f)) >= 3: F.append(f)
        TRI[part] = (np.array(V, float), F)
    return TRI[part]
def tree(part, R, t, k=1.0):
    V, F = tris(part)
    W = (V * k) @ np.asarray(R).T + np.asarray(t)
    return BVHTree.FromPolygons([tuple(v) for v in W], F, epsilon=0.0)
def hit(pa, Ra, ta, pb, Rb, tb, k=1.0):
    return len(tree(pa, Ra, ta).overlap(tree(pb, Rb, tb, k)))
