# -*- coding: utf-8 -*-
"""Проверка платы: пересечения дорожек, зазоры до падов и отверстий."""
import math, importlib.util, sys

spec = importlib.util.spec_from_file_location("gen", r"C:\All_study\vcp_motorbike\pcb\gen_tx_board.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

CLR = 0.6
pads = gen.pads
tracks = gen.tracks
holes = gen.holes

def seg_dist(p, a, b):
    px, py = p; ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    if L2 == 0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

def segs_cross(a, b, c, d):
    def ccw(p, q, r):
        return (r[1]-p[1])*(q[0]-p[0]) - (q[1]-p[1])*(r[0]-p[0])
    d1, d2 = ccw(c, d, a), ccw(c, d, b)
    d3, d4 = ccw(a, b, c), ccw(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))

errors = []
print("holes:", len(holes), holes)
print("tracks:", len(tracks), "pads:", len(pads))

# 1. дорожка-дорожка
for i, t1 in enumerate(tracks):
    for t2 in tracks[i+1:]:
        if t1["net"] == t2["net"]:
            continue
        need = CLR + (t1["w"] + t2["w"]) / 2
        if segs_cross(t1["a"], t1["b"], t2["a"], t2["b"]):
            errors.append(f"CROSS {t1['net']} x {t2['net']} at {t1['a']}-{t1['b']} / {t2['a']}-{t2['b']}")
            continue
        # близко, но не пересекаются
        d = min(seg_dist(t1["a"], t2["a"], t2["b"]), seg_dist(t1["b"], t2["a"], t2["b"]),
                seg_dist(t2["a"], t1["a"], t1["b"]), seg_dist(t2["b"], t1["a"], t1["b"]))
        if d < need:
            errors.append(f"NEAR {t1['net']}~{t2['net']} d={d:.2f} need {need:.2f} {t1['a']}-{t1['b']} / {t2['a']}-{t2['b']}")

# 2. дорожка - чужой пад
for t in tracks:
    for p in pads:
        if p["net"] == t["net"]:
            continue
        need = CLR + t["w"] / 2 + p["size"] / 2
        d = seg_dist((p["x"], p["y"]), t["a"], t["b"])
        if d < need:
            errors.append(f"PAD {p['net']}({p['x']:.2f},{p['y']:.2f}) vs {t['net']} d={d:.2f} need {need:.2f} seg {t['a']}-{t['b']}")

# 3. отверстия - дорожки/пады
for hx, hy in holes:
    for t in tracks:
        d = seg_dist((hx, hy), t["a"], t["b"])
        if d < 1.1 + t["w"] / 2 + 0.4:
            errors.append(f"HOLE({hx},{hy}) vs {t['net']} d={d:.2f}")
    for p in pads:
        d = math.hypot(hx - p["x"], hy - p["y"])
        if d < 1.1 + p["size"] / 2 + 0.4:
            errors.append(f"HOLE({hx},{hy}) vs pad {p['net']}({p['x']:.2f},{p['y']:.2f}) d={d:.2f}")

print("errors:", len(errors))
for e in errors:
    print(" -", e)
