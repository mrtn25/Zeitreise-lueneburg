"""Maße der Häuser am Sande für 2035, abgelesen aus dem entzerrten Foto und der Vorlage (assets/referenz/zukunft), Breiten aus LoD2.

Alle Höhen sind geschätzt [S]. x = 0 ist die Mitte der LoD2-Fassade."""
import math

from bauen import Haus, bogen, kreis, linie, oeffnung, poly

BREITE = {10: 6.0, 11: 9.3, 12: 12.4, 13: 11.0, 15: 13.8, 16: 13.7, 50: 15.6, 51: 10.5, 52: 12.1, 53: 13.3}


def reihe(mitte, abstand, n):
    return [round(mitte + (i - (n - 1) / 2) * abstand, 3) for i in range(n)]


def auf(xs, z):
    return [(x, z) for x in xs]


def nr10():
    h = Haus(10, "kleiner Stufengiebel")
    s = "ziegel"
    h.staffel(s, 0, [(3.0, 8.6), (1.95, 10.4), (0.95, 12.3)], "zier")
    h.dach(0, 2.95, 7.9, 11.6, stoff=s)
    h.laden(s, -2.6, -0.5); h.laden(s, 0.1, 2.6)
    h.fenster(s, auf(reihe(0, 1.55, 3), 3.7), 1.25, 2.0, 0, (2, 2), gewand="zier")
    h.streifen("zier", (-2.45, 2.45), 3.5, 6.0, 0.2, 0.08)
    h.gesims("zier", -3.0, 3.0, 6.5, 0.4, 0.2); h.gesims("zier", -3.0, 3.0, 3.4, 0.25, 0.14)
    h.nische(s, auf(reihe(0, 1.05, 5), 6.8), 0.62, 1.35, 0.3, 0.14)
    h.fenster(s, auf(reihe(0, 1.05, 3), 8.8), 0.55, 1.2, 0.27, (2, 2))
    h.nische(s, auf((-0.4, 0.4), 10.75), 0.45, 1.1, 0.22, 0.14)
    h.innen([(-2.8, 3.4), (2.8, 3.4), (2.8, 8.2), (1.2, 10.2), (-1.2, 10.2), (-2.8, 8.2)]); h.innenladen(-2.8, 2.8)
    h.kasten(-2.6, 2.6, 3.6); h.kasten(-2.6, 2.6, 6.75, 1.1); h.kasten(-1.7, 1.7, 8.75, 1.0)
    return h


def nr11():
    h = Haus(11, "weißer Volutengiebel")
    s = "weiss"
    k = [(4.65, 7.6), (4.3, 7.6)] + bogen((4.3, 7.6), (1.75, 11.9), (2.55, 9.1)) + [(1.75, 13.0)]
    h.giebel(s, 0, 4.65, 7.0, k, "zier")
    # Haube mit Rundbogen
    h.platte("zier", poly([(2.15, 13.1)] + bogen((2.15, 13.1), (-2.15, 13.1), (0, 14.7), 16)), 0.55, 0.75)
    h.gesims("band", -2.1, 2.1, 13.15, 0.32, 0.26); h.gesims("band", -2.5, 2.5, 9.75, 0.24, 0.12)
    h.gesims("zier", -4.65, 4.65, 5.1, 0.28, 0.16)
    h.dach(0, 4.6, 7.2, 14.0, stoff=s, solar=True)
    for a, b in ((-4.3, -2.35), (-1.95, 0.0), (0.4, 2.35), (2.75, 4.3)):
        h.laden(s, a, b, 2.0, 2)
    h.fenster(s, auf(reihe(0, 2.1, 4), 2.75), 1.25, 1.85, 0, (2, 3), gewand="zier")
    h.fenster(s, auf(reihe(0, 1.15, 7), 5.35), 0.72, 1.45, 0.36, (2, 2), gewand="zier")
    h.fenster(s, auf(reihe(0, 1.35, 4), 7.75), 0.72, 1.45, 0.3, (2, 2), gewand="zier")
    h.fenster(s, [(0, 10.3)], 0.85, 1.6, 0.42, (2, 2), gewand="zier")
    # Wetterfahne
    h.platte("metall", ["rect(50, 1500, center: [0, 15400])", "rect(1300, 45, center: [0, 15700])", poly([(0.1, 15.75), (0.95, 15.8), (0.75, 16.15), (0.45, 16.0), (0.2, 16.25)])], 0.0, 0.05)
    h.innen([(-4.5, 2.5), (4.5, 2.5), (4.5, 7.3), (1.5, 11.6), (-1.5, 11.6), (-4.5, 7.3)]); h.innenladen(-4.5, 4.5, 2.4)
    h.kasten(-4.4, 4.4, 5.25, 1.15); h.kasten(-4.4, 4.4, 2.7, 1.1); h.kasten(-3.0, 3.0, 7.7, 1.1)
    return h


def nr12():
    h = Haus(12, "hoher Dreiecksgiebel")
    s = "grau"
    h.giebel(s, 0, 6.2, 8.4, [(5.2, 8.4), (5.2, 9.6), (4.9, 9.6), (1.5, 16.9)], "zier", breite=0.42)
    h.platte("zier", poly([(-2.2, 17.05), (2.2, 17.05), (0, 18.5)]), 0.56, 0.78); h.gesims("zier", -1.75, 1.75, 17.1, 0.3, 0.3)
    h.dach(0, 6.15, 8.4, 17.0, 18, stoff=s, solar=True)
    h.laden(s, -5.8, -3.3, 1.75); h.laden(s, -2.7, 0.2, 1.75, 4); h.laden(s, 0.9, 2.3, 1.75, 2); h.laden(s, 3.0, 5.8, 1.75, 4)
    h.fenster(s, auf(reihe(0, 2.05, 6), 2.55), 1.15, 1.5, 0, (2, 2), bank="zier")
    h.fenster(s, auf(reihe(0, 2.05, 6), 5.2), 1.15, 1.6, 0, (2, 2), bank="zier")
    h.fenster(s, auf(reihe(0, 2.4, 3), 8.65), 1.1, 1.15, 0, (2, 2), bank="zier")
    h.fenster(s, auf(reihe(0, 2.4, 3), 11.1), 1.0, 1.05, 0, (2, 2), bank="zier")
    h.fenster(s, [(0, 13.5)], 1.05, 1.0, 0, (2, 2), bank="zier")
    h.schnitt(s, kreis(0, 16.0, 0.75), 0.2); h.platte("zier", "%s - %s" % (kreis(0, 16.0, 0.95), kreis(0, 16.0, 0.72)), 0.0, 0.05)
    h.gesims(s, -6.2, 6.2, 8.1, 0.25, 0.14); h.gesims(s, -6.2, 6.2, 4.6, 0.2, 0.1)
    h.innen([(-6, 2.3), (6, 2.3), (6, 8.3), (1.6, 15.2), (-1.6, 15.2), (-6, 8.3)]); h.innenladen(-6, 6, 2.2)
    h.kasten(-5.8, 5.8, 5.1); h.kasten(-5.8, 5.8, 2.5, 1.1); h.kasten(-3.2, 3.2, 8.55, 1.1); h.kasten(-1.0, 1.0, 13.4, 1.0)
    return h


def nr13():
    h = Haus(13, "dunkler Renaissancegiebel")
    s = "dunkel"
    h.staffel(s, 0, [(5.5, 13.6), (3.1, 16.3), (1.7, 18.8)], "braun")
    h.dach(0, 5.45, 11.6, 17.6, stoff=s)
    for a, b in ((-5.1, -2.2), (-1.4, 1.4), (2.2, 5.1)):
        h.laden(s, a, b, 3.0, 4, "holz")
    h.fenster(s, auf(reihe(0, 1.3, 8), 5.2), 0.8, 2.0, 0.2, (2, 3), rahmen="rahmen")
    h.streifen("holz", reihe(0, 1.3, 9), 4.7, 7.9, 0.16, 0.12)
    for z in (4.75, 8.15):                                     # helle Medaillonbänder
        h.gesims("stein", -5.5, 5.5, z + 0.32, 0.14, 0.18)
        h.platte("zier", (kreis(0, 0, 0.42), auf(reihe(0, 1.3, 8), z)), 0.0, 0.07)
    h.nische(s, auf(reihe(0, 1.3, 8), 8.8), 0.75, 1.75, 0.37, 0.16)
    h.fenster(s, auf(reihe(0, 1.3, 6), 11.2), 0.7, 1.6, 0.35, (2, 2))
    h.gesims("zier", -5.5, 5.5, 11.0, 0.18, 0.14); h.gesims("zier", -3.1, 3.1, 13.6, 0.18, 0.14)
    h.nische(s, auf(reihe(0, 1.3, 4), 14.0), 0.75, 1.8, 0.37, 0.16)
    h.nische(s, auf(reihe(0, 1.1, 2), 16.7), 0.7, 1.6, 0.35, 0.16)
    h.innen([(-5.3, 3.6), (5.3, 3.6), (5.3, 13), (-5.3, 13)]); h.innenladen(-5.3, 5.3, 3.4)
    h.kasten(-5.3, 5.3, 5.05, 1.2); h.kasten(-4.2, 4.2, 11.1, 1.15); h.kasten(-5.3, 5.3, 8.6, 1.1)
    return h


def nr15():
    h = Haus(15, "Kaufhaus mit Erkern")
    s = "braun"
    h.staffel(s, 0, [(6.9, 11.4), (4.7, 14.6), (3.2, 17.0), (1.5, 19.6)], "zier")
    h.dach(0, 6.85, 10.6, 18.0, stoff=s)
    h.laden(s, -6.4, -2.6, 3.1, 4, "holz"); h.laden(s, -1.9, 1.9, 3.1, 4, "holz"); h.laden(s, 2.6, 6.4, 3.1, 4, "holz")
    for x in (-3.4, 3.4):                                      # zweigeschossige Erker, 0,8 m vor der Wand
        for z in (4.2, 7.6):
            f = "rect(3600, 2700, center: %s)" % ("[%d, %d]" % (x * 1000, (z + 1.35) * 1000))
            loch = "repeat(rect(780, 2200), at: [%s])" % ", ".join("[%d, %d]" % ((x + d) * 1000, (z + 1.4) * 1000) for d in (-1.29, -0.43, 0.43, 1.29))
            h.platte("rahmen", "%s - %s" % (f, loch), -0.72, 0.08); h.platte("glas", f, -0.70, 0.012)
            for s_ in (-1, 1):
                h.platte("rahmen", "rect(80, 2700, center: [%d, %d])" % ((x + s_ * 1.76) * 1000, (z + 1.35) * 1000), 0.0, 0.8)
            h.platte("holz", "rect(3800, 320, center: [%d, %d])" % (x * 1000, (z - 0.15) * 1000), 0.0, 0.9)
        h.platte("holz", "rect(3900, 260, center: [%d, 10420])" % (x * 1000), 0.0, 0.95)
    h.fenster(s, auf((-0.55, 0.55), 4.4), 0.85, 2.2, 0.2, (2, 3), gewand="stein"); h.fenster(s, auf((-0.55, 0.55), 7.8), 0.85, 2.2, 0.2, (2, 3), gewand="stein")
    h.fenster(s, auf(reihe(0, 1.6, 5), 11.6), 0.95, 1.9, 0.3, (2, 3), gewand="stein")
    h.fenster(s, auf(reihe(0, 1.5, 3), 14.9), 0.8, 1.6, 0.4, (2, 2), gewand="stein"); h.nische(s, [(0, 17.4)], 0.9, 1.6, 0.45, 0.16)
    h.gesims("stein", -6.9, 6.9, 3.8, 0.3, 0.2); h.gesims("stein", -6.9, 6.9, 11.2, 0.25, 0.16)
    h.innen([(-6.7, 3.8), (6.7, 3.8), (6.7, 11), (2, 16.5), (-2, 16.5), (-6.7, 11)]); h.innenladen(-6.7, 6.7, 3.6)
    h.kasten(-4.2, 4.2, 11.5, 1.2); h.kasten(-1.2, 1.2, 4.3, 1.1); h.kasten(-1.2, 1.2, 7.7, 1.1)
    return h


def nr16():
    h = Haus(16, "geschweifter Giebel")
    s = "rosa"
    k = [(6.85, 8.8), (6.2, 8.8)] + bogen((6.2, 8.8), (3.6, 11.6), (4.2, 9.8)) + [(3.6, 12.2), (3.1, 12.2)] + bogen((3.1, 12.2), (1.6, 14.4), (2.0, 13.0)) + bogen((1.6, 14.4), (0, 16.2), (1.2, 15.7))
    h.giebel(s, 0, 6.85, 8.4, k, "zier", breite=0.34)
    h.dach(0, 6.8, 8.2, 14.6, stoff=s, solar=True)
    h.laden(s, -6.4, -2.6, 2.9, 4, "holz"); h.laden(s, -1.6, 1.6, 2.9, 3, "holz"); h.laden(s, 2.6, 6.4, 2.9, 4, "holz")
    h.fenster(s, auf(reihe(0, 1.9, 7), 4.4), 1.15, 2.2, 0, (2, 3), gewand="zier")
    h.fenster(s, auf(reihe(0, 1.8, 5), 8.9), 0.95, 1.7, 0.2, (2, 2), gewand="zier"); h.fenster(s, auf(reihe(0, 1.6, 2), 12.4), 0.8, 1.3, 0.3, (2, 2), gewand="zier")
    h.platte("zier", (poly([(-0.8, 0), (0.8, 0), (0, 0.45)]), auf(reihe(0, 1.9, 7), 6.85)), 0.0, 0.14)
    h.platte("zier", kreis(0, 15.0, 0.9), 0.0, 0.1)
    h.gesims("zier", -6.85, 6.85, 8.35, 0.45, 0.3); h.gesims("zier", -3.6, 3.6, 12.0, 0.28, 0.2); h.gesims("zier", -6.85, 6.85, 3.7, 0.3, 0.2)
    h.innen([(-6.7, 3.6), (6.7, 3.6), (6.7, 8.4), (2.2, 13.8), (-2.2, 13.8), (-6.7, 8.4)]); h.innenladen(-6.7, 6.7)
    h.kasten(-6.5, 6.5, 4.3); h.kasten(-4.3, 4.3, 8.8, 1.1)
    return h


def nr53():
    h = Haus(53, "zwei schmale Giebelhäuser")
    a, x = "ziegel", -3.77                                     # links: kleines Haus mit gemauertem Staffelgiebel
    h.staffel(a, x, [(2.87, 11.0), (1.95, 13.1), (1.0, 15.1)], "ziegel")
    h.dach(x, 2.85, 10.0, 14.2, stoff=a)
    h.laden(a, x - 2.5, x - 0.2); h.laden(a, x + 0.4, x + 2.5, 2.9, 2)
    h.fenster(a, auf((x - 1.1, x + 1.1), 3.75), 0.95, 1.8, 0.12, (2, 3), bank="zier"); h.fenster(a, auf((x - 1.1, x + 1.1), 6.5), 0.95, 1.5, 0.12, (2, 2), bank="zier")
    h.gesims(a, x - 2.87, x + 2.87, 9.2, 0.55, 0.16); h.gesims(a, x - 2.87, x + 2.87, 6.0, 0.2, 0.1)
    h.streifen(a, reihe(x, 0.92, 7), 9.2, 10.85, 0.26, 0.13); h.streifen(a, reihe(x, 0.92, 5), 10.8, 12.95, 0.26, 0.13); h.streifen(a, reihe(x, 0.92, 3), 12.9, 14.95, 0.26, 0.13)
    h.nische(a, auf(reihe(x, 0.92, 6), 9.4), 0.5, 1.2, 0.25, 0.14); h.nische(a, auf(reihe(x, 0.92, 4), 11.3), 0.5, 1.4, 0.25, 0.14); h.nische(a, auf(reihe(x, 0.92, 2), 13.4), 0.5, 1.3, 0.25, 0.14)
    b, x = "braun", 2.88                                       # rechts: durchgehende Lisenen vom ersten Stock bis in die Stufen
    h.staffel(b, x, [(3.76, 9.9), (2.7, 12.4), (1.3, 15.0)], "braun")
    h.dach(x, 3.72, 9.0, 13.6, stoff=b)
    h.laden(b, x - 3.3, x - 0.4, 3.0, 4); h.laden(b, x + 0.3, x + 1.5, 3.0, 2); h.laden(b, x + 2.0, x + 3.4, 3.0, 2)
    h.gesims(b, x - 3.76, x + 3.76, 4.0, 0.25, 0.16)
    fuenf = reihe(x, 1.4, 5)
    h.fenster(b, auf(fuenf, 4.3), 0.62, 1.5, 0.31, (2, 2))
    h.fenster(b, auf(fuenf, 6.5), 0.62, 1.4, 0.31, (2, 2)); h.nische(b, auf(fuenf, 8.2), 0.62, 1.35, 0.31, 0.16)
    h.nische(b, auf(reihe(x, 1.4, 3), 10.1), 0.62, 1.9, 0.31, 0.16); h.nische(b, [(x, 12.7)], 0.62, 1.8, 0.31, 0.16)
    for aus, breit in ((0.10, 0.62), (0.20, 0.36), (0.30, 0.16)):   # gestufte Rundstäbe
        h.streifen(b, reihe(x, 1.4, 6), 4.0, 9.8, breit, aus); h.streifen(b, reihe(x, 1.4, 4), 9.7, 12.3, breit, aus); h.streifen(b, reihe(x, 1.4, 2), 12.2, 14.9, breit, aus)
    # Kranbalken mit Blechdach
    h.platte("metall", poly([(x + 0.1, 11.0), (x + 1.3, 11.0), (x + 0.7, 11.45)]), 0.0, 1.6)
    h.platte("holz", "rect(180, 200, center: [%d, 10900])" % ((x + 0.7) * 1000), 0.0, 1.4)
    h.innen([(-6.5, 3.5), (6.5, 3.5), (6.5, 9.4), (-6.5, 9.4)]); h.innenladen(-6.5, 6.5)
    h.kasten(-6.5, -1.0, 3.65); h.kasten(-6.5, -1.0, 6.4); h.kasten(-0.7, 6.5, 4.2, 1.25)
    return h


def nr52():
    h = Haus(52, "weißer Giebel mit Kupferhaube und rosa Stufengiebel")
    s, x = "weiss", -2.25
    h.giebel(s, x, 3.8, 8.7, [(3.45, 8.7), (3.45, 9.3), (1.55, 13.7)], "kupfer", breite=0.3)
    h.gesims("zier", x - 1.75, x + 1.75, 14.2, 0.5, 0.34)
    h.platte("zier", "%s - %s" % (poly([(x - 2.15, 14.2), (x + 2.15, 14.2), (x, 15.9)]), poly([(x - 1.35, 14.4), (x + 1.35, 14.4), (x, 15.45)])), 0.5, 0.8)
    h.platte(s, poly([(x - 1.5, 14.3), (x + 1.5, 14.3), (x, 15.5)]), 0.5, 0.5)
    h.platte("kupfer", linie([(x - 2.3, 14.18), (x, 16.0), (x + 2.3, 14.18)], 0.14), 1.3, 1.7)
    h.dach(x, 3.75, 8.6, 13.4, 14, stoff=s, solar=True)
    h.laden(s, x - 3.4, x - 0.3, 3.0, 4); h.laden(s, x + 0.3, x + 1.4, 3.0, 2); h.laden(s, x + 1.8, x + 3.4, 3.0, 2)
    h.fenster(s, auf(reihe(x, 1.15, 6), 4.4), 0.85, 1.9, 0, (2, 3), gewand="zier")
    h.fenster(s, auf(reihe(x, 1.3, 4), 7.75), 0.75, 1.45, 0, (2, 2), gewand="zier")
    h.fenster(s, auf(reihe(x, 1.3, 2), 10.4), 0.7, 1.0, 0, (2, 2), gewand="zier")
    h.schnitt(s, kreis(x, 12.6, 0.6), 0.2); h.platte("zier", "%s - %s" % (kreis(x, 12.6, 0.8), kreis(x, 12.6, 0.58)), 0.0, 0.05)
    h.gesims("zier", x - 3.8, x + 3.8, 7.35, 0.35, 0.24); h.gesims("zier", x - 3.8, x + 3.8, 4.0, 0.3, 0.2); h.gesims("zier", x - 2.6, x + 2.6, 9.95, 0.18, 0.12)
    r, y = "rosa", 3.8
    h.staffel(r, y, [(2.25, 10.6), (1.55, 12.4), (0.8, 14.2)], "rosa")
    h.dach(y, 2.22, 9.8, 13.4, stoff=r)
    h.laden(r, y - 1.9, y + 0.5); h.laden(r, y + 0.9, y + 1.95, 2.9, 2)
    h.fenster(r, auf(reihe(y, 1.35, 3), 3.7), 0.9, 1.95, 0.15, (2, 3), gewand="band")
    drei = auf(reihe(y, 1.35, 3), 6.7)
    h.schnitt(r, (oeffnung(0.8, 1.3), drei))                    # heller Putz über dem ersten Stock, Fenster gehen hindurch
    h.platte("beige", "rect(4500, 2300, center: [%d, 7300]) - repeat(%s, at: [%s])" % (y * 1000, oeffnung(0.8, 1.3), ", ".join("[%d, 6700]" % (q * 1000) for q, _ in drei)), 0.0, 0.04)
    h.platte("rahmen", ("(rect(800, 1300, center: [0, 650]) - repeat(rect(320, 1180), at: [[-195, 650], [195, 650]]))", drei), 0.24, 0.06)
    h.platte("glas", ("rect(790, 1290, center: [0, 650])", drei), 0.225, 0.012)
    h.nische(r, auf(reihe(y, 1.0, 4), 8.9), 0.6, 1.5, 0.3, 0.14); h.nische(r, auf(reihe(y, 1.0, 3), 10.9), 0.55, 1.3, 0.27, 0.14); h.nische(r, [(y, 12.7)], 0.55, 1.3, 0.27, 0.14)
    h.streifen(r, reihe(y, 1.0, 5), 8.6, 10.45, 0.2, 0.1); h.streifen(r, reihe(y, 1.0, 4), 10.5, 12.25, 0.2, 0.1); h.streifen(r, reihe(y, 1.0, 2), 12.3, 14.05, 0.2, 0.1)
    h.innen([(-5.9, 3.6), (5.9, 3.6), (5.9, 9), (-1.2, 11.8), (-3.2, 11.8), (-5.9, 9)]); h.innenladen(-5.9, 5.9)
    h.kasten(x - 3.6, x + 3.6, 4.25); h.kasten(x - 2.8, x + 2.8, 7.6); h.kasten(x - 1.3, x + 1.3, 10.3, 1.1); h.kasten(y - 2.1, y + 2.1, 3.6); h.kasten(y - 2.0, y + 2.0, 6.5, 1.1)
    return h


def nr51():
    h = Haus(51, "heller Giebel mit Rundbogenhaube")
    s = "beige"
    k = [(5.25, 9.4), (4.6, 9.4)] + bogen((4.6, 9.4), (2.0, 12.4), (2.6, 10.2)) + [(2.0, 13.0)]
    h.giebel(s, 0, 5.25, 9.0, k, "zier", breite=0.3)
    h.platte("zier", poly([(2.35, 13.1)] + bogen((2.35, 13.1), (-2.35, 13.1), (0, 15.2), 18)) + " - " + poly([(1.75, 13.35)] + bogen((1.75, 13.35), (-1.75, 13.35), (0, 14.8), 18)), 0.5, 0.8)
    h.platte(s, poly([(2.0, 13.1)] + bogen((2.0, 13.1), (-2.0, 13.1), (0, 14.9), 18)), 0.5, 0.5)
    h.platte("zier", kreis(0, 13.95, 0.8), 0.0, 0.08)
    h.gesims("zier", -2.3, 2.3, 13.2, 0.4, 0.34)
    for x in (-4.2, 4.2):                                      # kleine Rundgiebel auf den Schultern
        h.platte("zier", poly([(x + 0.95, 9.5)] + bogen((x + 0.95, 9.5), (x - 0.95, 9.5), (x, 10.5), 12)), 0.45, 0.65)
    h.dach(0, 5.2, 8.9, 13.6, 14, stoff=s, solar=True)
    h.laden(s, -4.9, -1.9, 2.4, 4); h.laden(s, -1.2, 1.2, 2.4, 3); h.laden(s, 1.9, 4.9, 2.4, 4)
    h.fenster(s, auf(reihe(0, 1.95, 5), 3.3), 1.25, 2.4, 0, (2, 3), gewand="zier")
    h.fenster(s, auf(reihe(0, 1.95, 5), 7.05), 1.1, 1.6, 0.15, (2, 2), gewand="zier")
    h.fenster(s, auf(reihe(0, 1.5, 3), 9.9), 0.85, 1.7, 0.2, (2, 2), gewand="zier")
    h.platte("rosaputz", ("rect(480, 1500)", auf(reihe(0, 1.95, 4), 7.8)), 0.0, 0.03)
    h.gesims("band", -5.25, 5.25, 6.75, 0.5, 0.14); h.gesims("zier", -5.25, 5.25, 9.1, 0.35, 0.26); h.gesims("zier", -5.25, 5.25, 3.0, 0.28, 0.2)
    h.streifen("zier", (-5.05, 5.05), 3.0, 9.0, 0.36, 0.09)
    h.innen([(-5.1, 2.8), (5.1, 2.8), (5.1, 9), (1.8, 12), (-1.8, 12), (-5.1, 9)]); h.innenladen(-5.1, 5.1, 2.7)
    h.kasten(-4.8, 4.8, 3.2); h.kasten(-4.8, 4.8, 6.95); h.kasten(-2.2, 2.2, 9.8, 1.1)
    return h


def nr50():
    h = Haus(50, "roter Stufengiebel und dunkles Nachbarhaus")
    s, x = "rot", -3.7
    h.staffel(s, x, [(4.1, 11.4), (3.0, 13.8), (1.95, 16.2), (0.9, 18.6)], "rot")
    h.dach(x, 4.05, 10.5, 17.4, stoff=s, solar=True)
    h.laden(s, x - 3.7, x - 0.6, 3.0, 4, "holz"); h.laden(s, x + 0.6, x + 3.7, 3.0, 4, "holz")
    f = reihe(x, 1.55, 5)
    for z in (4.3, 7.4):
        h.nische(s, auf(f, z - 0.1), 1.2, 2.3, 0.5, 0.1)
        h.fenster(s, auf(f, z), 0.85, 1.9, 0.4, (2, 3), tiefe=0.25)
    for n, z in ((4, 10.4), (3, 12.3), (2, 14.4)):
        h.nische(s, auf(reihe(x, 1.55, n), z), 1.1, 1.7, 0.5, 0.12); h.fenster(s, auf(reihe(x, 1.55, n), z + 0.1), 0.6, 1.2, 0.3, (2, 2), tiefe=0.25)
    h.nische(s, [(x, 16.7)], 0.9, 1.5, 0.45, 0.14)
    h.gesims(s, x - 4.1, x + 4.1, 10.1, 0.35, 0.18); h.gesims(s, x - 4.1, x + 4.1, 3.8, 0.3, 0.18); h.gesims("zier", x - 4.1, x + 4.1, 7.05, 0.18, 0.1)
    d, y = "dunkel", 4.1
    h.staffel(d, y, [(3.7, 10.4), (2.5, 12.4), (1.2, 14.6)], "dunkel")
    h.dach(y, 3.65, 9.4, 13.4, stoff=d)
    h.laden(d, y - 3.3, y - 0.3, 3.0, 4); h.laden(d, y + 0.4, y + 3.3, 3.0, 4)
    # Erker mit weißem Gesims
    h.platte("rahmen", "rect(2600, 2400, center: [%d, 5500]) - repeat(rect(720, 1900), at: [[%d, 5550], [%d, 5550], [%d, 5550]])" % (y * 1000, y * 1000 - 830, y * 1000, y * 1000 + 830), -0.6, 0.08)
    h.platte("glas", "rect(2580, 2380, center: [%d, 5500])" % (y * 1000), -0.58, 0.012)
    for q in (-1.27, 1.27):
        h.platte("rahmen", "rect(80, 2400, center: [%d, 5500])" % ((y + q) * 1000), 0.0, 0.68)
    h.platte("holz", "rect(2800, 300, center: [%d, 4180])" % (y * 1000), 0.0, 0.8); h.platte("zier", "rect(2900, 260, center: [%d, 6820])" % (y * 1000), 0.0, 0.85)
    h.fenster(d, auf((y - 2.6, y + 2.6), 4.4), 0.95, 1.9, 0.15, (2, 3), bank="zier"); h.fenster(d, auf(reihe(y, 1.75, 4), 7.4), 0.95, 1.8, 0.15, (2, 3), bank="zier")
    h.nische(d, auf(reihe(y, 1.2, 3), 10.5), 0.7, 1.5, 0.35, 0.14)
    h.nische(d, [(y, 12.7)], 0.7, 1.5, 0.35, 0.14)
    h.gesims("zier", y - 3.7, y + 3.7, 9.75, 0.3, 0.18)
    h.innen([(-7.6, 3.6), (7.6, 3.6), (7.6, 9.8), (-1.5, 12), (-2.6, 15.8), (-4.8, 15.8), (-7.6, 11)]); h.innenladen(-7.6, 7.6)
    h.kasten(x - 3.9, x + 3.9, 4.15); h.kasten(x - 3.9, x + 3.9, 7.25); h.kasten(x - 2.8, x + 2.8, 10.4, 1.1); h.kasten(y - 3.4, y + 3.4, 7.3, 1.15)
    return h


def nr1():
    """Schwarzes Haus (IHK), Stufen und Erker aus LoD2: der Giebel hat dort sieben Stufen bis 24,4 m."""
    h = Haus(1, "Schwarzes Haus")
    s = "schwarz"
    st = [(5.8, 16.7), (4.2, 19.6), (2.5, 21.9), (0.8, 24.4)]
    h.staffel(s, 0, st, s)
    h.dach(0, 5.75, 11.8, 19.8, 20, stoff=s)
    h.laden(s, -0.95, 0.95, 3.3, 2, "gruen")
    for x in (-3.4, 3.4):                                      # zwei Erker neben dem Eingang, Dach bei 8,5 m
        f = poly([(x - 1.55, 0.6), (x + 1.55, 0.6), (x + 1.55, 7.9), (x - 1.55, 7.9)])
        loch = "repeat(rect(560, 1700), at: [%s])" % ", ".join("[%d, %d]" % ((x + d) * 1000, z * 1000) for d in (-0.95, 0, 0.95) for z in (2.4, 6.2))
        h.platte(s, "%s - %s" % (f, loch), -0.85, 0.15); h.platte("glas", f, -0.78, 0.012); h.platte("rahmen", loch.replace("560, 1700", "50, 1700"), -0.8, 0.05)
        for q in (-1.48, 1.48):
            h.platte(s, "rect(150, 7300, center: [%d, 4250])" % ((x + q) * 1000), 0.0, 0.95)
        h.platte("stein", "rect(3100, 700, center: [%d, 4250])" % (x * 1000), -0.99, 0.05)
        h.platte("kupfer", poly([(x - 1.7, 7.9), (x + 1.7, 7.9), (x + 1.2, 8.6), (x - 1.2, 8.6)]), 0.0, 1.15)
    h.fenster(s, auf((-0.62, 0.62), 5.2), 0.75, 2.0, 0.37, (2, 3), rahmen="rahmen")
    for z, n in ((9.0, 7), (12.4, 6), (16.9, 4), (19.8, 2)):
        a = reihe(0, 1.65, n)
        h.nische(s, auf(a, z - 0.15), 1.15, 2.35, 0.57, 0.12)
        h.fenster(s, auf(a, z), 0.72, 1.75, 0.36, (2, 3), tiefe=0.24)
    h.nische(s, [(0, 22.2)], 0.9, 1.6, 0.45, 0.14)
    for z, b in ((8.6, 5.8), (11.9, 5.8), (15.5, 5.8), (16.6, 4.2), (19.5, 2.5)):
        h.gesims(s, -b, b, z, 0.3, 0.16)
    h.platte("stein", (kreis(0, 0, 0.6), auf(reihe(0, 1.65, 7), 15.0)), 0.0, 0.08)
    for b, z0, z1 in ((5.6, 8.6, 16.5), (4.0, 16.7, 19.4), (2.3, 19.6, 21.7)):
        h.streifen(s, reihe(0, 1.65, int(b / 0.825) + (1 if int(b / 0.825) % 2 else 0)), z0, z1, 0.18, 0.12)
    h.innen([(-5.6, 3.6), (5.6, 3.6), (5.6, 16), (2.2, 21), (-2.2, 21), (-5.6, 16)]); h.innenladen(-1.4, 1.4)
    h.kasten(-5.0, 5.0, 8.85, 1.2); h.kasten(-4.2, 4.2, 12.3, 1.2)
    h.szene["abstand"] = 40
    return h


def schmuck(h, s, b, traufe, eg, stock, achsen, first=0.0, y_first=5.0):
    """Was ein Haus aus der Nähe echt macht: Ladenschild, Ausleger, Maueranker, Fallrohr, Zahnfries, Quader, Schornstein."""
    putz = s in ("weiss", "beige", "gelb", "rosaputz")
    h.platte("tafel", "rect(%d, 420, center: [0, %d])" % (min(2 * b - 1.0, 5.2) * 1000, (eg - 0.5) * 1000), 0.02, 0.11)
    h.platte("gold", ("rect(170, 170)", auf(reihe(0, 0.34, 7), eg - 0.5)), -0.08, 0.02)          # Schriftzug als Andeutung
    a = b - 0.45                                              # Ausleger mit Schild quer zur Wand
    h.platte("metall", "rect(35, 35, center: [%d, %d])" % (a * 1000, (eg + 0.95) * 1000), 0.0, 1.05)
    h.koerper.setdefault("tafel", []).append(("yz", kreis(-0.7, eg + 0.55, 0.62), a - 0.02, 0.04))
    h.koerper.setdefault("gold", []).append(("yz", "%s - %s" % (kreis(-0.7, eg + 0.55, 0.66), kreis(-0.7, eg + 0.55, 0.56)), a - 0.03, 0.06))
    h.platte("metall", "rect(90, %d, center: [%d, %d])" % (traufe * 1000, (-b + 0.12) * 1000, traufe * 500), 0.0, 0.12)
    z = traufe - 0.42
    h.platte("zier" if putz else s, ("rect(150, 170)", auf(reihe(0, 0.36, int((2 * b - 0.3) / 0.36)), z)), 0.02, 0.13)
    for z0, hoch, k in stock:
        if k > 1 and z0 + hoch < traufe:
            if not putz:                                       # schmiedeeiserne Maueranker zwischen den Fenstern
                h.platte("metall", ("rect(55, 520)", auf(reihe(0, achsen, k + 1)[1:-1], z0 + hoch * 0.55)), 0.0, 0.05)
            h.platte("zier" if putz else s, "rect(%d, 110, center: [0, %d])" % (2 * b * 1000, (z0 - 0.42) * 1000), 0.02, 0.10)
    if putz:
        for x in (-b + 0.24, b - 0.24):                        # Eckquader, abwechselnd breit und schmal
            n = int((traufe - eg - 0.5) / 0.42)
            h.platte("zier", ("rect(480, 370)", [(x, eg + 0.25 + 0.42 * i) for i in range(0, n, 2)]), 0.02, 0.07)
            h.platte("zier", ("rect(300, 370)", [(x + (0.09 if x > 0 else -0.09), eg + 0.25 + 0.42 * i) for i in range(1, n, 2)]), 0.02, 0.07)
    if first:
        x = 0.5 * b
        h.koerper.setdefault("braun", []).append(("xy", "rect(800, 600, center: [%d, %d])" % (x * 1000, y_first * 1000), first - 3.2, 4.1))
        h.koerper["braun"].append(("xy", "rect(960, 760, center: [%d, %d])" % (x * 1000, y_first * 1000), first + 0.7, 0.14))


def giebelhaus(nr, titel, s, b, traufe, first, giebel, stock, achsen, w=0.95, gewand=None, bank=None, eg=3.6, tiefe=13, solar=False, kappe=None, haube=None, zier="zier"):
    """Einfaches Giebelhaus für die hinteren Bauten: giebel = Stufenliste oder Kontur, stock = [(z, Höhe, Zahl der Fenster)]."""
    h = Haus(nr, titel)
    if giebel[0] == "staffel":
        h.staffel(s, 0, giebel[1], kappe or s)
        for (b0, z0), (b1, z1) in zip(giebel[1], giebel[1][1:]):
            n = max(1, round(2 * b1 / 1.05))
            h.nische(s, auf(reihe(0, 1.05, n), z0 + 0.25), 0.62, z1 - z0 - 0.7, 0.31, 0.14)
    else:
        h.giebel(s, 0, b, traufe, giebel[1], kappe, breite=0.26)
    h.dach(0, b - 0.05, traufe - 0.2, first, tiefe, stoff=s, solar=solar)
    n = max(2, round(2 * b / 3.2))
    for x in reihe(0, (2 * b - 0.5) / n, n):
        h.laden(s, x - (2 * b - 0.5) / n / 2 + 0.25, x + (2 * b - 0.5) / n / 2 - 0.25, eg - 0.8, 3)
    for z, hoch, k in stock:
        h.fenster(s, auf(reihe(0, achsen, k), z), w, hoch, 0.15, (2, 3) if hoch > 1.6 else (2, 2), gewand=gewand, bank=bank)
        halb = achsen * k / 2 - 0.05
        h.kasten(-halb, halb, z - 0.1, 1.15)
    h.gesims(zier, -b, b, eg, 0.28, 0.18); h.gesims(zier, -b, b, traufe - 0.05, 0.3, 0.2)
    schmuck(h, s, b, traufe, eg, stock, achsen, first, 6.0)
    oben = giebel[1][-1][1] - 1.5
    h.innen([(-b + 0.15, eg), (b - 0.15, eg), (b - 0.15, traufe), (0.3, oben), (-0.3, oben), (-b + 0.15, traufe)]); h.innenladen(-b + 0.15, b - 0.15, eg - 0.1)
    return h


def traufhaus(nr, titel, s, b, traufe, first, stock, achsen, w=1.1, eg=3.7, gewand="zier", tiefe=11.0, solar=False, gauben=0):
    h = Haus(nr, titel)
    h.wand(s, [(-b, 0), (b, 0), (b, traufe), (-b, traufe)])
    h.querdach(-b, b, traufe, first, tiefe, stoff=s, solar=solar)
    n = max(2, round(2 * b / 3.4))
    for x in reihe(0, (2 * b - 0.5) / n, n):
        h.laden(s, x - (2 * b - 0.5) / n / 2 + 0.3, x + (2 * b - 0.5) / n / 2 - 0.3, eg - 0.8, 3)
    for z, hoch, k in stock:
        h.fenster(s, auf(reihe(0, achsen, k), z), w, hoch, 0, (2, 3) if hoch > 1.6 else (2, 2), gewand=gewand)
        h.kasten(-achsen * k / 2, achsen * k / 2, z - 0.1, 1.15)
    h.gesims("zier", -b, b, eg, 0.28, 0.18); h.gesims("zier", -b, b, traufe + 0.05, 0.4, 0.3)
    schmuck(h, s, b, traufe, eg, stock, achsen, first, 0.45 + tiefe / 2)
    steig = (first - traufe) / (0.45 + tiefe / 2 + 0.3)
    for x in reihe(0, 2 * b / max(gauben, 1), gauben):         # Schleppgauben
        y = 1.6; z = traufe + steig * (y + 0.3)
        h.platte("rahmen", "rect(1300, 950, center: [%d, %d]) - repeat(rect(500, 720), at: [[%d, %d], [%d, %d]])" % (x * 1000, z * 1000 + 475, x * 1000 - 290, z * 1000 + 480, x * 1000 + 290, z * 1000 + 480), y, 0.1)
        h.platte("glas", "rect(1280, 930, center: [%d, %d])" % (x * 1000, z * 1000 + 475), y + 0.03, 0.012)
        h.koerper.setdefault("dach", []).append(("yz", poly([(y - 0.2, z + 0.92), (y - 0.2, z + 1.05), (y + 2.6, z + 1.75), (y + 2.6, z + 1.6)]), x - 0.8, 1.6))
        h.koerper.setdefault(s, []).append(("yz", poly([(y, z), (y, z + 0.95), (y + 2.5, z + 1.6), (y + 2.5, z + 1.2)]), x - 0.68, 0.06)); h.koerper[s].append(("yz", poly([(y, z), (y, z + 0.95), (y + 2.5, z + 1.6), (y + 2.5, z + 1.2)]), x + 0.62, 0.06))
        h.kasten(x - 0.6, x + 0.6, z, 0.9)
    h.innen([(-b + 0.15, eg), (b - 0.15, eg), (b - 0.15, traufe - 0.1), (-b + 0.15, traufe - 0.1)]); h.innenladen(-b + 0.15, b - 0.15, eg - 0.1)
    return h


def schweif(b, z, spitze, m=0.42):
    """Kontur eines geschweiften Giebels: hohle Kurve bis m*b, darüber ein Rundbogen."""
    u, zm = b * m, z + (spitze - z) * 0.72
    return [(b, z), (b * 0.92, z)] + bogen((b * 0.92, z), (u, zm), (b * 0.55, z + (zm - z) * 0.42)) + bogen((u, zm), (0, spitze), (u * 0.75, zm + (spitze - zm) * 0.68))


def nr17(): return giebelhaus(17, "weißes Giebelhaus", "weiss", 3.2, 8.9, 14.2, ("spitz", [(3.2, 9.2), (0.7, 14.4), (0.7, 14.9)]), [(4.2, 1.9, 3), (6.7, 1.6, 3), (9.6, 1.4, 2)], 1.7, gewand="zier", kappe="zier")
def nr18(): return traufhaus(18, "breites Traufenhaus", "beige", 8.9, 9.6, 14.2, [(4.3, 2.1, 8), (7.1, 1.8, 8)], 2.1, solar=True, gauben=4)


def nr19():
    h = giebelhaus(19, "Backsteinhaus von 1894", "rot", 4.15, 12.0, 15.6, ("staffel", [(4.15, 12.6), (2.6, 14.8), (1.2, 16.9)]), [(4.3, 2.1, 4), (7.0, 2.0, 4), (9.7, 1.7, 4)], 1.8, gewand="stein", kappe="stein", zier="stein")
    return h


def nr20(): return giebelhaus(20, "schmaler Schweifgiebel", "weiss", 2.55, 8.0, 12.6, ("schweif", schweif(2.55, 8.4, 13.7)), [(4.1, 1.8, 2), (6.2, 1.4, 2), (9.0, 1.3, 1)], 1.9, gewand="zier", kappe="zier")
def nr21(): return giebelhaus(21, "schmaler Schweifgiebel", "rosaputz", 2.3, 11.2, 14.4, ("schweif", schweif(2.3, 11.4, 16.0)), [(4.1, 1.9, 2), (6.6, 1.8, 2), (9.0, 1.5, 2)], 1.6, gewand="zier", kappe="zier")
def nr22(): return giebelhaus(22, "hoher Schweifgiebel", "dunkel", 4.8, 11.8, 16.4, ("schweif", schweif(4.8, 12.4, 18.0)), [(4.2, 2.0, 5), (6.9, 1.9, 5), (9.4, 1.7, 5), (12.8, 1.5, 2)], 1.75, bank="zier", kappe="zier", solar=True)
def nr23():
    """Haus von 1881 mit flachem Giebel; in LoD2 steckt es mit Nr. 22 in einem Gebäude."""
    h = giebelhaus(23, "Putzhaus von 1881", "gelb", 3.05, 14.2, 16.5, ("spitz", [(3.05, 14.4), (0.0, 16.9)]), [(4.3, 2.1, 3), (7.4, 2.0, 3), (10.4, 1.8, 3)], 1.8, w=1.0, gewand="zier", bank="zier", kappe="zier")
    h.szene["teil_von"] = 22
    return h


def nr24(): return traufhaus(24, "helles Traufenhaus", "weiss", 2.95, 10.9, 12.9, [(4.3, 2.0, 3), (7.4, 1.8, 3)], 1.75, w=0.95, tiefe=5.0)
def nr26(): return giebelhaus(26, "helles Giebelhaus", "gelb", 5.25, 7.4, 14.2, ("spitz", [(5.25, 7.6), (0.9, 14.6), (0.9, 15.1)]), [(4.2, 1.9, 5), (7.9, 1.6, 3), (10.7, 1.3, 1)], 1.9, gewand="zier", kappe="zier")


def nr27():
    """Zum Sandkrug: gelber Schweifgiebel, drei Achsen, nach der Vorlage berankt."""
    h = giebelhaus(27, "Zum Sandkrug", "gelb", 3.9, 8.4, 13.4, ("schweif", schweif(3.9, 8.6, 14.5, 0.34)), [(4.7, 2.0, 3), (8.8, 1.2, 3), (11.4, 1.2, 1)], 2.1, w=1.05, gewand="zier", kappe="zier", eg=4.2)
    h.szene["gruenwand"] = [[-3.7, 3.7, 0.4, 13.6]]
    return h


def nr28(): return giebelhaus(28, "weißes Spitzgiebelhaus", "weiss", 2.3, 8.8, 12.0, ("spitz", [(2.3, 9.0), (0.0, 12.9)]), [(4.0, 1.7, 2), (6.7, 1.5, 2), (9.4, 1.0, 1)], 1.75, gewand="zier", kappe="zier")


def nr29():
    h = traufhaus(29, "Traufenhaus mit begrünter Wand", "beige", 4.2, 9.6, 16.4, [(4.1, 1.9, 3), (7.0, 1.7, 3)], 2.5, tiefe=8.0)
    h.szene["gruenwand"] = [[-4.1, 4.1, 0.4, 9.2]]
    return h


def nr30():
    """Fachwerkhaus nach Foto und Vorlage: unten Backstein mit breiten weißen Fenstern, darüber ein vorkragendes
    Fachwerkgeschoss mit durchlaufendem Fensterband über einem Kranz aus Fußstreben, im Dach drei Schleppgauben."""
    h = traufhaus(30, "Fachwerkhaus", "ziegel", 4.8, 8.8, 14.2, [(4.0, 1.45, 3)], 3.0, w=2.1, eg=3.3, gewand=None, tiefe=8.0, gauben=3)
    y = -0.28                                                  # Vorderkante des vorkragenden Geschosses
    h.platte("rot", "rect(9600, 2750, center: [0, 7375])", 0.02, 0.30)
    h.platte("balken", ["rect(9640, 230, center: [0, 6060])", "rect(9640, 150, center: [0, 7150])", "rect(9640, 190, center: [0, 8680])"], y, 0.10)
    h.platte("balken", ("rect(150, 180)", auf(reihe(0, 1.066, 10), 5.86)), 0.02, 0.46)            # Balkenköpfe
    feld = reihe(0, 1.066, 9)
    h.platte("balken", ("rect(170, 2600)", auf(reihe(0, 1.066, 10), 7.4)), y, 0.09)
    for x in feld:
        for q in (-1, 1):
            h.platte("balken", "stroke([[%d, 6150], [%d, 7100]], width: 130)" % ((x + q * 0.42) * 1000, (x + q * 0.06) * 1000), y, 0.08)
    h.platte("rahmen", ("(rect(880, 1330) - repeat(rect(350, 560), at: [[-205, 315], [205, 315], [-205, -315], [205, -315]]))", auf(feld, 7.9)), y, 0.06)
    h.platte("glas", ("rect(860, 1310)", auf(feld, 7.9)), y - 0.005, 0.012)
    h.szene["kaesten"] = [k for k in h.szene["kaesten"] if k[2] > 9] + [[-4.6, 4.6, 3.95, 1.0], [-4.6, 4.6, 7.2, 1.0]]
    h.szene["vorn"] = {"7.2": 0.3}
    return h


def nr44(): return giebelhaus(44, "Stufengiebel", "braun", 4.95, 9.3, 15.4, ("staffel", [(4.95, 10.6), (3.4, 13.0), (2.0, 15.4), (0.85, 17.4)]), [(4.2, 1.9, 5), (6.9, 1.7, 5)], 1.75, bank="zier", solar=True)
def nr45(): return giebelhaus(45, "heller Schweifgiebel", "weiss", 3.25, 9.6, 14.6, ("schweif", schweif(3.25, 9.9, 16.4)), [(4.2, 1.9, 3), (7.0, 1.7, 3), (10.2, 1.5, 2)], 1.8, gewand="zier", kappe="kupfer")
def nr46(): return giebelhaus(46, "Stufengiebel", "rot", 4.3, 7.7, 13.6, ("staffel", [(4.3, 9.0), (3.0, 11.3), (1.8, 13.4), (0.8, 15.4)]), [(4.2, 1.9, 4), (6.6, 1.4, 4)], 1.8, bank="zier", solar=True)
def nr47(): return traufhaus(47, "Traufenhaus", "rosaputz", 3.85, 8.9, 15.6, [(4.2, 1.9, 4), (6.8, 1.5, 4)], 1.8, tiefe=9.0, gauben=2)
def nr48(): return giebelhaus(48, "Nachkriegsbau mit Spitzgiebel", "braun", 8.45, 12.5, 18.9, ("spitz", [(8.45, 12.7), (0.5, 19.6)]), [(4.3, 1.8, 7), (7.1, 1.8, 7), (9.8, 1.7, 7), (13.2, 1.4, 4), (16.0, 1.0, 1)], 2.2, w=1.2, bank="zier", kappe="braun", solar=True)


def nr49():
    """Breites Backsteinhaus, Traufe zur Straße wie in LoD2 (15,3 m): gekuppelte Rundbogenfenster, Erker mit weißem Dach."""
    h = Haus(49, "Geschäftshaus von 1901")
    s, b, t = "braun", 8.85, 15.3
    h.wand(s, [(-b, 0), (b, 0), (b, t), (-b, t)])
    h.querdach(-b, b, t, 21.6, 12.0, stoff=s, solar=True)
    for x in (-6.6, -3.0, 6.5):
        h.laden(s, x - 1.5, x + 1.5, 3.1, 4, "holz")
    h.laden(s, 0.6, 3.2, 3.1, 3, "holz")
    paare = [x + d for x in (-7.3, -4.9, -2.5, 6.1, 7.9) for d in (-0.42, 0.42)]
    for z in (4.5, 7.7, 10.9):
        h.fenster(s, auf(paare, z), 0.66, 1.95, 0.33, (2, 3), bank="stein")
        h.nische(s, auf([x for x in (-7.3, -4.9, -2.5, 6.1, 7.9)], z + 2.25), 1.5, 0.35, 0.0, 0.08, "zier")
        h.gesims(s, -b, b, z - 0.35, 0.22, 0.14)
        h.platte("metall", ("rect(55, 560)", auf((-6.1, -3.7), z + 1.1)), 0.0, 0.05)
    h.gesims("stein", -b, b, 3.95, 0.32, 0.22)
    h.nische(s, auf(reihe(0, 0.92, 19), 13.55), 0.58, 1.15, 0.29, 0.14, "zier")
    h.gesims(s, -b, b, t + 0.05, 0.5, 0.34); h.platte(s, ("rect(170, 200)", auf(reihe(0, 0.42, 41), 14.72)), 0.02, 0.18)
    h.streifen(s, (-8.6, -1.2, 4.9, 8.6), 3.95, 14.6, 0.42, 0.14)
    x, z0, z1 = 1.9, 4.2, 12.6                                  # dreigeschossiger Erker
    loch = "repeat(%s, at: [%s])" % (oeffnung(0.72, 1.95, 0.3), ", ".join("[%d, %d]" % ((x + d) * 1000, z * 1000) for d in (-0.95, 0, 0.95) for z in (4.7, 7.6, 10.3)))
    h.platte(s, "rect(3300, %d, center: [%d, %d]) - %s" % ((z1 - z0) * 1000, x * 1000, (z0 + z1) * 500, loch), -0.85, 0.2)
    h.platte("rahmen", ("rect(60, 1900, center: [0, 950]) + rect(700, 60, center: [0, 1250])", [(x + d, z) for d in (-0.95, 0, 0.95) for z in (4.7, 7.6, 10.3)]), -0.86, 0.06)
    h.platte("glas", "rect(3000, %d, center: [%d, %d])" % ((z1 - z0 - 0.2) * 1000, x * 1000, (z0 + z1) * 500), -0.83, 0.012)
    for q in (-1.55, 1.55):
        h.platte(s, "rect(200, %d, center: [%d, %d])" % ((z1 - z0) * 1000, (x + q) * 1000, (z0 + z1) * 500), 0.0, 0.95)
    for z in (4.2, 7.1, 9.9):
        h.platte("stein", "rect(3420, 260, center: [%d, %d])" % (x * 1000, z * 1000), 0.0, 1.13)
    h.platte("zier", "rect(3700, 260, center: [%d, 12700])" % (x * 1000), 0.0, 1.3); h.platte("zier", poly([(x - 1.75, 12.8), (x + 1.75, 12.8), (x + 1.2, 13.4), (x - 1.2, 13.4)]), 0.0, 1.15)
    h.platte(s, poly([(x - 1.6, 4.1), (x + 1.6, 4.1), (x + 0.9, 3.5), (x - 0.9, 3.5)]), 0.0, 0.7)
    h.innen([(-b + 0.2, 3.9), (b - 0.2, 3.9), (b - 0.2, t - 0.2), (-b + 0.2, t - 0.2)]); h.innenladen(-b + 0.2, b - 0.2)
    for z in (4.4, 7.6, 10.8):
        h.kasten(-8.5, -1.5, z, 1.2); h.kasten(5.2, 8.6, z, 1.2)
    for z in (4.6, 7.5, 10.2):
        h.kasten(x - 1.5, x + 1.5, z, 1.0)
        h.szene.setdefault("vorn", {})["%g" % z] = 1.05
    h.platte("tafel", "rect(6400, 460, center: [-4800, 3480])", 0.02, 0.11); h.platte("gold", ("rect(200, 200)", auf(reihe(-4.8, 0.42, 9), 3.48)), -0.08, 0.02)
    return h


def nr31(): return giebelhaus(31, "helles Eckhaus", "beige", 5.35, 11.1, 14.4, ("spitz", [(5.35, 11.4), (0.6, 14.9)]), [(4.3, 2.0, 4), (7.7, 1.8, 4)], 2.3, w=1.1, gewand="zier", kappe="zier", tiefe=9)
def nr32(): return traufhaus(32, "Backsteinhaus mit Gauben", "rot", 5.05, 11.7, 17.4, [(4.3, 2.0, 4), (7.6, 1.8, 4)], 2.3, tiefe=9.0, gewand="stein", gauben=2)
def nr33(): return traufhaus(33, "weißes Traufenhaus", "weiss", 4.45, 9.3, 14.0, [(4.2, 1.9, 4), (6.8, 1.4, 4)], 2.0, w=1.0, tiefe=8.0)
def nr38(): return traufhaus(38, "Traufenhaus", "gelb", 6.6, 8.4, 13.0, [(4.2, 1.8, 6), (6.5, 1.2, 6)], 2.05, w=1.05, tiefe=8.0, gauben=3)
def nr40(): return traufhaus(40, "schmales Haus", "rosaputz", 2.8, 9.3, 12.6, [(4.2, 1.8, 3), (6.7, 1.5, 3)], 1.7, w=0.95, tiefe=5.0)
def nr41(): return giebelhaus(41, "kleiner Stufengiebel", "ziegel", 3.3, 8.1, 12.0, ("staffel", [(3.3, 8.7), (2.1, 10.5), (0.9, 12.7)]), [(4.1, 1.8, 3), (6.4, 1.2, 3)], 1.9, bank="zier", tiefe=8)
def nr42(): return giebelhaus(42, "weißer Schweifgiebel", "weiss", 4.75, 6.9, 13.0, ("schweif", schweif(4.75, 7.2, 14.4)), [(4.1, 1.8, 4), (8.0, 1.5, 3), (10.8, 1.0, 1)], 2.0, gewand="zier", kappe="zier", tiefe=8)
def nr43(): return traufhaus(43, "Backsteinhaus", "braun", 4.7, 10.8, 17.0, [(4.3, 2.0, 4), (7.5, 1.9, 4)], 2.2, tiefe=9.0, gewand="stein", gauben=2)
def nr25(): return giebelhaus(25, "Stufengiebel an der Kirche", "ziegel", 4.7, 10.8, 16.0, ("staffel", [(4.7, 12.0), (3.1, 14.4), (1.4, 17.2)]), [(4.3, 2.0, 4), (7.4, 1.8, 4)], 2.1, bank="zier", tiefe=10)


def nr5():
    h = traufhaus(5, "Nachkriegsbau", "ziegel", 7.75, 13.8, 17.6, [(4.4, 1.8, 6), (7.4, 1.8, 6), (10.4, 1.8, 6)], 2.4, w=1.5, tiefe=14.0, gewand=None, solar=True)
    h.szene["abstand"] = 30
    return h


def nr101():
    """Grapengießerstraße 1, das Backsteinhaus am linken Bildrand der Vorlage: steiler Giebel mit Schultern."""
    h = giebelhaus(101, "Backsteingiebel am Platzeingang", "ziegel", 3.9, 6.9, 15.0, ("spitz", [(3.9, 7.3), (3.6, 7.3), (0.0, 15.4)]), [(3.7, 1.9, 3), (6.4, 1.6, 2), (9.6, 1.4, 1)], 2.2, w=1.5, bank="zier", eg=3.2, kappe="dunkel", zier="ziegel")
    h.szene["adresse"] = "Grapengießerstraße 1"
    return h


BREITE.update({1: 11.6, 5: 15.5, 17: 6.4, 18: 17.8, 19: 8.3, 20: 5.1, 21: 4.6, 22: 9.6, 23: 6.1, 24: 5.9, 26: 10.5, 27: 7.8, 28: 4.6, 29: 8.4, 30: 9.6,
               25: 9.4, 31: 10.7, 32: 10.1, 33: 8.9, 38: 13.2, 40: 5.6, 41: 6.6, 42: 9.5, 43: 9.4, 44: 9.9, 45: 6.5, 46: 8.6, 47: 7.7, 48: 16.9, 49: 17.7, 101: 7.8})
BAU = {nr: globals()["nr%d" % nr] for nr in BREITE}


def spitz(w, z0, z1):
    """Spitzbogenöffnung als Punkte, Mitte bei x = 0."""
    r, zk = w, z1 - w * 0.866
    p = [(-w / 2, z0), (w / 2, z0)]
    p += [(-w / 2 + r * math.cos(a * math.pi / 180), zk + r * math.sin(a * math.pi / 180)) for a in range(0, 61, 10)]
    return p + [(w / 2 - r * math.cos(a * math.pi / 180), zk + r * math.sin(a * math.pi / 180)) for a in range(50, -1, -10)]


def nr200():
    """St. Johannis: eine Turmseite mit Schallöffnungen, weißem Fries und Giebel mit Rosette und Uhr, nach der Vorlage.
    Schaft und Traufe aus LoD2 (44,9 m), Giebelspitze 63,5 m. Blender stellt sie an alle vier Seiten."""
    h = Haus(200, "St. Johannis, Turmseite")
    s, b, t, g = "ziegel", 8.0, 44.9, 63.5
    h.wand(s, [(-b, 0), (b, 0), (b, t), (0, g + 0.4), (-b, t)], 0.4)
    versetzt = lambda P, x: [(u + x, z) for u, z in P]
    for xs, w, z0, z1 in (((-5.2, -1.75, 1.75, 5.2), 1.05, t - 7.6, t - 3.5), ((-4.3, -1.75, 1.75, 4.3), 1.2, t - 14.4, t - 10.6)):
        for x in xs:
            o = versetzt(spitz(w, z0, z1), x)
            h.schnitt(s, poly(o))
            h.platte("zier" if z0 > t - 9 else "rot", "%s - %s" % (poly(versetzt(spitz(w + 0.44, z0 - 0.2, z1 + 0.25), x)), poly(o)), 0.0, 0.05)
            h.platte("holz", ("rect(%d, 90)" % (w * 1000), [(x, z0 + 0.25 + 0.34 * i) for i in range(int((z1 - z0) / 0.34))]), 0.3, 0.12)
            h.platte("tafel", poly(o), 0.46, 0.03)
    # Fries unter der Traufe: weißes Band mit Zickzack
    z = t - 2.5
    h.platte("zier", "rect(14900, 1250, center: [0, %d])" % ((z + 0.62) * 1000), 0.0, 0.04)
    h.platte(s, [linie([(-7.45 + 0.62 * i, z + (0.12 if i % 2 else 1.13)) for i in range(25)], 0.13)], 0.0, 0.10)
    for q in (z - 0.12, z + 1.37, t + 0.15):
        h.platte(s, "rect(16000, 240, center: [0, %d])" % (q * 1000), 0.02, 0.17)
    for q in (t - 9.0, t - 16.0, 22.0, 11.0):
        h.gesims(s, -b, b, q, 0.35, 0.2)
    h.platte(s, ("rect(200, 260)", auf(reihe(0, 0.5, 31), t - 2.95)), 0.02, 0.12)
    # große Rosette mit 16 Blättern um die Uhr
    c, R = t + 5.75, 4.05
    h.schnitt(s, kreis(0, c, 2 * R), 0.2); h.platte("zier", kreis(0, c, 2 * R), 0.2, 0.02)
    dreh = lambda P, a, cz: [(u * math.cos(a) - v * math.sin(a), cz + u * math.sin(a) + v * math.cos(a)) for u, v in P]
    def blatt(ri, ra, bi, ba):
        """Schmal an der Uhr, außen breit und rund."""
        rund = [(ba * math.cos(k * math.pi / 10), ra - ba + ba * math.sin(k * math.pi / 10)) for k in range(11)]
        return [(-bi, ri), (bi, ri)] + rund
    for k in range(16):
        a = 2 * math.pi * k / 16
        h.platte(s, "%s - %s" % (poly(dreh(blatt(1.95, 4.0, 0.42, 0.76), a, c)), poly(dreh(blatt(2.1, 3.84, 0.27, 0.60), a, c))), 0.2, 0.15)
    h.platte(s, "%s - %s" % (kreis(0, c, 2 * R + 0.55), kreis(0, c, 2 * R - 0.1)), 0.0, 0.12)
    h.platte("tafel", kreis(0, c, 3.9), 0.2, 0.2); h.platte("gold", "%s - %s" % (kreis(0, c, 3.95), kreis(0, c, 3.7)), 0.02, 0.08)
    h.platte("gold", "%s - %s" % (kreis(0, c, 2.2), kreis(0, c, 2.08)), 0.0, 0.03)
    for k in range(12):
        a = 2 * math.pi * k / 12
        w = 0.17 if k % 3 == 0 else 0.10
        h.platte("gold", poly(dreh([(-w, 1.2), (w, 1.2), (w, 1.75), (-w, 1.75)], a, c)), 0.0, 0.03)
    for a, l, w in ((-1.72, 1.65, 0.09), (-1.62, 1.05, 0.14)):  # Viertel nach drei wie auf dem Bild
        h.platte("gold", poly(dreh([(-w, -0.35), (w, -0.35), (w * 0.4, l), (-w * 0.4, l)], a, c)), -0.03, 0.03)
    # kleine Rosette, Dreiblätter in den Zwickeln
    c2 = t + 12.35
    h.schnitt(s, kreis(0, c2, 2.7), 0.2); h.platte("zier", kreis(0, c2, 2.7), 0.2, 0.02)
    h.platte(s, kreis(0, c2, 2.72) + "".join(" - " + kreis(0.68 * math.sin(2 * math.pi * k / 5), c2 + 0.68 * math.cos(2 * math.pi * k / 5), 1.08) for k in range(5)), 0.2, 0.14)
    h.platte("gold", kreis(0, c2, 0.4), 0.1, 0.1); h.platte(s, "%s - %s" % (kreis(0, c2, 3.1), kreis(0, c2, 2.65)), 0.0, 0.1)
    for x, z, d in ((0, t + 15.15, 0.5), (-1.95, t + 10.55, 0.5), (1.95, t + 10.55, 0.5), (-4.75, t + 1.75, 0.95), (4.75, t + 1.75, 0.95), (-3.55, t + 1.05, 0.5), (3.55, t + 1.05, 0.5), (-5.95, t + 0.95, 0.5), (5.95, t + 0.95, 0.5)):
        drei = " + ".join(kreis(x + 0.5 * d * math.sin(2 * math.pi * k / 3), z + 0.5 * d * math.cos(2 * math.pi * k / 3), d) for k in range(3))
        h.schnitt(s, drei, 0.14); h.platte("zier", drei, 0.14, 0.02)
    # Kupferkante des Helms und die Stangen an den Ecken
    for q in (-1, 1):
        h.platte("kupfer", linie([(q * (b + 0.15), t), (0, g + 0.65)], 0.42), 0.6, 0.78)
        h.platte("metall", "rect(110, 19000, center: [%d, %d])" % (q * 7900, (t + 9.0) * 1000), 0.2, 0.11); h.platte("metall", kreis(q * 7.9, t + 18.6, 0.45), 0.25, 0.2)
    return h


BREITE[200] = 16.0
BAU[200] = nr200
for _nr in (25, 31, 32, 33, 38, 40, 41, 42, 43):              # stehen etwas weiter von der Fahrlinie weg
    BAU[_nr] = (lambda f: lambda: (lambda h: (h.szene.update(abstand=60), h)[1])(f()))(BAU[_nr])
