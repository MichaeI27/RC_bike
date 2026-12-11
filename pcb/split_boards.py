# -*- coding: utf-8 -*-
"""Делит общий файл платы на два: основная и питание."""
import os, zipfile, importlib.util

spec = importlib.util.spec_from_file_location("gen", r"C:\All_study\vcp_motorbike\pcb\gen_tx_board.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)

OUT = r"C:\All_study\vcp_motorbike\pcb"
PX = 60.0
NETS = gen.NETS
NID = gen.NET_ID

def emit(name, w, h, pads, tracks, holes, shift=0.0):
    L = []; a = L.append
    a('(kicad_pcb (version 20171130) (host pcbnew "(5.1.10)-1")')
    a('  (general (thickness 1.6))')
    a('  (paper "A4")')
    a('  (layers (0 F.Cu signal) (31 B.Cu signal) (36 B.SilkS user) (37 F.SilkS user) (44 Edge.Cuts user))')
    a('  (setup (last_trace_width 0.6) (trace_clearance 0.6))')
    for n in NETS:
        a('  (net %d "%s")' % (NID[n], n))
    for i, (hx, hy) in enumerate(holes):
        a('  (module "TX:HoleM2" (layer F.Cu) (tedit 0) (tstamp %d)' % (1000 + i))
        a('    (at %.2f %.2f)' % (hx - shift, hy))
        a('    (fp_text reference H%d (at 0 -2.5) (layer F.SilkS) hide (effects (font (size 1 1) (thickness 0.15))))' % (i + 1))
        a('    (fp_text value M2 (at 0 2.5) (layer F.SilkS) hide (effects (font (size 1 1) (thickness 0.15))))')
        a('    (pad "" np_thru_hole circle (at 0 0) (size 2.2 2.2) (drill 2.2) (layers *.Cu *.Mask))')
        a('  )')
    for (x1, y1, x2, y2) in [(0, 0, w, 0), (w, 0, w, h), (w, h, 0, h), (0, h, 0, 0)]:
        a('  (gr_line (start %.2f %.2f) (end %.2f %.2f) (layer Edge.Cuts) (width 0.1))' % (x1, y1, x2, y2))
    a('  (module "TX:Pads" (layer F.Cu) (tedit 0) (tstamp 90000)')
    a('    (at 0 0)')
    for i, p in enumerate(pads, 1):
        netpart = ' (net %d "%s")' % (NID[p["net"]], p["net"]) if p["net"] else ''
        a('    (pad %d thru_hole %s (at %.2f %.2f) (size %.2f %.2f) (drill %.2f) (layers *.Cu *.Mask)%s)' %
          (i, p["shape"], p["x"] - shift, p["y"], p["size"], p["size"], p["drill"], netpart))
    a('  )')
    for t in tracks:
        a('  (segment (start %.2f %.2f) (end %.2f %.2f) (width %.2f) (layer B.Cu) (net %d))' %
          (t["a"][0] - shift, t["a"][1], t["b"][0] - shift, t["b"][1], t["w"], NID[t["net"]]))
    a('  (zone (net %d) (net_name "GND") (layer B.Cu) (tstamp 5000) (hatch edge 0.5)' % NID["GND"])
    a('    (connect_pads (clearance 0.6)) (min_thickness 0.3)')
    a('    (fill (arc_segments 32) (thermal_gap 0.6) (thermal_bridge_width 0.6))')
    a('    (polygon (pts (xy 0.6 0.6) (xy %.1f 0.6) (xy %.1f %.1f) (xy 0.6 %.1f)))' % (w - 0.6, w - 0.6, h - 0.6, h - 0.6))
    a('  )')
    a(')')
    txt = "\n".join(L)
    kp = os.path.join(OUT, name + ".kicad_pcb")
    open(kp, "w", encoding="utf-8").write(txt)
    zp = os.path.join(OUT, name + ".zip")
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(kp, name + ".kicad_pcb")
    print(name, "ok", len(txt))

# основная
m_pads = [p for p in gen.pads if p["x"] <= 40]
m_holes = [h for h in gen.holes if h[0] <= 40]
m_tracks = [t for t in gen.tracks if t["a"][0] <= 40 and t["b"][0] <= 40]
emit("board_main", 40.0, 82.0, m_pads, m_tracks, m_holes)

# питание (сдвиг в 0)
p_pads = [p for p in gen.pads if p["x"] > 40]
p_holes = [h for h in gen.holes if h[0] > 40]
p_tracks = [t for t in gen.tracks if t["a"][0] > 40 and t["b"][0] > 40]
emit("board_power", 70.0, 34.0, p_pads, p_tracks, p_holes, shift=PX)
