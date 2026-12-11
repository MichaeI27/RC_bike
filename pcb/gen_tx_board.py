# -*- coding: utf-8 -*-
"""Две платы в одном файле: TX (36x82) и питание (70x22)."""
import os, zipfile
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

OUT = r"C:\All_study\vcp_motorbike\pcb"
W, H = 40.0, 82.0
PW, PH = 70.0, 34.0
TW_SIG, TW_PWR = 0.6, 0.6

NETS = ["", "GND", "+5V", "+3V3", "CE", "CSN", "SCK", "MOSI", "MISO",
        "SDA", "SCL", "VRX", "VRY", "VSENSE", "VBAT"]
NET_ID = {n: i for i, n in enumerate(NETS)}
pads, silk, holes, tracks = [], [], [], []

def add_pad(x, y, net, drill=1.0, size=1.8, shape="rect"):
    pads.append(dict(x=x, y=y, drill=drill, size=size, net=net, shape=shape))

def route(net, pts, w=TW_SIG):
    for a, b in zip(pts, pts[1:]):
        tracks.append(dict(net=net, a=a, b=b, w=w))

# ================= ОСНОВНАЯ ПЛАТА =================
for hx, hy in [(3, 14), (33, 14), (33, 22), (3, 45), (3, 60), (34, 60), (3, 72), (33, 72)]:
    holes.append((hx, hy))

nrf = [("CE", "CE"), ("CSN", "CSN"), ("SCK", "SCK"), ("MOSI", "MOSI"), ("MISO", "MISO"), ("IRQ", None)]
nrf_x = [8.5 + 2.2 + i * 2.54 for i in range(6)]
for (_, net), x in zip(nrf, nrf_x):
    add_pad(x, 11.3, net)
add_pad(24.7, 23.5, "+5V", drill=1.1, size=2.2)
add_pad(24.7, 20.96, "GND", drill=1.1, size=2.2)
silk.append((8.5, 0.0, 27.5, 26.0, "NRF adptr"))

# конденсатор 10 мкФ у NRF (шаг 2.5)
add_pad(30.5, 20.0, "+5V", drill=1.0, size=1.8)
add_pad(28.0, 20.0, "GND", drill=1.0, size=1.8)
silk.append((27.0, 19.0, 31.5, 21.5, "C1"))

esp_left = ["CE", "CSN", "SCK", "MOSI", "SDA", "SCL", None, None]
esp_right = ["+5V", "GND", "+3V3", None, "VSENSE", "MISO", "VRX", "VRY"]
esp_y = [32.0 + i * 2.54 for i in range(8)]
for y, n in zip(esp_y, esp_left):
    add_pad(12.38, y, n)
for y, n in zip(esp_y, esp_right):
    add_pad(27.62, y, n)
silk.append((11.0, 30.0, 29.0, 53.0, "ESP32-C3"))

st = ["GND", "+3V3", "VRX", "VRY", None]
st_x = [12.92 + i * 2.54 for i in range(5)]
for x, n in zip(st_x, st):
    add_pad(x, 55.0, n)
silk.append((5.0, 53.0, 31.0, 75.0, "STICK"))

ol = ["GND", "+3V3", "SCL", "SDA"]
ol_x = [14.19 + i * 2.54 for i in range(4)]
for x, n in zip(ol_x, ol):
    add_pad(x, 79.0, n)
silk.append((12.5, 76.0, 23.5, 81.5, "OLED"))

pw = ["+5V", "GND", "VSENSE"]
pw_y = [40.0, 42.5, 45.0]
for y, n in zip(pw_y, pw):
    add_pad(33.0, y, n)
silk.append((31.3, 38.5, 34.5, 46.5, "PWR"))

add_pad(17.0, 60.0, "+3V3", drill=1.1, size=2.2)
add_pad(17.0, 77.5, "+3V3", drill=1.1, size=2.2)
silk.append((16.0, 59.0, 18.0, 78.5, "JP1"))
add_pad(8.0, 41.5, "SDA", drill=1.1, size=2.2)
add_pad(8.0, 48.0, "SDA", drill=1.1, size=2.2)
silk.append((7.0, 40.5, 9.0, 49.0, "JP2"))

route("CE",   [(10.7, 11.3), (8.9, 11.3), (8.9, 31.5), (12.38, 31.5), (12.38, 32.0)])
route("CSN",  [(13.24, 11.3), (13.24, 27.5), (14.4, 27.5), (14.4, 34.54), (12.38, 34.54)])
route("SCK",  [(15.78, 11.3), (15.78, 29.0), (16.2, 29.0), (16.2, 37.08), (12.38, 37.08)])
route("MOSI", [(18.32, 11.3), (18.32, 30.5), (17.6, 30.5), (17.6, 39.62), (12.38, 39.62)])
route("MISO", [(20.86, 11.3), (20.86, 44.7), (27.62, 44.7)])
route("+5V",  [(33.0, 40.0), (33.0, 27.0), (24.7, 27.0), (24.7, 23.5)], TW_PWR)
route("+5V",  [(27.62, 27.0), (27.62, 32.0)], TW_PWR)
route("+5V",  [(33.0, 27.0), (30.5, 27.0), (30.5, 20.0)], TW_PWR)
route("+3V3", [(27.62, 37.08), (31.0, 37.08), (31.0, 62.0), (15.46, 62.0), (15.46, 55.0)], TW_PWR)
route("+3V3", [(15.46, 55.0), (15.46, 60.0), (17.0, 60.0)], TW_PWR)
route("+3V3", [(17.0, 77.5), (17.0, 79.0), (16.73, 79.0)], TW_PWR)
route("SDA",  [(12.38, 42.16), (12.38, 41.5), (8.0, 41.5)])
route("SDA",  [(8.0, 48.0), (8.0, 71.0), (21.81, 71.0), (21.81, 79.0)])
route("SCL",  [(12.38, 44.7), (5.0, 44.7), (5.0, 73.0), (19.27, 73.0), (19.27, 79.0)])
route("VRX",  [(27.62, 47.24), (18.0, 47.24), (18.0, 55.0)])
route("VRY",  [(27.62, 49.78), (29.0, 49.78), (29.0, 59.5), (20.54, 59.5), (20.54, 55.0)])


# ================= ПЛАТА ПИТАНИЯ =================
PX = 60.0
for hx in (PX + 4, PX + 66):
    holes.append((hx, PH - 2.0))

# TP4056: Type-C слева (край), пады справа
silk.append((PX + 2, 1.0, PX + 28, 20.0, "TP4056 Type-C"))
add_pad(PX + 28, 4.0, "VBAT", drill=1.1, size=2.0)     # OUT+
add_pad(PX + 28, 9.0, "VBAT", drill=1.1, size=2.0)     # B+
add_pad(PX + 28, 13.0, "GND", drill=1.1, size=2.0)     # B-
add_pad(PX + 28, 17.0, "GND", drill=1.1, size=2.0)     # OUT-
# MT3608 (повёрнут: VIN слева, VOUT справа)
silk.append((PX + 34, 2.0, PX + 66, 19.0, "MT3608"))
add_pad(PX + 34, 4.0, "VBAT", drill=1.1, size=2.0)     # VIN+
add_pad(PX + 34, 17.0, "GND", drill=1.1, size=2.0)     # VIN-
add_pad(PX + 66, 4.0, "+5V", drill=1.1, size=2.0)      # VOUT+
add_pad(PX + 66, 17.0, "GND", drill=1.1, size=2.0)     # VOUT-
# конденсатор 100 мкФ (шаг 5)



# выходные контакты на основную плату (справа)
add_pad(PX + 69, 9.0, "+5V", drill=1.1, size=2.0)
add_pad(PX + 69, 12.0, "GND", drill=1.1, size=2.0)
add_pad(PX + 69, 15.0, "VSENSE", drill=1.1, size=2.0)
# делитель 47к/10к на плате питания
add_pad(89.0, 24.0, "VBAT", drill=1.0, size=1.8)
add_pad(89.0, 27.0, "VSENSE", drill=1.0, size=1.8)
add_pad(91.0, 27.0, "VSENSE", drill=1.0, size=1.8)
add_pad(91.0, 30.0, "GND", drill=1.0, size=1.8)
silk.append((88.0, 23.0, 92.0, 31.0, "R1/R2"))

route("VBAT", [(PX + 28, 4.0), (PX + 34, 4.0)], TW_PWR)
route("VBAT", [(PX + 28, 9.0), (86.0, 9.0), (86.0, 24.0), (89.0, 24.0)])
route("VSENSE", [(89.0, 27.0), (91.0, 27.0)])
route("VSENSE", [(92.0, 27.0), (92.0, 21.0), (PX + 69, 21.0), (PX + 69, 15.0)])

route("GND",  [(PX + 28, 17.0), (PX + 34, 17.0)], TW_PWR)

route("+5V",  [(PX + 66, 4.0), (PX + 66, 9.0), (PX + 69, 9.0)], TW_PWR)

route("GND",  [(PX + 66, 17.0), (PX + 66, 12.0), (PX + 69, 12.0)], TW_PWR)

# --- зеркало по X: медь сверху, детали снизу ---
def _mx(x):
    return 40.0 - x if x <= 40.0 else 190.0 - x

for p in pads:
    p["x"] = _mx(p["x"])
holes[:] = [(_mx(hx), hy) for hx, hy in holes]
for t in tracks:
    t["a"] = (_mx(t["a"][0]), t["a"][1])
    t["b"] = (_mx(t["b"][0]), t["b"][1])
for i, (x1, y1, x2, y2, lab) in enumerate(silk):
    a_, b_ = _mx(x1), _mx(x2)
    silk[i] = (min(a_, b_), y1, max(a_, b_), y2, lab)

def kicad():
    L = []; a = L.append
    a('(kicad_pcb (version 20171130) (host pcbnew "(5.1.10)-1")')
    a('  (general (thickness 1.6))')
    a('  (paper "A4")')
    a('  (layers (0 F.Cu signal) (31 B.Cu signal) (36 B.SilkS user) (37 F.SilkS user) (44 Edge.Cuts user))')
    a('  (setup (last_trace_width 0.6) (trace_clearance 0.6))')
    for n in NETS:
        a('  (net %d "%s")' % (NET_ID[n], n))
    for i, (hx, hy) in enumerate(holes):
        a('  (module "TX:HoleM2" (layer B.Cu) (tedit 0) (tstamp %d)' % (1000 + i))
        a('    (at %.2f %.2f)' % (hx, hy))
        a('    (fp_text reference H%d (at 0 -2.5) (layer B.SilkS) hide (effects (font (size 1 1) (thickness 0.15))))' % (i + 1))
        a('    (fp_text value M2 (at 0 2.5) (layer B.SilkS) hide (effects (font (size 1 1) (thickness 0.15))))')
        a('    (pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers *.Cu *.Mask))')
        a('  )')
    for (x1, y1, x2, y2) in [(0, 0, W, 0), (W, 0, W, H), (W, H, 0, H), (0, H, 0, 0),
                             (PX, 0, PX + PW, 0), (PX + PW, 0, PX + PW, PH),
                             (PX + PW, PH, PX, PH), (PX, PH, PX, 0)]:
        a('  (gr_line (start %.2f %.2f) (end %.2f %.2f) (layer Edge.Cuts) (width 0.1))' % (x1, y1, x2, y2))

    def fp(name, ref, plist):
        a('  (module "TX:%s" (layer B.Cu) (tedit 0) (tstamp %d)' % (name, abs(hash((ref, len(plist)))) % 900000 + 10000))
        a('    (at 0 0)')
        a('    (fp_text reference %s (at 0 -2) (layer B.SilkS) hide (effects (font (size 1 1) (thickness 0.15))))' % ref)
        a('    (fp_text value %s (at 0 2) (layer B.SilkS) hide (effects (font (size 1 1) (thickness 0.15))))' % name)
        for i, (px, py, net, drill, size, shape) in enumerate(plist, 1):
            netpart = ' (net %d "%s")' % (NET_ID[net], net) if net else ''
            a('    (pad %d thru_hole %s (at %.2f %.2f) (size %.2f %.2f) (drill %.2f) (layers *.Cu *.Mask)%s)' %
              (i, shape, px, py, size, size, drill, netpart))
        a('  )')

    fp("NRF_SIG", "J1", [(x, 11.3, n, 1.0, 1.8, "rect") for (_, n), x in zip(nrf, nrf_x)])
    fp("NRF_PWR", "J5", [(24.7, 23.5, "+5V", 1.1, 2.2, "oval"), (24.7, 20.96, "GND", 1.1, 2.2, "oval")])
    fp("OLED_1x4", "J2", [(x, 79.0, n, 1.0, 1.8, "rect") for x, n in zip(ol_x, ol)])
    fp("STICK_1x5", "J3", [(x, 55.0, n, 1.0, 1.8, "rect") for x, n in zip(st_x, st)])
    fp("ESP32_2x8", "U1",
       [(12.38, y, n, 1.0, 1.8, "rect") for y, n in zip(esp_y, esp_left)] +
       [(27.62, y, n, 1.0, 1.8, "rect") for y, n in zip(esp_y, esp_right)])
    fp("PWR_1x3", "J4", [(33.0, y, n, 1.0, 1.8, "rect") for y, n in zip(pw_y, pw)])
    fp("JP1_2P", "JP1", [(17.0, 60.0, "+3V3", 1.1, 2.2, "oval"), (17.0, 77.5, "+3V3", 1.1, 2.2, "oval")])
    fp("JP2_2P", "JP2", [(8.0, 41.5, "SDA", 1.1, 2.2, "oval"), (8.0, 48.0, "SDA", 1.1, 2.2, "oval")])
    fp("C1_10uF", "C1", [(30.5, 20.0, "+5V", 1.0, 1.8, "rect"), (28.0, 20.0, "GND", 1.0, 1.8, "rect")])
    fp("TP4056", "M1", [(PX + 28, 4.0, "VBAT", 1.1, 2.0, "rect"), (PX + 28, 9.0, "VBAT", 1.1, 2.0, "rect"),
                        (PX + 28, 13.0, "GND", 1.1, 2.0, "rect"), (PX + 28, 17.0, "GND", 1.1, 2.0, "rect")])
    fp("MT3608", "M2", [(PX + 34, 4.0, "VBAT", 1.1, 2.0, "rect"), (PX + 34, 17.0, "GND", 1.1, 2.0, "rect"),
                        (PX + 66, 4.0, "+5V", 1.1, 2.0, "rect"), (PX + 66, 17.0, "GND", 1.1, 2.0, "rect")])
    
    fp("OUT_1x3", "J6", [(PX + 69, 9.0, "+5V", 1.1, 2.0, "rect"), (PX + 69, 12.0, "GND", 1.1, 2.0, "rect"), (PX + 69, 15.0, "VSENSE", 1.1, 2.0, "rect")])
    fp("DIV_47k", "R1", [(89.0, 24.0, "VBAT", 1.0, 1.8, "rect"), (89.0, 27.0, "VSENSE", 1.0, 1.8, "rect")])
    fp("DIV_10k", "R2", [(91.0, 27.0, "VSENSE", 1.0, 1.8, "rect"), (91.0, 30.0, "GND", 1.0, 1.8, "rect")])

    for t in tracks:
        a('  (segment (start %.2f %.2f) (end %.2f %.2f) (width %.2f) (layer F.Cu) (net %d))' %
          (t["a"][0], t["a"][1], t["b"][0], t["b"][1], t["w"], NET_ID[t["net"]]))
    a('  (zone (net %d) (net_name "GND") (layer F.Cu) (tstamp 5000) (hatch edge 0.5)' % NET_ID["GND"])
    a('    (connect_pads (clearance 0.6)) (min_thickness 0.3)')
    a('    (fill (arc_segments 32) (thermal_gap 0.6) (thermal_bridge_width 0.6))')
    a('    (polygon (pts (xy 0.6 0.6) (xy %.1f 0.6) (xy %.1f %.1f) (xy 0.6 %.1f)))' % (W - 0.6, W - 0.6, H - 0.6, H - 0.6))
    a('    (polygon (pts (xy %.1f 0.6) (xy %.1f 0.6) (xy %.1f %.1f) (xy %.1f %.1f)))' % (PX + 0.6, PX + PW - 0.6, PX + PW - 0.6, PH - 0.6, PX + 0.6, PH - 0.6))
    a('  )')
    a(')')
    return "\n".join(L)

def preview(path):
    fig, ax = plt.subplots(figsize=(9.0, 9.6), dpi=120)
    ax.add_patch(Rectangle((0, 0), W, H, facecolor="#eef6ea", edgecolor="black", lw=1.3))
    ax.add_patch(Rectangle((PX, 0), PW, PH, facecolor="#eef6ea", edgecolor="black", lw=1.3))
    for (x1, y1, x2, y2, label) in silk:
        ax.add_patch(Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, edgecolor="#2a7de1", ls="--", lw=0.7))
    for (hx, hy) in holes:
        ax.add_patch(Circle((hx, hy), 1.1, fill=False, edgecolor="#444", lw=0.9))
    cmap = {"GND": "#000", "+5V": "#e00000", "+3V3": "#d4a300", "CE": "#0050c8", "CSN": "#0050c8",
            "SCK": "#0050c8", "MOSI": "#0050c8", "MISO": "#0050c8", "SDA": "#00a000", "SCL": "#00a000",
            "VRX": "#8000c0", "VRY": "#8000c0", "BAT": "#ff6600", "VBAT": "#ff6600"}
    for t in tracks:
        ax.plot([t["a"][0], t["b"][0]], [t["a"][1], t["b"][1]], color=cmap.get(t["net"], "#333"),
                lw=t["w"] * 3.4, solid_capstyle="round", alpha=0.85, zorder=1)
    for p in pads:
        c = cmap.get(p["net"], "#999") if p["net"] else "#999"
        ax.add_patch(Circle((p["x"], p["y"]), p["size"] / 2, facecolor=c, edgecolor="black", lw=0.4, alpha=0.95, zorder=2))
        ax.add_patch(Circle((p["x"], p["y"]), p["drill"] / 2, facecolor="white", edgecolor="none", zorder=3))
    ax.plot([17.0, 17.0], [60.0, 77.5], color="#ff00aa", lw=1.0, ls=(0, (3, 3)), zorder=4)
    ax.plot([8.0, 8.0], [41.5, 48.0], color="#ff00aa", lw=1.0, ls=(0, (3, 3)), zorder=4)
    ax.set_xlim(-3, PX + PW + 3); ax.set_ylim(H + 3, -3); ax.set_aspect("equal")
    ax.set_xticks(range(0, 131, 8)); ax.set_yticks(range(0, 84, 6))
    ax.grid(alpha=0.2, lw=0.4)
    ax.set_title("TX 40x82 + power board 70x22", fontsize=9)
    plt.tight_layout(); plt.savefig(path); plt.close()

if __name__ == "__main__":
    pcb = kicad()
    kp = os.path.join(OUT, "tx_board.kicad_pcb")
    open(kp, "w", encoding="utf-8").write(pcb)
    preview(os.path.join(OUT, "tx_board_preview.png"))
    with zipfile.ZipFile(os.path.join(OUT, "tx_board.zip"), "w", zipfile.ZIP_DEFLATED) as z:
        z.write(kp, "tx_board.kicad_pcb")
    print("ok", len(pcb))
