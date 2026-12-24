"""Schreibt die Häuser aus haeuser.py als Partdown-Teile für 3D Builds und je Haus eine JSON mit dem, was Blender dazu braucht.

  python3 bauen.py PROJEKTORDNER 10 11 12        Teile + main.asm in den Ordner, am-sande-NN.json hierher

Danach im Projekt mit der Kommandozeile von 3D Builds --built alles.json, dann nach_glb.py je Haus (siehe README).
Maße in Metern, x von der Straße gesehen nach rechts, y in das Haus hinein, z nach oben.
"""
import json
import math
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
DATEI = {200: "st-johannis-turm"}
# Endung des Teils -> (Werkstoff, Dichte, Arbeit, Farbe in 3D Builds, Material in Blender, var, Farbton in Blender)
ZIEGEL, PUTZ = ("Backstein", 1800, "Mauern"), ("Kalkputz", 1500, "Verputzen")
STOFFE = {
    "ziegel": (*ZIEGEL, "#8a4a38", "ziegelrot", 0.45, None), "dunkel": (*ZIEGEL, "#5a3a30", "dunkelziegel", 0.4, None),
    "braun": (*ZIEGEL, "#6e4030", "braunziegel", 0.45, None), "rot": (*ZIEGEL, "#a8482f", "rotziegel", 0.5, None),
    "schwarz": (*ZIEGEL, "#2e2a2c", "glazed", 0.45, None), "rosa": (*ZIEGEL, "#c08a80", "rosaziegel", 0.5, None), "grau": (*ZIEGEL, "#8a6a5c", "grauziegel", 0.5, None),
    "weiss": (*PUTZ, "#f0eee6", "plaster", 0.5, (0.93, 0.93, 0.90)), "beige": (*PUTZ, "#ddd0b4", "plaster", 0.5, (0.86, 0.79, 0.64)),
    "gelb": (*PUTZ, "#ecd592", "plaster", 0.5, (0.93, 0.82, 0.52)), "rosaputz": (*PUTZ, "#d9a795", "plaster", 0.5, (0.85, 0.62, 0.54)),
    "band": (*PUTZ, "#b5583c", "plaster", 0.5, (0.70, 0.32, 0.22)), "zier": (*PUTZ, "#f4f2ec", "plaster", 0.5, (0.95, 0.95, 0.92)),
    "stein": ("Sandstein", 2200, "Steinmetz", "#a08a68", "stone", 0.5, (0.78, 0.70, 0.54)),
    "rahmen": ("Eiche, weiß lackiert", 700, "Tischlern", "#f1efe8", "frame", 0.5, (0.90, 0.89, 0.85)),
    "holz": ("Eiche, lackiert", 750, "Tischlern", "#4a3228", "wood", 0.5, (0.13, 0.09, 0.07)),
    "gruen": ("Eiche, lackiert", 750, "Tischlern", "#2f5a57", "wood", 0.5, (0.13, 0.27, 0.25)),
    "glas": ("Glas", 2500, "Zuschnitt", "#7f97a6", "glass", 0.5, None),
    "kupfer": ("Kupfer, patiniert", 8900, "Dachdecker", "#8cc4b0", "kupfer", 0.5, None),
    "dach": ("Tonziegel", 1900, "Dachdecker", "#c2562f", "dach", 0.5, None),
    "balken": ("Eiche", 750, "Zimmern", "#3d2519", "wood", 0.5, (0.17, 0.095, 0.06)),
    "gold": ("Kupfer, vergoldet", 8900, "Schmieden", "#d3a040", "gold", 0.5, None),
    "tafel": ("Eiche, lackiert", 750, "Tischlern", "#23352f", "wood", 0.5, (0.09, 0.15, 0.13)),
    "metall": ("Stahl, lackiert", 7800, "Metallbau", "#555a5e", "dunkel_metall", 0.5, None),
}


def mm(v):
    return "%g" % round(v * 1000, 1)


def punkt(p):
    return "[%s, %s]" % (mm(p[0]), mm(p[1]))


def poly(pts):
    return "polygon([%s])" % ", ".join(punkt(p) for p in pts)


def kreis(x, z, d):
    return "circle(d: %s, center: %s)" % (mm(d), punkt((x, z)))


def linie(pts, breite):
    return "stroke([%s], width: %s)" % (", ".join(punkt(p) for p in pts), mm(breite))


def bogen(p0, p1, durch, n=10):
    """Punkte eines Kreisbogens von p0 über durch nach p1 (ohne p0)."""
    (ax, ay), (bx, by), (cx, cy) = p0, durch, p1
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [p1]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0, am, a1 = (math.atan2(q[1] - uy, q[0] - ux) for q in (p0, durch, p1))
    lang = (a1 - a0) % (2 * math.pi)
    if (am - a0) % (2 * math.pi) > lang:
        lang -= 2 * math.pi
    return [(ux + r * math.cos(a0 + lang * i / n), uy + r * math.sin(a0 + lang * i / n)) for i in range(1, n + 1)]


def oeffnung(w, h, stich=0.0):
    """Rechteck oder Bogenöffnung, Nullpunkt Mitte unten; h ist die Höhe bis zum Bogenscheitel."""
    if not stich:
        return "rect(%s, %s, center: [0, %s])" % (mm(w), mm(h), mm(h / 2))
    return "bogenform(%s, %s, %s)" % (mm(w), mm(h - stich), mm(stich))


class Haus:
    """Sammelt Formen je Werkstoff: Platten (vorn y - dicke, hinten y) und Ausschnitte in den Wänden."""

    def __init__(self, nr, titel):
        self.nr, self.titel = nr, titel
        self.platten, self.schnitte, self.koerper = {}, {}, {}
        self.szene = dict(fenster=[], kaesten=[], innen=[], laden=[], daecher=[], solar=False)

    def platte(self, stoff, formen, y=0.0, dicke=0.05):
        """formen: Text einer Form oder (Form, [(x, z), ...]) für Wiederholungen."""
        self.platten.setdefault(stoff, []).append((formen if isinstance(formen, list) else [formen], y, dicke))

    def schnitt(self, stoff, formen, tiefe=None):
        self.schnitte.setdefault(stoff, []).append((formen if isinstance(formen, list) else [formen], tiefe))

    # ---------------------------------------------------------------- Bauteile
    def wand(self, stoff, umriss, dicke=0.5):
        self.platte(stoff, poly(umriss), dicke, dicke)

    def fenster(self, stoff, orte, w, h, stich=0.0, felder=(2, 3), tiefe=0.18, rahmen="rahmen", breite=0.055, bank=None, gewand=None, gardine=True):
        """orte: [(x, z unten)]. Öffnung, Rahmen mit Sprossen, Scheibe; bank und gewand sind Werkstoffe."""
        o = oeffnung(w, h, stich)
        self.schnitt(stoff, (o, orte))
        spalten, zeilen = felder
        innen = "move(%s, by: [0, %s])" % (oeffnung(w - 2 * breite, h - 2 * breite, stich * 0.9), mm(breite))
        sprossen = ["rect(%s, %s, center: %s)" % (mm(breite if i * 2 == spalten else breite * 0.7), mm(h - breite), punkt((-w / 2 + w * i / spalten, h / 2)))
                    for i in range(1, spalten)]
        voll = h - stich
        sprossen += ["rect(%s, %s, center: %s)" % (mm(w - breite), mm(breite * 0.7), punkt((0, voll * j / zeilen))) for j in range(1, zeilen + (1 if stich else 0))]
        form = "%s - %s" % (o, innen) + "".join(" + " + s for s in sprossen)
        self.platte(rahmen, ("(%s)" % form, orte), tiefe + 0.06, 0.06)
        self.platte("glas", (o, orte), tiefe + 0.045, 0.012)
        if bank:
            self.platte(bank, ("rect(%s, 90, center: [0, -45])" % mm(w + 0.24), orte), 0.0, 0.08)
        if gewand:
            r = 0.16
            self.platte(gewand, ("(%s - %s)" % ("move(%s, by: [0, %s])" % (oeffnung(w + 2 * r, h + 2 * r, stich), mm(-r)), o), orte), 0.0, 0.05)
        if gardine and w > 0.45:
            self.szene["fenster"] += [[x, z, w * 0.95, h - stich * 0.7, tiefe + 0.12] for x, z in orte]

    def nische(self, stoff, orte, w, h, stich=0.0, tiefe=0.12, grund=None):
        self.schnitt(stoff, (oeffnung(w, h, stich), orte), tiefe)
        if grund:
            self.platte(grund, (oeffnung(w, h, stich), orte), tiefe, 0.02)

    def laden(self, stoff, x0, x1, h=2.9, felder=3, rahmen="rahmen", stich=0.0):
        """Schaufenster oder Ladentür im Erdgeschoss."""
        self.fenster(stoff, [((x0 + x1) / 2, 0.08)], x1 - x0, h, stich, (felder, 1), 0.25, rahmen, 0.08, gardine=False)
        self.platte(rahmen, "rect(%s, 70, center: %s)" % (mm(x1 - x0 - 0.1), punkt(((x0 + x1) / 2, h * 0.78))), 0.31, 0.06)
        self.platte(rahmen, "rect(%s, 450, center: %s)" % (mm(x1 - x0 - 0.1), punkt(((x0 + x1) / 2, 0.36))), 0.30, 0.05)

    def gesims(self, stoff, x0, x1, z, h=0.25, aus=0.18):
        """Dreifach gestuftes Gesims, Oberkante bei z."""
        for i, (a, b) in enumerate(((1.0, 0.36), (0.66, 0.34), (0.33, 0.30))):
            unten = z - h * (sum((0.36, 0.34, 0.30)[:i]) + b)
            self.platte(stoff, "rect(%s, %s, center: %s)" % (mm(x1 - x0 + 2 * aus * a * 0.5), mm(h * b), punkt(((x0 + x1) / 2, unten + h * b / 2))), 0.02, aus * a + 0.02)

    def streifen(self, stoff, xs, z0, z1, b=0.25, aus=0.1):
        self.platte(stoff, ("rect(%s, %s, center: [0, %s])" % (mm(b), mm(z1 - z0), mm((z1 - z0) / 2)), [(x, z0) for x in xs]), 0.02, aus + 0.02)

    def staffel(self, stoff, x, stufen, kappe, dicke=0.5):
        """Stufengiebel über x, stufen = [(halbe Breite, Höhe)] von unten nach oben, mit Abdeckplatten."""
        r = []
        for i, (b, z) in enumerate(stufen):
            r.append((b, z))
            if i + 1 < len(stufen):
                r.append((stufen[i + 1][0], z))
        self.wand(stoff, [(x - stufen[0][0], 0), (x + stufen[0][0], 0)] + [(x + b, z) for b, z in r] + [(x - b, z) for b, z in reversed(r)], dicke)
        for i, (b, z) in enumerate(stufen):
            innen = stufen[i + 1][0] if i + 1 < len(stufen) else 0.0
            for s in ((-1, 1) if innen else (1,)):
                a0, a1 = (innen - 0.02, b + 0.08) if innen else (-b - 0.08, b + 0.08)
                m = (a0 + a1) / 2 * s
                self.platte(kappe, ["rect(%s, 170, center: %s)" % (mm(a1 - a0), punkt((x + m, z + 0.0))),
                                    "rect(%s, 130, center: %s)" % (mm(a1 - a0 - 0.12), punkt((x + m, z + 0.14)))], dicke + 0.08, dicke + 0.17)

    def giebel(self, stoff, x, b, traufe, kontur, kappe, dicke=0.5, breite=0.2):
        """Freier Giebel: kontur = Punkte der rechten Seite von (b, traufe) bis zur Spitze; links gespiegelt."""
        rechts = [(b, traufe)] + kontur
        spitze = rechts[-1][0] <= 0.001
        links = [(-u, z) for u, z in reversed(rechts[:-1] if spitze else rechts)]
        self.wand(stoff, [(x - b, 0), (x + b, 0)] + [(x + u, z) for u, z in rechts] + [(x + u, z) for u, z in links], dicke)
        if kappe:
            self.platte(kappe, [linie([(x + u, z) for u, z in rechts], breite), linie([(x + u, z) for u, z in links], breite)], dicke + 0.06, dicke + 0.14)

    def dach(self, x, b, traufe, first, tiefe=16.0, stoff="ziegel", vorn=0.45, solar=False):
        """Satteldach mit First in die Tiefe und Hauskörper darunter."""
        self.koerper.setdefault(stoff, []).append(("xy", "rect(%s, %s, center: %s)" % (mm(2 * b - 0.04), mm(tiefe), punkt((x, vorn + tiefe / 2))), 0.0, traufe))
        self.koerper.setdefault("dach", []).append(("xz", "%s - %s" % (poly([(x - b - 0.1, traufe - 0.05), (x + b + 0.1, traufe - 0.05), (x, first)]),
                                                                       poly([(x - b + 0.35, traufe - 0.1), (x + b - 0.35, traufe - 0.1), (x, first - 0.4)])), vorn, tiefe))
        ende = vorn + tiefe
        self.koerper.setdefault(stoff, []).append(("xz", poly([(x - b, traufe), (x + b, traufe), (x, first - 0.1)]), ende - 0.3, 0.3))
        for s in (-1, 1):
            self.szene["daecher"].append([[x + s * (b + 0.1), vorn, traufe - 0.05], [x + s * (b + 0.1), ende, traufe - 0.05], [x, ende, first], [x, vorn, first]])
        self.szene["solar"] = self.szene["solar"] or solar

    def querdach(self, x0, x1, traufe, first, tiefe=10.0, stoff="ziegel", solar=False):
        """Traufständig: First längs der Straße."""
        m, b = (x0 + x1) / 2, x1 - x0
        self.koerper.setdefault(stoff, []).append(("xy", "rect(%s, %s, center: %s)" % (mm(b - 0.04), mm(tiefe), punkt((m, 0.45 + tiefe / 2))), 0.0, traufe))
        yv, yh, ym = -0.3, tiefe + 0.75, 0.45 + tiefe / 2
        self.koerper.setdefault("dach", []).append(("yz", poly([(yv, traufe - 0.05), (yh, traufe - 0.05), (ym, first)]), x0, b))
        for y in (yv, yh):
            self.szene["daecher"].append([[x0, y, traufe - 0.05], [x1, y, traufe - 0.05], [x1, ym, first], [x0, ym, first]])
        self.szene["solar"] = self.szene["solar"] or solar

    def innen(self, pts, y=0.75):
        self.szene["innen"].append([[x, y, z] for x, z in pts])

    def innenladen(self, x0, x1, h=3.3, y=2.4):
        self.szene["laden"].append([[x0, y, 0.02], [x1, y, 0.02], [x1, y, h], [x0, y, h]])

    def kasten(self, x0, x1, z, gr=1.2):
        self.szene["kaesten"].append([x0, x1, z, gr])

    # ---------------------------------------------------------------- Ausgabe
    def teile(self):
        aus = {}
        stoffe = list(dict.fromkeys(list(self.platten) + list(self.koerper)))
        for s in stoffe:
            wst, dichte, arbeit, farbe = STOFFE[s][:4]
            z = ["partdown 2", 'part "Nr. %d %s, %s" {' % (self.nr, self.titel, s), '  material "%s" (density: %d kg/m3)' % (wst, dichte), '  color "%s"' % farbe,
                 '  made by "%s"' % arbeit,
                 "  let bogenform = formula(w, h, s, is: path([-w / 2, 0], line([w / 2, 0]), line([w / 2, h]), arc([-w / 2, h], through: [0, h + s])))"]

            def skizze(name, ebene, formen):
                z.append("  sketch %s on %s {" % (name, ebene))
                for i, f in enumerate(formen):
                    text = f if isinstance(f, str) else "repeat(%s, at: [%s])" % (f[0], ", ".join(punkt(p) for p in f[1]))
                    z.append("    f%d = %s" % (i, text))
                z.append("  }")
            waende = [p for p in self.platten.get(s, []) if p[2] >= 0.4 and s in self.schnitte and p[0][0].startswith("polygon")]
            for i, (formen, y, d) in enumerate(waende):
                skizze("umriss%d" % i, "xz(%s)" % mm(-y), formen)
                z.append("  wand%d = extrude(umriss%d, %s)" % (i, i, mm(d)))
            for i, (formen, tiefe) in enumerate(self.schnitte.get(s, []) if waende else []):
                skizze("loch%d" % i, "xz", formen)
                z.append("  ausschnitt%d = cut(loch%d%s)" % (i, i, ", depth: " + mm(tiefe) if tiefe else ""))
            for i, (formen, y, d) in enumerate(p for p in self.platten.get(s, []) if p not in waende):
                skizze("form%d" % i, "xz(%s)" % mm(-y), formen)
                z.append("  platte%d = extrude(form%d, %s)" % (i, i, mm(d)))
            for i, (ebene, form, start, lang) in enumerate(self.koerper.get(s, [])):
                # xz zeigt nach vorn, darum wird dort nach hinten gezogen
                skizze("plan%d" % i, "%s(%s)" % (ebene, mm(-start - lang if ebene == "xz" else start)), [form])
                z.append("  koerper%d = extrude(plan%d, %s)" % (i, i, mm(lang)))
            z += ["  frame fuss = place(origin: [0, 0, 0], z: [0, 0, 1], x: [1, 0, 0])", "}"]
            aus["h%d_%s" % (self.nr, s)] = "\n".join(z) + "\n"
        return aus

    def json(self):
        d = dict(self.szene)
        d["stoff"] = {"h%d_%s" % (self.nr, s): STOFFE[s][4:] for s in dict.fromkeys(list(self.platten) + list(self.koerper))}
        return d


def main(ziel, nummern):
    import haeuser
    os.makedirs(ziel, exist_ok=True)
    asm = ["partdown 2", 'assembly "Häuser am Sande" {']
    zeilen, x, i = [], 0.0, 0
    for nr in nummern:
        h = haeuser.BAU[nr]()
        breite = haeuser.BREITE[nr]
        x += breite / 2
        zeilen.append("  frame platz_%d = place(origin: [%s, 0, 0], z: [0, 0, 1], x: [1, 0, 0])" % (nr, mm(x)))
        x += breite / 2 + 1.5                              # nur zum Ansehen nebeneinander
        for name, text in h.teile().items():
            open(os.path.join(ziel, name + ".part.txt"), "w", encoding="utf-8").write(text)
            asm.append('  use %s = part("%s.part")' % (name, name))
            zeilen.append("  joint j%d = fixed(platz_%d, %s.fuss, same_way: true)" % (i, nr, name)); i += 1
        json.dump(dict(breite=breite, **h.json()), open(os.path.join(HIER, DATEI.get(nr, "am-sande-%d" % nr) + ".json"), "w", encoding="utf-8"), ensure_ascii=False)
    open(os.path.join(ziel, "main.asm.txt"), "w", encoding="utf-8").write("\n".join(asm + zeilen + ["}"]) + "\n")
    print("Häuser", nummern, "Teile", i)


if __name__ == "__main__":
    main(sys.argv[1], [int(a) for a in sys.argv[2:]])
