#!/usr/bin/env python3
"""Erzeugt die Trägerplatine für das Easywave-Gateway (KiCad 7).

ESP32-C3 Super Mini + CC1101 (868 MHz, 8-polig) auf einer 2-lagigen Platine.
Alle Maße in mm. Annahmen sind markiert und werden nach dem Nachmessen angepasst.

Aufruf:  python3 gen_pcb.py <ausgabeordner>
"""
import os, sys
import pcbnew

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
P = 2.54

# ------------------------------------------------------------------ Maße
ESP_L, ESP_B = 22.6, 18.0
ESP_REIHEN = 15.24          # Abstand Lochmitte-Lochmitte der Pinreihen (von Tobias gemessen ~15 mm = 6 x 2,54)
ESP_PIN1_X = 1.2            # USB-Kante -> Mitte erster Pin (aus Foto geschätzt)
BOARD_B = 22.0
# CC1101 laut Herstellerzeichnung: 19 x 17 mm, 8 Halbloch-Pads im 2,00-mm-Raster
CC_L, CC_B = 19.0, 17.0
CC_P = 2.0
CC_PIN1 = 1.5               # Ecke -> Mitte Pin 1
CC_X = ESP_L + 2.9          # x der Modulkante mit den Pads
ANT_ZONE = 19.0             # kupferfreier Bereich für die Feder hinter dem Modul
BOARD_L = round(CC_X + CC_L + ANT_ZONE, 1)
CC_END = CC_X + CC_L        # Antennenkante des Moduls
# Antennenkante des Moduls: GND / ANT / GND im 2,54-mm-Raster, ANT 9,5 mm von der Pin-1-Ecke
ANT_Y = None                # wird unten berechnet
OX, OY = 100.0, 100.0       # Lage im KiCad-Blatt
yc = BOARD_B / 2

# ESP-Pins, Draufsicht, USB nach links (-x):
#   obere Reihe (kleines y): 5V, GND, 3V3, GPIO4, GPIO3, GPIO2, GPIO1, GPIO0
#   untere Reihe (großes y): GPIO5, GPIO6, GPIO7, GPIO8, GPIO9, GPIO10, GPIO20, GPIO21
ESP_OBEN = ["5V", "GND", "3V3", "IO4", "IO3", "IO2", "IO1", "IO0"]
ESP_UNTEN = ["IO5", "IO6", "IO7", "IO8", "IO9", "IO10", "IO20", "IO21"]
# CC1101-Pins 1..8 (Pin 1 oben = kleines y), Netz = ESP-Pin
CC = [("3V3", "3V3"), ("GND", "GND"), ("SI", "IO6"), ("SCLK", "IO4"),
      ("SO", "IO5"), ("GDO2", "IO1"), ("GDO0", "IO3"), ("CSN", "IO7")]
NETNAME = {"3V3": "+3V3", "GND": "GND", "IO6": "CC_SI", "IO4": "CC_SCLK",
           "IO5": "CC_SO", "IO1": "CC_GDO2", "IO3": "CC_GDO0", "IO7": "CC_CSN"}

TRACK = 0.4
POWER = 0.4   # schmale Spur reicht (CC1101 < 40 mA), Masse zusätzlich über Fläche

def mm(v): return pcbnew.FromMM(v)
def pt(x, y): return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))

board = pcbnew.BOARD()
ds = board.GetDesignSettings()
ds.SetCopperLayerCount(2)
ds.m_CopperEdgeClearance = pcbnew.FromMM(0.3)   # JLCPCB erlaubt 0,3 mm
board.SetCopperLayerCount(2)

nets = {}
def net(name):
    if name not in nets:
        n = pcbnew.NETINFO_ITEM(board, name)
        board.Add(n)
        nets[name] = n
    return nets[name]

# ---------------------------------------------------------- Umriss (abgerundet)
def edge_line(x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(x1, y1)); s.SetEnd(pt(x2, y2))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
def edge_arc(cx, cy, sx, sy, ang):
    s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(pt(cx, cy)); s.SetStart(pt(sx, sy))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(ang, pcbnew.DEGREES_T))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(mm(0.1)); board.Add(s)
r = 1.5
L, B = BOARD_L, BOARD_B
edge_line(r, 0, L - r, 0); edge_line(L, r, L, B - r)
edge_line(L - r, B, r, B); edge_line(0, B - r, 0, r)
edge_arc(L - r, r, L - r, 0, 90); edge_arc(L - r, B - r, L, B - r, 90)
edge_arc(r, B - r, r, B, 90); edge_arc(r, r, 0, r, 90)

# ---------------------------------------------------------- Footprints
# Beide Module haben Halbloch-Pads an der Kante. Die Trägerplatine bekommt dort
# längliche Pads mit Bohrung: Modul flach auflegen und an der Kante verlöten,
# oder wahlweise Stiftleisten (ESP 2,54 mm, CC1101 2,0 mm) verwenden.
def pad_row(ref, value, x0, y0, n, pitch, along, outward, drill):
    fp = pcbnew.FOOTPRINT(board)
    fp.SetReference(ref); fp.SetValue(value)
    fp.Reference().SetVisible(False); fp.Value().SetVisible(False)
    fp.SetPosition(pt(x0, y0)); board.Add(fp)
    ax, ay = along; ox, oy = outward
    for i in range(n):
        pd = pcbnew.PAD(fp)
        pd.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        pd.SetShape(pcbnew.PAD_SHAPE_OVAL)
        w_along, w_out = (1.5, 2.8) if pitch > 2.2 else (1.35, 2.8)
        pd.SetSize(pcbnew.VECTOR2I(mm(abs(ax) * w_along + abs(ox) * w_out),
                                   mm(abs(ay) * w_along + abs(oy) * w_out)))
        pd.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
        pd.SetOffset(pcbnew.VECTOR2I(mm(ox * 0.6), mm(oy * 0.6)))
        pd.SetLayerSet(pcbnew.PAD.PTHMask())
        pd.SetNumber(str(i + 1))
        pd.SetPos0(pcbnew.VECTOR2I(mm(ax * i * pitch), mm(ay * i * pitch)))
        pd.SetPosition(pt(x0 + ax * i * pitch, y0 + ay * i * pitch))
        fp.Add(pd)
    return fp

row_o = yc - ESP_REIHEN / 2
row_u = yc + ESP_REIHEN / 2
cc_y0 = yc - CC_B / 2 + CC_PIN1
j1 = pad_row("J1", "ESP oben",  ESP_PIN1_X, row_o, 8, P, (1, 0), (0, -1), 1.0)
j2 = pad_row("J2", "ESP unten", ESP_PIN1_X, row_u, 8, P, (1, 0), (0, 1), 1.0)
j3 = pad_row("J3", "CC1101",    CC_X, cc_y0, 8, CC_P, (0, 1), (-1, 0), 0.8)
ANT_Y = yc - CC_B / 2 + 9.5
# Pads unter den drei Halblöchern der Antennenkante (Modul wird dort mit angelötet)
j4 = pad_row("J4", "CC1101 ANT", CC_END, ANT_Y - 2.54, 3, 2.54, (0, 1), (1, 0), 0.8)
# Lötloch für das Federbeinchen
fp_ant = pcbnew.FOOTPRINT(board); fp_ant.SetReference("AE1"); fp_ant.SetValue("Feder 868MHz")
fp_ant.Reference().SetVisible(False); fp_ant.Value().SetVisible(False)
ANT_HOLE_X = CC_END + 2.6       # so nah wie möglich am Modul
fp_ant.SetPosition(pt(ANT_HOLE_X, ANT_Y)); board.Add(fp_ant)
pd = pcbnew.PAD(fp_ant); pd.SetAttribute(pcbnew.PAD_ATTRIB_PTH); pd.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
pd.SetSize(pcbnew.VECTOR2I(mm(2.0), mm(2.0))); pd.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0)))
pd.SetLayerSet(pcbnew.PAD.PTHMask()); pd.SetNumber("1")
pd.SetPos0(pcbnew.VECTOR2I(0, 0)); pd.SetPosition(pt(ANT_HOLE_X, ANT_Y)); fp_ant.Add(pd)

def pad_xy(p):
    v = p.GetPosition(); return (pcbnew.ToMM(v.x) - OX, pcbnew.ToMM(v.y) - OY)

esp_pos = {}
for fp, names in ((j1, ESP_OBEN), (j2, ESP_UNTEN)):
    pads = sorted(fp.Pads(), key=lambda p: pad_xy(p)[0])
    for p, n in zip(pads, names):
        esp_pos[n] = pad_xy(p)
        p.SetNet(net(NETNAME.get(n, "ESP_" + n)))
cc_pads = sorted(j3.Pads(), key=lambda p: pad_xy(p)[1])
ant_pads = sorted(j4.Pads(), key=lambda p: pad_xy(p)[1])
for p, n in zip(ant_pads, ("GND", "ANT", "GND")): p.SetNet(net(n))
for p in ant_pads: p.SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)   # GND-Pads liegen am Rand der Massefläche
for p in fp_ant.Pads(): p.SetNet(net("ANT"))
for p, (ccn, espn) in zip(cc_pads, CC):
    p.SetNet(net(NETNAME[espn]))

# ---------------------------------------------------------- Leiterbahnen
def track(x1, y1, x2, y2, layer, n, w):
    t = pcbnew.PCB_TRACK(board); t.SetStart(pt(x1, y1)); t.SetEnd(pt(x2, y2))
    t.SetLayer(layer); t.SetNet(n); t.SetWidth(mm(w)); board.Add(t)
def via(x, y, n):
    v = pcbnew.PCB_VIA(board); v.SetPosition(pt(x, y)); v.SetDrill(mm(0.3))
    v.SetWidth(mm(0.6)); v.SetNet(n); board.Add(v)

# Prinzip: senkrecht auf der Oberseite vom ESP-Pin bis zur Höhe des CC-Pins,
# Durchkontaktierung, dann waagrecht auf der Unterseite zum CC-Pin.
# Bahnen ("Spuren") zwischen den beiden ESP-Pinreihen gleichmäßig verteilen
lane_min = row_o + 0.8 + 0.2 + TRACK / 2 + 0.02
lane_max = row_u - 0.8 - 0.2 - TRACK / 2 - 0.02
lanes = [lane_min + i * (lane_max - lane_min) / 7 for i in range(8)]
for i, (p, (ccn, espn)) in enumerate(zip(cc_pads, CC)):
    n = net(NETNAME[espn]); w = POWER if espn in ("3V3", "GND") else TRACK
    ex, ey = esp_pos[espn]; px, py = pad_xy(p)
    cy = lanes[i]
    # kurzer Schräg-Einlauf zum Pad (Unterseite)
    fx = CC_X - 2.0 - 1.2
    track(fx, cy, fx + 1.2, py, pcbnew.B_Cu, n, w)
    track(fx + 1.2, py, px, py, pcbnew.B_Cu, n, w)
    cx = fx
    if abs(cy - ey) > 0.01:
        track(ex, ey, ex, cy, pcbnew.F_Cu, n, w)
        vx = ex
        # liegt die Durchkontaktierung zu nah an der anderen Pinreihe? -> halben Pin versetzen
        if min(abs(cy - row_o), abs(cy - row_u)) < 1.5 and abs(cy - ey) > 3:
            vx = ex + P / 2
            track(ex, cy, vx, cy, pcbnew.F_Cu, n, w)
        via(vx, cy, n)
        ex = vx
    track(ex, cy, cx, cy, pcbnew.B_Cu, n, w)

# Antennenleitung: kurz und breit vom ANT-Pad zum Federloch (Oberseite)
track(CC_END, ANT_Y, ANT_HOLE_X, ANT_Y, pcbnew.F_Cu, net("ANT"), 1.0)

# ---------------------------------------------------------- Masseflächen
# Masse nur bis zur Antennenkante des Moduls, dahinter bleibt alles kupferfrei
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(board); z.SetLayer(layer); z.SetNet(net("GND"))
    z.SetLocalClearance(mm(0.3)); z.SetMinThickness(mm(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((0.3, 0.3), (CC_END + 0.2, 0.3), (CC_END + 0.2, B - 0.3), (0.3, B - 0.3)):
        ol.Append(mm(OX + x), mm(OY + y))
    board.Add(z)

# ---------------------------------------------------------- Beschriftung
def text(s, x, y, size=1.0, layer=pcbnew.F_SilkS, rot=0, just=0):
    t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetPosition(pt(x, y))
    t.SetLayer(layer); t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15)); t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    t.SetHorizJustify(just); board.Add(t)
def silk_rect(x1, y1, x2, y2, layer=pcbnew.F_SilkS):
    for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
        s = pcbnew.PCB_SHAPE(board); s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(pt(*a)); s.SetEnd(pt(*b)); s.SetLayer(layer); s.SetWidth(mm(0.15)); board.Add(s)

# Umrisse der Module
silk_rect(0.2, yc - ESP_B / 2, ESP_L, yc + ESP_B / 2)
cc_x0 = CC_X
silk_rect(cc_x0 + 1.2, yc - CC_B / 2, CC_END, yc + CC_B / 2)
# Lage der Feder
silk_rect(ANT_HOLE_X + 1.3, ANT_Y - 2.9, min(ANT_HOLE_X + 1.3 + 12.5, L - 0.5), ANT_Y + 2.9)
text("Feder", ANT_HOLE_X + 8, ANT_Y - 5.0, 1.0)
text("kein Kupfer", ANT_HOLE_X + 8, ANT_Y + 5.0, 0.8)
text("< USB", 5.5, yc - 3.2, 1.0)
text("ESP32-C3", ESP_L / 2 + 1, yc - 1.0, 1.0)
text("SUPER MINI", ESP_L / 2 + 1, yc + 0.8, 1.0)
text("Bauteile oben", ESP_L / 2 + 1, yc + 2.8, 0.8)
text("CC1101 868", cc_x0 + CC_L / 2 + 1.5, yc - 1.0, 1.0)
text("868 MHz", cc_x0 + CC_L / 2 + 1.5, yc + 1.0, 1.0)
for p, (ccn, espn) in zip(cc_pads, CC):
    x, y = pad_xy(p); text(ccn, x + 1.8, y, 0.8, just=-1)
for n, (x, y) in esp_pos.items():
    text(n.replace("IO", ""), x, y + (1.7 if y < yc else -1.7), 0.8)
text("Easywave-Gateway Traeger v0.2", ESP_L / 2 + 1, B / 2 - 2.5, 1.0, pcbnew.B_SilkS)
text("BaronT808/esphome-easywave", ESP_L / 2 + 1, B / 2 + 0.5, 0.8, pcbnew.B_SilkS)

# ---------------------------------------------------------- Füllen, prüfen, speichern
os.makedirs(OUT, exist_ok=True)
pcb = os.path.join(OUT, "easywave-traeger.kicad_pcb")
board.Save(pcb)
board = pcbnew.LoadBoard(pcb)          # neu laden, sonst stürzt das Füllen ab
pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.Save(pcb)
pcbnew.WriteDRCReport(board, os.path.join(OUT, "drc.txt"), pcbnew.EDA_UNITS_MILLIMETRES, True)
print("Platine %.1f x %.1f mm gespeichert: %s" % (L, B, pcb))
