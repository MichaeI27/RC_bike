# -*- coding: utf-8 -*-
"""Две маски: механика (чёрное на белом) и медь (белое на чёрном). 1:1."""
import math, importlib.util
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

spec = importlib.util.spec_from_file_location("gen", r"C:\All_study\vcp_motorbike\pcb\gen_tx_board.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

PX = 60.0
W, H, PW, PH = 40.0, 82.0, 70.0, 34.0
GAP = 10.0
TOTAL_W = W + GAP + PW
TOTAL_H = H
DPI = 300
MM = 1 / 25.4

def fig_for(w_mm, h_mm):
    fig = plt.figure(figsize=(w_mm * MM, h_mm * MM), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w_mm); ax.set_ylim(h_mm, 0)
    ax.set_aspect("equal"); ax.axis("off")
    return fig, ax

def rectangles():
    return [(0, 0, W, H), (W + GAP, 0, W + GAP + PW, PH)]

def to_power(x, y):
    return W + GAP + (x - PX), y

def save(fig, path):
    fig.savefig(path, dpi=DPI, facecolor=fig.get_facecolor())
    plt.close(fig)

# ---------- 1. механика: чёрное на белом ----------
fig, ax = fig_for(TOTAL_W, TOTAL_H)
fig.patch.set_facecolor("white"); ax.set_facecolor("white")
for (x1, y1, x2, y2) in rectangles():
    ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, edgecolor="black", lw=0.8))
for (hx, hy) in gen.holes:
    x, y = (hx, hy) if hx <= W else to_power(hx, hy)
    ax.add_patch(Circle((x, y), 1.1, facecolor="black", edgecolor="none"))
for p in gen.pads:
    if p["drill"] > 0:
        x, y = (p["x"], p["y"]) if p["x"] <= W else to_power(p["x"], p["y"])
        ax.add_patch(Circle((x, y), p["drill"] / 2, facecolor="black", edgecolor="none"))
save(fig, r"C:\All_study\vcp_motorbike\pcb\mech_black_on_white.png")

# ---------- 2. медь: белое на чёрном ----------
fig, ax = fig_for(TOTAL_W, TOTAL_H)
fig.patch.set_facecolor("black"); ax.set_facecolor("black")
for (x1, y1, x2, y2) in rectangles():
    ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, edgecolor="white", lw=0.8))
for t in gen.tracks:
    (ax1, ay1), (ax2, ay2) = t["a"], t["b"]
    if ax1 <= W:
        x1, y1, x2, y2 = ax1, ay1, ax2, ay2
    else:
        x1, y1 = to_power(ax1, ay1); x2, y2 = to_power(ax2, ay2)
    ax.plot([x1, x2], [y1, y2], color="white", lw=t["w"] * 72 / 25.4, solid_capstyle="round")
for p in gen.pads:
    x, y = (p["x"], p["y"]) if p["x"] <= W else to_power(p["x"], p["y"])
    ax.add_patch(Circle((x, y), p["size"] / 2, facecolor="white", edgecolor="none"))
    if p["drill"] > 0:
        ax.add_patch(Circle((x, y), p["drill"] / 2, facecolor="black", edgecolor="none"))
for (hx, hy) in gen.holes:
    x, y = (hx, hy) if hx <= W else to_power(hx, hy)
    ax.add_patch(Circle((x, y), 1.1, facecolor="black", edgecolor="none"))
save(fig, r"C:\All_study\vcp_motorbike\pcb\copper_white_on_black.png")

print("ok", TOTAL_W, TOTAL_H)
