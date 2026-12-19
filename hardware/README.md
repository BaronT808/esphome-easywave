<p align="center"><img src="images/enclosure-pcb-exploded.png" alt="Enclosure with carrier board, exploded view" width="560"></p>

# Hardware: enclosure and carrier board

**[English](#english) · [Deutsch](#deutsch)**

Optional. The gateway works just as well with loose jumper wires. These files are for anyone who
wants a tidy, solder-once device: a **3D-printed snap-fit enclosure** (no screws) and a small
**carrier board** for the ESP32-C3 Super Mini and the green CC1101 868 MHz module.

> 💡 GitHub shows the `.stl` files as interactive 3D models – just click one in the file list.

---

## English

### 1. About this hardware

I am not a programmer or PCB designer. The enclosure and the board were designed by **Claude
(Anthropic's AI assistant)** in conversation with me. I printed all three enclosures, had the boards
made and tested them with my own modules (December 2026): everything fits, receiving and sending
work through the enclosure (reception across two rooms).

| | Version | Status |
|---|---|---|
| Enclosure | 0.5 | printed and tested (PLA) |
| Carrier board | 0.2 | made by JLCPCB, assembled and tested |

### 2. The three enclosure variants

The spring antenna always sits completely inside the enclosure, in its own free space at the end.
Plastic (PLA/PETG) lets 868 MHz through almost unhindered.

| Variant | Files | For | Outside size |
|---|---|---|---|
| **pcb** (recommended) | [`pcb_bottom.stl`](enclosure/stl/pcb_bottom.stl) + [`pcb_top.stl`](enclosure/stl/pcb_top.stl) | the carrier board from section 4 | 69 × 27 × 16 mm |
| **wired** | [`wired_bottom.stl`](enclosure/stl/wired_bottom.stl) + [`wired_top.stl`](enclosure/stl/wired_top.stl) | modules with wires soldered on directly | 45 × 25 × 21 mm |
| **pinheaders** | [`pinheaders_bottom.stl`](enclosure/stl/pinheaders_bottom.stl) + [`pinheaders_top.stl`](enclosure/stl/pinheaders_top.stl) | modules with pin headers and Dupont jumper wires | 73 × 25 × 35 mm |

<table>
<tr>
<td align="center" width="33%"><img src="images/enclosure-pcb-closed.png" alt="pcb variant, closed"><br><b>pcb</b> – closed, USB-C accessible</td>
<td align="center" width="33%"><img src="images/enclosure-wired-open.png" alt="wired variant, opened"><br><b>wired</b> – ESP in the bottom, radio module in the lid</td>
<td align="center" width="33%"><img src="images/enclosure-pinheaders-open.png" alt="pinheaders variant, opened"><br><b>pinheaders</b> – radio module behind the ESP</td>
</tr>
</table>

In **wired** and **pinheaders** the ESP sits in the bottom part (USB-C to the outside) and the radio
module clips into a pocket in the lid, with room for the wires in between. In **pinheaders** the
radio module sits behind the ESP so the Dupont plugs of both modules don't collide; the ESP pin
header points upwards.

Tip for good range: place the enclosure high up and not behind metal or concrete. Align the spring
roughly like the antennas of your actuators.

### 3. Printing

- PLA or PETG, 0.4 mm nozzle, 0.2 mm layer height, 3 walls.
- **No supports needed.** Print both parts as the STL lies: bottom part with its floor on the bed,
  lid with its top on the bed (the snap lip points up).
- Tolerances are built in: 0.3 mm clearance around every board, 0.2 mm at the snap lip.
- A keyhole in the floor lets you hang it on a screw.

**Assembly – pcb variant**
1. Insert the assembled board straight from above. The USB-C socket slides into the U-slot of the
   end wall.
2. Snap on the lid. Its tongue closes the slot above the USB socket, four pins hold the board down.

**Assembly – wired and pinheaders**
1. Push the ESP with the USB socket first into the USB opening at an angle, then press the rear end
   down until the two small clips snap in.
2. Press the radio module, components facing the lid, into the pocket in the lid until the side
   arms snap in. The spring points into the free space at the end.
3. Tuck in the wires, put the lid on and press until it clicks.
4. To open: put a small screwdriver into the slot at the parting line and lever gently.

### 4. Carrier board

<table>
<tr>
<td align="center" width="50%"><img src="images/pcb-3d-bare.png" alt="Carrier board, bare"><br>bare board</td>
<td align="center" width="50%"><img src="images/pcb-3d-assembled.png" alt="Carrier board, assembled"><br>assembled (ESP on pin headers, CC1101 soldered flat, spring)</td>
</tr>
</table>

| Top | Bottom |
|---|---|
| ![Top side](images/pcb-top.png) | ![Bottom side](images/pcb-bottom.png) |

- 63.5 × 22 mm, 2 layers, 1.6 mm, no SMD parts – only through-holes and pads.
- **Ordering:** upload [`easywave-traeger-gerber-jlcpcb.zip`](pcb/gerber/easywave-traeger-gerber-jlcpcb.zip)
  at JLCPCB (or any other PCB maker). All default settings are fine. 5 boards usually cost a few euros
  plus shipping.
- **ESP32-C3 Super Mini:** solder it on two 8-pin headers (2.54 mm), components and USB facing up,
  USB towards the board edge.
- **CC1101:** lay it flat, components up, and solder the 8 half-holes plus the 3 half-holes at the
  antenna edge (GND/ANT/GND) directly onto the pads.
- **Spring antenna:** not on the module, but into the round hole right behind the module on the
  carrier board. The spring then lies flat in the area marked "Feder". This area has no copper on
  purpose so the antenna is not detuned. A drop of hot glue under the spring holds it in place.
- **Connections** (same as loose wiring, so the YAML does not change):
  3.3V–3.3, GND–G, SI–GPIO6, SCLK–GPIO4, SO–GPIO5, GDO2–GPIO1, GDO0–GPIO3, CSN–GPIO7.
- The KiCad design rule check shows no electrical errors, only silkscreen hints
  ([report](pcb/kicad/drc-report.txt)).

### 5. Files and changing the design

| Path | Contents |
|---|---|
| `enclosure/stl/` | 6 ready-to-print files |
| `enclosure/easywave-enclosure.scad` | source ([OpenSCAD](https://openscad.org)). All sizes and tolerances are at the top of the file; choose `variante`, `stiftleisten` and `teil` in the customizer |
| `pcb/gerber/` | manufacturing data |
| `pcb/kicad/` | KiCad 7 project (view and edit) + design rule report |
| `pcb/gen_pcb.py` | script that generates the board with KiCad's Python API: `python3 gen_pcb.py <output folder>` |
| `images/` | the pictures on this page |

Comments and parameter names in the source files are German.

Known assumptions: spring 5.5 mm diameter, 17 mm from the module edge to its end (measured on my
module). If yours has a different size, change `ant_d` / `ant_l` in the `.scad` file. If you want the
spring outside the enclosure, set `antenne_aussen = true`.

### 6. License

Same as the rest of this repository: **GPL-3.0**. You may print, build, change and share these files,
also sell devices built with them; if you share changed design files, they must stay under GPL-3.0.
No warranty – you build and use it at your own risk.

---

## Deutsch

### 1. Über diese Hardware

Ich bin kein Programmierer und kein Platinen-Entwickler. Gehäuse und Platine hat **Claude (der
KI-Assistent von Anthropic)** im Gespräch mit mir entworfen. Ich habe alle drei Gehäuse gedruckt, die
Platinen fertigen lassen und mit meinen eigenen Modulen getestet (Dezember 2026): alles passt, Empfang
und Senden funktionieren durch das Gehäuse (Empfang über zwei Räume).

| | Version | Stand |
|---|---|---|
| Gehäuse | 0.5 | gedruckt und getestet (PLA) |
| Trägerplatine | 0.2 | bei JLCPCB gefertigt, bestückt und getestet |

### 2. Die drei Gehäuse-Varianten

Die Antennenfeder liegt immer komplett im Gehäuse, in einem eigenen freien Bereich am Ende. Kunststoff
(PLA/PETG) lässt 868 MHz praktisch ungehindert durch.

| Variante | Dateien | Wofür | Außenmaße |
|---|---|---|---|
| **pcb** (empfohlen) | [`pcb_bottom.stl`](enclosure/stl/pcb_bottom.stl) + [`pcb_top.stl`](enclosure/stl/pcb_top.stl) | mit der Trägerplatine aus Abschnitt 4 | 69 × 27 × 16 mm |
| **wired** | [`wired_bottom.stl`](enclosure/stl/wired_bottom.stl) + [`wired_top.stl`](enclosure/stl/wired_top.stl) | Module mit direkt angelöteten Kabeln | 45 × 25 × 21 mm |
| **pinheaders** | [`pinheaders_bottom.stl`](enclosure/stl/pinheaders_bottom.stl) + [`pinheaders_top.stl`](enclosure/stl/pinheaders_top.stl) | Module mit Stiftleisten und Dupont-Steckkabeln | 73 × 25 × 35 mm |

(`bottom` = Unterteil, `top` = Deckel.)

<table>
<tr>
<td align="center" width="33%"><img src="images/enclosure-pcb-closed.png" alt="Variante pcb, geschlossen"><br><b>pcb</b> – geschlossen, USB-C von außen</td>
<td align="center" width="33%"><img src="images/enclosure-wired-open.png" alt="Variante wired, offen"><br><b>wired</b> – ESP unten, Funkmodul im Deckel</td>
<td align="center" width="33%"><img src="images/enclosure-pinheaders-open.png" alt="Variante pinheaders, offen"><br><b>pinheaders</b> – Funkmodul hinter dem ESP</td>
</tr>
</table>

Bei **wired** und **pinheaders** sitzt der ESP im Unterteil (USB-C nach außen), das Funkmodul klickt
in eine Tasche im Deckel, dazwischen ist Platz für die Kabel. Bei **pinheaders** sitzt das Funkmodul
hinter dem ESP, damit die Dupont-Stecker beider Module nicht aufeinanderstoßen; die ESP-Stiftleiste
zeigt nach oben.

Tipp für gute Reichweite: Gehäuse möglichst hoch und nicht hinter Metall oder Beton legen. Die Feder
ungefähr so ausrichten wie die Antennen der Aktoren.

### 3. Drucken

- PLA oder PETG, 0,4-mm-Düse, 0,2 mm Schichthöhe, 3 Wandlinien.
- **Keine Stützen nötig.** Beide Teile so drucken, wie die STL liegt: Unterteil mit dem Boden aufs
  Bett, Deckel mit der Decke aufs Bett (die Klick-Lippe zeigt nach oben).
- Toleranzen sind eingeplant: 0,3 mm Luft um jede Platine, 0,2 mm an der Klick-Lippe.
- Ein Schlüsselloch im Boden erlaubt das Aufhängen an einer Schraube.

**Zusammenbau – Variante pcb**
1. Bestückte Platine senkrecht von oben einlegen. Die USB-C-Buchse rutscht dabei in den U-Schlitz der
   Stirnwand.
2. Deckel aufklicken. Seine Zunge schließt den Schlitz über der USB-Buchse, vier Stifte drücken die
   Platine fest.

**Zusammenbau – wired und pinheaders**
1. ESP mit der USB-Buchse zuerst schräg in die USB-Öffnung schieben, dann das hintere Ende nach unten
   drücken, bis die zwei kleinen Klammern einrasten.
2. Funkmodul mit den Bauteilen zur Decke in die Tasche im Deckel drücken, bis die Rastarme links und
   rechts einrasten. Die Feder zeigt in den freien Bereich am Ende.
3. Kabel einlegen, Deckel aufsetzen und zusammendrücken, bis es klickt.
4. Öffnen: kleinen Schraubendreher in den Schlitz an der Trennkante stecken und vorsichtig hebeln.

### 4. Trägerplatine

<table>
<tr>
<td align="center" width="50%"><img src="images/pcb-3d-bare.png" alt="Trägerplatine, leer"><br>leere Platine</td>
<td align="center" width="50%"><img src="images/pcb-3d-assembled.png" alt="Trägerplatine, bestückt"><br>bestückt (ESP auf Stiftleisten, CC1101 flach aufgelötet, Feder)</td>
</tr>
</table>

| Oberseite | Unterseite |
|---|---|
| ![Oberseite](images/pcb-top.png) | ![Unterseite](images/pcb-bottom.png) |

- 63,5 × 22 mm, 2 Lagen, 1,6 mm, keine SMD-Bauteile – nur Löcher und Pads.
- **Bestellen:** [`easywave-traeger-gerber-jlcpcb.zip`](pcb/gerber/easywave-traeger-gerber-jlcpcb.zip)
  bei JLCPCB (oder einem anderen Hersteller) hochladen. Alle Standardeinstellungen passen. 5 Stück
  kosten meist ein paar Euro plus Versand.
- **ESP32-C3 Super Mini:** mit zwei 8-poligen Stiftleisten (2,54 mm) einlöten, Bauteile und USB nach
  oben, USB zeigt zur Platinenkante.
- **CC1101:** flach auflegen, Bauteile nach oben, und die 8 Halblöcher sowie die 3 Halblöcher an der
  Antennenkante (GND/ANT/GND) direkt auf die Pads löten.
- **Antennenfeder:** nicht ans Modul, sondern in das runde Loch direkt hinter dem Modul auf der
  Trägerplatine löten. Die Feder liegt dann flach im markierten Feld „Feder“. Dieser Bereich hat
  absichtlich kein Kupfer, damit die Antenne nicht verstimmt wird. Ein Tropfen Heißkleber unter der
  Feder hält sie zusätzlich.
- **Verbindungen** (genau wie bei loser Verdrahtung, die YAML bleibt gleich):
  3.3V–3.3, GND–G, SI–GPIO6, SCLK–GPIO4, SO–GPIO5, GDO2–GPIO1, GDO0–GPIO3, CSN–GPIO7.
- Die KiCad-Regelprüfung zeigt keine elektrischen Fehler, nur Hinweise zum Bestückungsdruck
  ([Bericht](pcb/kicad/drc-report.txt)).

### 5. Dateien und Änderungen

| Pfad | Inhalt |
|---|---|
| `enclosure/stl/` | 6 fertige Druckdateien |
| `enclosure/easywave-enclosure.scad` | Quelldatei ([OpenSCAD](https://openscad.org)). Alle Maße und Toleranzen stehen oben in der Datei; `variante`, `stiftleisten` und `teil` im Customizer wählen |
| `pcb/gerber/` | Fertigungsdaten |
| `pcb/kicad/` | KiCad-7-Projekt (zum Ansehen/Ändern) + Prüfbericht |
| `pcb/gen_pcb.py` | Skript, das die Platine über die Python-Schnittstelle von KiCad erzeugt: `python3 gen_pcb.py <ausgabeordner>` |
| `images/` | die Bilder auf dieser Seite |

Annahmen: Feder 5,5 mm Durchmesser, 17 mm von der Modulkante bis zum Ende (an meinem Modul gemessen).
Ist deine anders, `ant_d` / `ant_l` in der `.scad`-Datei ändern. Wer die Feder außen haben möchte,
setzt `antenne_aussen = true`.

### 6. Lizenz

Wie der Rest dieses Repos: **GPL-3.0**. Du darfst die Dateien drucken, nachbauen, ändern und
weitergeben, auch damit gebaute Geräte verkaufen; geänderte Konstruktionsdateien müssen beim
Weitergeben unter GPL-3.0 bleiben. Keine Garantie – Nachbau und Nutzung auf eigene Verantwortung.
