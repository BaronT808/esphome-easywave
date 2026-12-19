// =====================================================================
//  Easywave-Gateway Gehäuse  (ESP32-C3 Super Mini + CC1101 868 MHz)
//  Nur geklickt, keine Schrauben.  Alle Maße in mm.   Version 0.5
//
//  Variante "lose"   : zwei Hälften. Unten der ESP (USB-C außen),
//                      oben im Deckel das Funkmodul, dazwischen Kabelraum.
//  Variante "platine": Trägerplatine (siehe Ordner ../pcb/) liegt im
//                      Unterteil, der Deckel klemmt sie fest.
//  Antenne wahlweise außen (Loch/Schlitz) oder komplett innen.
// =====================================================================

/* [Auswahl] */
variante = "lose";          // [lose, platine]
// unten, oben, beide (Druckanordnung), montiert, explosion (Ansichten)
teil = "explosion";         // [unten, oben, beide, montiert, explosion]
antenne_aussen = false;     // Standard: Feder komplett im Gehäuse (true = Loch für Feder außen)
// Variante lose: true = Module mit Stiftleisten + Dupont-Steckkabeln
// (Gehäuse wird länger und höher, Funkmodul sitzt hinter dem ESP)
stiftleisten = false;
wandaufhaengung = true;     // Schlüsselloch im Boden

/* [Toleranzen / Wände] */
spiel       = 0.30;   // Luft um jede Platine (pro Seite)
spiel_klick = 0.20;   // Luft Lippe <-> Unterteil (pro Seite)
wand  = 2.0;
boden = 1.6;

/* [ESP32-C3 Super Mini] */
esp_l = 22.5;  esp_b = 18.0;  esp_d = 1.0;
usb_ueber = 1.0;      // USB-Buchse ragt über die Platine
usb_b = 9.0;  usb_h = 3.2;   // Buchse (Breite, Höhe über Platine)
esp_frei_unten = 3.0; // Variante lose: Platz unter dem ESP für Lötstellen

/* [CC1101 (Herstellerzeichnung)] */
cc_l = 19.0;  cc_b = 17.0;  cc_d = 1.0;
cc_hoehe = 2.0;            // Platine + Bauteile
ant_versatz = 1.0;         // ANT-Pad liegt 1 mm aus der Mitte (Richtung Pin 8)
ant_d = 5.5;               // Spiralfeder Außendurchmesser
ant_l = 17.0;              // Länge Modulkante bis Federende (Tobias: ~17 mm)
ant_z = 0.5;               // Federmitte über Unterseite der Modulplatine (0,5 = Platinenmitte)

/* [Trägerplatine] */
tp_l = 63.5;  tp_b = 22.0;  tp_d = 1.6;   // v0.2: Feder liegt auf der Platine (letzte 19 mm kupferfrei)
tp_frei_unten = 2.5;       // Platz für Pinenden unter der Platine
leiste = 2.5;              // Kunststoff der Stiftleiste unter dem ESP

cc_leiste = 2.0;           // Variante platine: optionale 2,0-mm-Stiftleiste unter dem CC1101

/* [Kabelraum (Variante lose)] */
dupont = 20.0;             // Stiftleiste 2,5 + Dupont-Stecker 14 + Biegung
kabelraum = stiftleisten ? dupont : 6.0;

$fn = 48;
eps = 0.01;
lose = (variante == "lose");

// ------------------------------------------------------------ Grundmaße
ant_innen = (antenne_aussen || !lose) ? 0 : ant_l + 1;   // Platine: Feder liegt auf der Platine
innen_l = lose
    ? (stiftleisten ? usb_ueber + esp_l + spiel + 3.0 + 4 + cc_l + 2*spiel + 1 + ant_innen
                    : max(usb_ueber + esp_l + spiel + 3.0, cc_l + 2*spiel + 3 + ant_innen))
    : usb_ueber + spiel + tp_l + spiel + ant_innen;
innen_b = lose ? max(esp_b, cc_b) + 2*spiel + 2 : tp_b + 2*spiel;
aussen_l = innen_l + 2*wand;
aussen_b = innen_b + 2*wand;
r_ecke = 3;
yc = aussen_b / 2;

// Höhen
esp_z0  = lose ? boden + esp_frei_unten                      // Unterkante ESP
               : boden + tp_frei_unten + tp_d + leiste;
tp_z0   = boden + tp_frei_unten;                               // Unterkante Trägerplatine
usb_z   = esp_z0 + esp_d + usb_h/2;                            // Mitte USB-Buchse
h_unten = lose ? esp_z0 + esp_d + usb_h + kabelraum/2
               : esp_z0 + esp_d + usb_h + 1.0;
// Variante lose: Modulmitte so tief, dass die Feder nicht an die Decke stößt
cc_mitte = boden + (ant_d + 2)/2 + 0.3;     // (Deckel-Koordinaten, Decke = 0)
h_oben  = lose ? cc_mitte + cc_d/2 + kabelraum/2 : boden + 1.0;

lippe_h = 4.0;  lippe_d = 1.2;
wulst_r = 0.6;  wulst_z = 2.0;

// ------------------------------------------------------------ Helfer
module rbox(l, b, h, r) {
    hull() for (x=[r, l-r], y=[r, b-r]) translate([x,y,0]) cylinder(r=r, h=h);
}
module langloch_x(b, h, t) {          // abgerundetes Loch, Achse in X
    rotate([0,90,0]) hull() for (s=[-1,1]) translate([0, s*(b-h)/2, 0]) cylinder(d=h, h=t);
}
module schale(h) {
    difference() {
        rbox(aussen_l, aussen_b, h, r_ecke);
        translate([wand, wand, boden]) rbox(innen_l, innen_b, h, r_ecke - wand/2);
    }
}
module schluesselloch() {
    translate([aussen_l/2, yc, -eps]) {
        cylinder(d=7.5, h=boden + 2*eps);
        hull() for (x=[0, 6]) translate([x,0,0]) cylinder(d=3.8, h=boden + 2*eps);
    }
}
// U-Schlitz von oben in eine Stirnwand (für Variante platine)
// b = Breite, h = Höhe des abgerundeten unteren Teils (h = b ergibt einen Halbkreis)
module u_schlitz(x, y, z, b, h) {
    translate([x, y, z]) {
        langloch_x(b, h, wand + 2*eps);
        translate([0, -b/2, 0]) cube([wand + 2*eps, b, 50]);
    }
}

// ===================================================== UNTERTEIL
module unterteil() {
    difference() {
        union() {
            schale(h_unten);
            if (lose) esp_halter(); else tp_auflage();
        }
        // Rastnut für die Wulst der Deckel-Lippe
        for (y=[wand - eps, aussen_b - wand + eps])
            translate([aussen_l/2, y, h_unten - wulst_z]) rotate([0,90,0])
                cylinder(r=wulst_r + 0.15, h=aussen_l*0.5, center=true);
        // Hebelschlitz zum Öffnen
        translate([aussen_l/2 - 2, -eps, h_unten - 1.2]) cube([4, wand + 2*eps, 1.2 + eps]);
        // USB-C
        if (lose) {
            translate([-eps, yc, usb_z]) langloch_x(usb_b + 0.8, usb_h + 0.8, wand + 1);
        } else {
            u_schlitz(-eps, yc, usb_z, usb_b + 0.8, usb_h + 0.8);
            // Antenne
            if (antenne_aussen)
                u_schlitz(aussen_l - wand - eps, yc + ant_versatz, tp_z0 + tp_d + ant_z + cc_leiste/2,
                          ant_d + 1.5, ant_d + 1.5 + cc_leiste);
        }
        // Senkung außen, damit auch dicke Stecker ganz hineingehen
        translate([-eps, yc, usb_z]) langloch_x(12.5, 7.0, 1.0);
        if (wandaufhaengung) schluesselloch();
    }
}

// ---- Variante lose: ESP auf zwei Auflagen + zwei Rastklammern
module esp_halter() {
    x0 = wand + usb_ueber;  x1 = x0 + esp_l + spiel;
    for (x=[x0 - eps, x1 - 2.5]) translate([x, yc - esp_b/2 + 3, 0])
        cube([2.5, esp_b - 6, esp_z0]);
    for (x=[x0 + 1, x1 - 3], s=[-1,1])
        translate([x, yc + s*(esp_b/2 + spiel) + (s<0 ? -1.2 : 0), 0])
            cube([2, 1.2, esp_z0 + esp_d + 1]);
    // Klammern neben der Keramikantenne des ESP (nicht mittig!)
    for (s=[-1,1]) translate([x1, yc + s*6.3 - 1.5, 0]) {
        cube([1.4, 3, esp_z0 + esp_d + 1.4]);
        translate([0, 0, esp_z0 + esp_d + 0.15]) hull() {
            translate([-0.9, 0, 0]) cube([0.9 + eps, 3, 0.4]);
            translate([0, 0, 1.05]) cube([eps, 3, eps]);
        }
    }
}

// ---- Variante platine: Stützen unter der Trägerplatine (ohne Pins zu treffen)
module tp_auflage() {
    x0 = wand + usb_ueber + spiel;
    for (p=[[11, tp_b/2], [33, 4], [33, tp_b - 4], [42, tp_b/2], [58, 4], [58, tp_b - 4]])
        translate([x0 + p[0], wand + spiel + p[1], 0]) cylinder(d=3, h=tp_z0);
}

// ===================================================== DECKEL / OBERTEIL
// Modell-Lage: Decke bei z=0 (so wird er auch gedruckt), Lippe zeigt nach +z
module oberteil() {
    difference() {
        union() {
            schale(h_oben);
            lippe();
            if (lose) cc_tasche(); else tp_niederhalter();
            if (!lose) zungen();
        }
        if (lose && antenne_aussen)
            translate([aussen_l - wand - 1, aussen_b - yc - ant_versatz, cc_mitte])
                rotate([0,90,0]) cylinder(d=ant_d + 2, h=wand + 2);
        // Hebelschlitz (liegt nach dem Umdrehen über dem des Unterteils)
        translate([aussen_l/2 - 2, aussen_b - wand - eps, h_oben - 1.2]) cube([4, wand + 2*eps, 1.2 + eps]);
    }
}

// Sockel unter der Lippe: die Lippe sitzt 0,2 mm weiter innen als die Wand.
// Ohne diesen Sockel würde sie beim Drucken in der Luft beginnen ("schwebende Region").
// Die Unterseite ist 45° abgeschrägt, damit keine Stützen nötig sind.
module lippen_sockel() {
    sh = spiel_klick + lippe_d + 0.2;        // so weit ragt der Sockel nach innen
    translate([0, 0, h_oben - sh - eps]) difference() {
        translate([wand - eps, wand - eps, 0]) rbox(innen_l + 2*eps, innen_b + 2*eps, sh + eps, r_ecke - wand/2);
        hull() {
            translate([wand, wand, -eps]) rbox(innen_l, innen_b, eps, r_ecke - wand/2);
            translate([wand + sh, wand + sh, sh]) rbox(innen_l - 2*sh, innen_b - 2*sh, 2*eps, 1);
        }
    }
}

module lippe() {
    lippen_sockel();
    translate([0, 0, h_oben - eps]) difference() {
        translate([wand + spiel_klick, wand + spiel_klick, 0])
            rbox(innen_l - 2*spiel_klick, innen_b - 2*spiel_klick, lippe_h, r_ecke - wand/2);
        translate([wand + spiel_klick + lippe_d, wand + spiel_klick + lippe_d, -1])
            rbox(innen_l - 2*spiel_klick - 2*lippe_d, innen_b - 2*spiel_klick - 2*lippe_d, lippe_h + 2, 1);
        // Stirnseiten frei lassen (USB / Antenne)
        translate([wand - 1, yc - 7, -1]) cube([lippe_d + 2, 14, lippe_h + 2]);
        translate([aussen_l - wand - lippe_d - 1, yc - 7, -1]) cube([lippe_d + 2, 14, lippe_h + 2]);
    }
    for (y=[wand + spiel_klick, aussen_b - wand - spiel_klick])
        translate([aussen_l/2, y, h_oben + wulst_z]) rotate([0,90,0])
            cylinder(r=wulst_r, h=aussen_l*0.5 - 1, center=true);
}

// CC1101 wird mit der Bauteilseite zur Decke in die Tasche geklickt.
// Es liegt auf drei Stützen (Ecken an der Antennenseite + Mitte an der Pinseite),
// damit die Feder mittig im Antennenloch sitzt.
module cc_tasche() {
    x1 = aussen_l - wand - 0.5 - ant_innen;   // Antennenkante des Moduls
    x0 = x1 - cc_l - 2*spiel;
    yc2 = aussen_b - yc;                     // (Deckel ist gespiegelt)
    auflage = cc_mitte - cc_d/2;             // z der Bauteilseite
    tief = cc_mitte + cc_d/2;                // z der Rückseite
    // Stützen
    for (s=[-1,1]) translate([x1 - 2.2, yc2 + s*(cc_b/2 - 1.1) - 1, boden - eps]) cube([2, 2, auflage - boden]);
    translate([x0 + 2.5, yc2 - 1.5, boden - eps]) cube([2, 3, auflage - boden]);
    // Endanschlag Pin-Seite (nur in der Mitte, Pins bleiben frei)
    translate([x0 - 1.2, yc2 - 3, boden - eps]) cube([1.2, 6, tief - boden - 0.2]);
    if (!antenne_aussen) for (s=[-1,1])
        translate([x1, yc2 + s*5 - 1.5, boden - eps]) cube([1.2, 3, tief - boden + 0.6]);
    // Rastarme an den langen Seiten
    for (s=[-1,1]) translate([x0 + cc_l/2 - 3, yc2 + s*(cc_b/2 + spiel) + (s>0 ? 0 : -1.2), boden - eps]) {
        cube([6, 1.2, tief - boden + 1.4]);
        translate([0, s>0 ? -0.7 : 1.2, tief - boden + 0.15]) hull() {
            cube([6, 0.7, 0.4]);
            translate([0, s>0 ? 0.7 : 0, 1.0]) cube([6, eps, eps]);
        }
    }
}

// Variante platine: Stifte drücken die Trägerplatine neben dem CC1101 nach unten
module tp_niederhalter() {
    x0 = wand + usb_ueber + spiel;
    l = h_oben + h_unten - (tp_z0 + tp_d) - boden + 0.1;   // Decke -> Platinenoberseite (+0,1 Vorspannung)
    // [x, y, Verkürzung]: die mittleren Stifte sind 0,5 mm kürzer (Rückmeldung Testdruck 19.12.2026)
    for (p=[[36, 1.2, 0.5], [36, tp_b - 1.2, 0.5], [27, 1.2, 0.5], [27, tp_b - 1.2, 0.5],
            [60, 1.2, 0], [60, tp_b - 1.2, 0]])
        translate([x0 + p[0], aussen_b - (wand + spiel + p[1]), boden - eps])
            cylinder(d=2.0, h=l - p[2]);
}

// Zungen, die die U-Schlitze oberhalb von USB-Buchse / Antenne schließen
module zungen() {
    zb = h_oben + h_unten;                    // z (Deckel) der Unterteil-Bodenfläche
    // USB
    translate([0, aussen_b - yc - (usb_b + 0.8)/2 + spiel_klick, h_oben - eps])
        cube([wand, usb_b + 0.8 - 2*spiel_klick, zb - usb_z - (usb_h + 0.8)/2 - h_oben]);
    if (antenne_aussen) {
        az = tp_z0 + tp_d + ant_z + cc_leiste/2; ab = ant_d + 1.5; ah = ant_d + 1.5 + cc_leiste;
        translate([aussen_l - wand, aussen_b - yc - ant_versatz - ab/2 + spiel_klick, h_oben - eps])
            cube([wand, ab - 2*spiel_klick, zb - az - ah/2 - h_oben]);
    }
}

// ===================================================== Platzhalter (nur Ansicht)
module esp_dummy() {
    x0 = lose ? wand + usb_ueber : wand + usb_ueber + spiel;
    translate([x0, yc - esp_b/2, esp_z0]) {
        color("#222") cube([esp_l, esp_b, esp_d]);
        color("silver") translate([-usb_ueber, esp_b/2 - usb_b/2, esp_d]) cube([7.5, usb_b, usb_h]);
    }
}
module tp_dummy() {
    x0 = wand + usb_ueber + spiel;
    color("darkgreen") translate([x0, wand + spiel, tp_z0]) cube([tp_l, tp_b, tp_d]);
    color("green") translate([x0 + tp_l - cc_l, yc - cc_b/2, tp_z0 + tp_d]) cube([cc_l, cc_b, cc_d]);
    color("gold") translate([x0 + tp_l - 19 + 2.6 + 1.2, yc + ant_versatz, tp_z0 + tp_d + ant_d/2]) rotate([0,90,0])
        cylinder(d=ant_d, h=12);
}
module cc_dummy() {     // Deckel-Koordinaten
    x1 = aussen_l - wand - 0.5 - ant_innen - spiel;
    yc2 = aussen_b - yc;
    color("green") translate([x1 - cc_l, yc2 - cc_b/2, cc_mitte - cc_d/2]) cube([cc_l, cc_b, cc_d]);
    color("silver") translate([x1 - cc_l + 5, yc2 - 4, cc_mitte - cc_d/2 - (cc_hoehe - cc_d)]) cube([8, 8, cc_hoehe - cc_d]);
    color("gold") translate([x1, yc2 - ant_versatz, cc_mitte]) rotate([0,90,0])
        cylinder(d=ant_d, h=ant_l);
}

// ===================================================== Ausgabe
module deckel_montiert(dz) {
    translate([0, aussen_b, h_unten + h_oben + dz]) rotate([180,0,0]) {
        oberteil(); if (lose) cc_dummy();
    }
}
module innenleben() { esp_dummy(); if (!lose) tp_dummy(); }

if (teil == "unten") unterteil();
else if (teil == "oben") oberteil();
else if (teil == "beide") { unterteil(); translate([0, aussen_b + 8, 0]) oberteil(); }
else if (teil == "montiert") { unterteil(); innenleben(); deckel_montiert(0); }
else if (teil == "explosion") { unterteil(); innenleben(); deckel_montiert(lose ? 20 : 14); }

echo(str("Außenmaße: ", aussen_l, " x ", aussen_b, " x ", h_unten + h_oben, " mm"));
