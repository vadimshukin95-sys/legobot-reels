"""Check all subparts, poses and durations before rendering."""

import sys
from pathlib import Path
import numpy as np
import timeline as t

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "courier"))
import ldr

seen = set()


def check(name):
    if name in seen:
        return
    seen.add(name)
    if not ldr._resolve(name):
        raise FileNotFoundError(name)
    for item in ldr._load(name):
        if item[0] == "sub":
            check(item[3])


assert len(t.parts) == 78
for name in sorted({p[1] for p in t.parts}):
    check(name)
    assert ldr.part_polys(name)
for i in range(t.PLATES):
    R = np.array([a[-1] for a in t.parts_at(i / t.FPS)])
    assert np.allclose(np.linalg.det(R), 1)
    assert np.isfinite(t.lens(i / t.FPS)).all()
assert np.allclose(t.poses(0)[3:], 0)
assert np.allclose(t.poses(16.5)[3:], t.tau)
print("OK", len(seen), "LDraw files,", t.PLATES, "poses")
