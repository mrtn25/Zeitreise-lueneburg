"""Himmel für 2035: kräftiges Blau mit Haufenwolken, selbst gerechnet (keine fremden Bilder).

Die Wolken sind ein Volumen aus Rauschen zwischen 1000 und 1850 m Höhe, das von der Platzmitte aus Strahl für
Strahl abgetastet und von der Sonne beleuchtet wird. Das Ergebnis ist ein 360°-Bild ohne Sonnenscheibe, die Sonne
selbst setzt build_scene.py als Licht (SONNE_EL, SONNE_U sagen, wo sie im Bild steht).

Neu rechnen (braucht numpy, numba und bpy, 4096 px etwa drei Minuten):
  python3 himmel_2035.py 4096 ../../stadtmodell/2035/himmel/himmel_2035.exr
"""
import math
import sys

SONNE_EL = 45.0    # Grad über dem Horizont
SONNE_U = 0.750    # Lage im Bild von links (0 bis 1)
UNTEN, OBEN = 1000.0, 1850.0
SAAT = 23


def rechnen(breite):
    import numba as nb
    import numpy as np

    rng = np.random.default_rng(SAAT)
    G = 96

    def worley(zellen):
        """Kachelbares Zellrauschen, 1 in der Mitte einer Zelle: gibt die runden Köpfe der Haufenwolken."""
        p = rng.random((zellen, zellen, zellen, 3)).astype(np.float32)

        @nb.njit(parallel=True, fastmath=True)
        def f(p):
            z = p.shape[0]
            aus = np.empty((G, G, G), np.float32)
            for i in nb.prange(G):
                for j in range(G):
                    for k in range(G):
                        x, y, w = i * z / G, j * z / G, k * z / G
                        a, b, c = int(x), int(y), int(w)
                        best = 9.0
                        for da in (-1, 0, 1):
                            for db in (-1, 0, 1):
                                for dc in (-1, 0, 1):
                                    q = p[(a + da) % z, (b + db) % z, (c + dc) % z]
                                    d = (a + da + q[0] - x) ** 2 + (b + db + q[1] - y) ** 2 + (c + dc + q[2] - w) ** 2
                                    best = min(best, d)
                        aus[i, j, k] = 1.0 - min(1.0, math.sqrt(best))
            return aus
        return f(p)

    zell = (0.55 * worley(4) + 0.29 * worley(9) + 0.16 * worley(18)).astype(np.float32)
    zell = (zell - zell.min()) / (zell.max() - zell.min())

    # Wo Wolken stehen: weiches Rauschen in der Fläche, kachelbar, aus zufälligen Wellen
    F = 1024
    fr = np.fft.fftfreq(F) * F
    r = np.hypot(*np.meshgrid(fr, fr))
    spek = np.where((r > 9) & (r < 60), 1.0 / np.maximum(r, 1) ** 1.6, 0)
    flaeche = np.fft.ifft2(spek * np.exp(2j * math.pi * rng.random((F, F)))).real
    rang = flaeche.ravel().argsort().argsort().reshape(F, F) / F ** 2
    flaeche = rang.astype(np.float32)

    el = math.radians(SONNE_EL)
    # Bildspalte u gehört zur Richtung atan2(y, x) = (0.5 - u) * 2 pi, wie in Blender
    w = 2 * math.pi * (0.5 - SONNE_U)
    S = (math.cos(el) * math.cos(w), math.cos(el) * math.sin(w), math.sin(el))

    @nb.njit(fastmath=True)
    def tri(t, x, y, z):
        n = t.shape[0]
        a, b, c = math.floor(x), math.floor(y), math.floor(z)
        u, v, w = x - a, y - b, z - c
        a, b, c = int(a) % n, int(b) % n, int(c) % n
        d, e, f = (a + 1) % n, (b + 1) % n, (c + 1) % n
        return ((t[a, b, c] * (1 - u) + t[d, b, c] * u) * (1 - v) + (t[a, e, c] * (1 - u) + t[d, e, c] * u) * v) * (1 - w) \
            + ((t[a, b, f] * (1 - u) + t[d, b, f] * u) * (1 - v) + (t[a, e, f] * (1 - u) + t[d, e, f] * u) * v) * w

    @nb.njit(fastmath=True)
    def bi(t, x, y):
        n = t.shape[0]
        a, b = math.floor(x), math.floor(y)
        u, v = x - a, y - b
        a, b = int(a) % n, int(b) % n
        c, d = (a + 1) % n, (b + 1) % n
        return (t[a, b] * (1 - u) + t[c, b] * u) * (1 - v) + (t[a, d] * (1 - u) + t[c, d] * u) * v

    @nb.njit(fastmath=True)
    def dichte(x, y, z, fein):
        h = (z - UNTEN) / (OBEN - UNTEN)
        if h <= 0 or h >= 1:
            return 0.0
        # die Lage mit der Höhe leicht verwirbeln, sonst stehen die Wolken wie Säulen da
        q1 = tri(zell, x / 34.0, y / 34.0, z / 34.0) - 0.5
        q2 = tri(zell, x / 34.0 + 40, y / 34.0 + 17, z / 34.0 + 63) - 0.5
        ab = 0.70 + 0.12 * min(1.0, math.sqrt(x * x + y * y) / 8000.0)   # nur die oberen 30 % werden Wolke, fern weniger
        wo = (bi(flaeche, (x + 420 * q1) / 14.0, (y + 420 * q2) / 14.0) - ab) / 0.30
        if wo <= 0:
            return 0.0
        # flacher Boden, runde Kuppe: in der Mitte einer Wolke am höchsten
        d = min(1.0, h / 0.06) * (1.25 * wo ** 0.6 - 1.15 * h ** 1.3)
        if d <= 0:
            return 0.0
        d = min(d, 1.0)
        k = 1 - tri(zell, x / 13.0, y / 13.0, z / 13.0)
        if fein:
            k = 0.60 * k + 0.27 * (1 - tri(zell, x / 4.3, y / 4.3, z / 4.3)) + 0.13 * (1 - tri(zell, x / 1.3, y / 1.3, z / 1.3))
        return max(0.0, d - 1.12 * k) * 5.0

    @nb.njit(parallel=True, fastmath=True)
    def bild(B):
        H = B // 2
        aus = np.zeros((H, B, 3), np.float32)
        for j in nb.prange(H):
            hoehe = (0.5 - (j + 0.5) / H) * math.pi                   # Zeile 0 ist oben
            ch, sh = math.cos(hoehe), math.sin(hoehe)
            for i in range(B):
                a = 2 * math.pi * (0.5 - (i + 0.5) / B)
                rx, ry, rz = ch * math.cos(a), ch * math.sin(a), sh
                mu = rx * S[0] + ry * S[1] + rz * S[2]
                # klarer Himmel: oben tiefblau, zum Horizont heller, um die Sonne ein Schein
                t = max(0.0, rz) ** 0.5
                schein = 0.55 * max(0.0, mu) ** 40 + 0.9 * max(0.0, mu) ** 400
                hr = 0.33 * (1 - t) ** 2.4 + 0.020 + schein
                hg = 0.50 * (1 - t) ** 2.0 + 0.088 + schein * 0.95
                hb = 0.52 * (1 - t) ** 1.4 + 0.400 + schein * 0.85
                if rz <= 0.0:                                         # unter dem Horizont: gedämpfter Boden
                    f = max(0.0, 1.0 + rz * 6)
                    aus[j, i, 0] = 0.22 + (hr - 0.22) * f
                    aus[j, i, 1] = 0.21 + (hg - 0.21) * f
                    aus[j, i, 2] = 0.19 + (hb - 0.19) * f
                    continue
                # Erdkrümmung vereinfacht: flache Strahlen treffen die Schicht nicht unendlich weit weg
                sz = math.sqrt(rz * rz + 0.0016)
                t0, t1 = UNTEN / sz, OBEN / sz
                n = 110
                dt = (t1 - t0) / n
                versatz = ((i * 0.7548776662 + j * 0.5698402910) % 1.0)
                durch, lr, lg, lb = 1.0, 0.0, 0.0, 0.0
                g1, g2 = 0.65, -0.15
                ph = 0.55 * (1 - g1 * g1) / (1 + g1 * g1 - 2 * g1 * mu) ** 1.5 + 0.45 * (1 - g2 * g2) / (1 + g2 * g2 - 2 * g2 * mu) ** 1.5
                ph = min(ph, 3.0)
                for s in range(n):
                    q = t0 + (s + versatz) * dt
                    x, y, z = rx * q, ry * q, UNTEN + (q - t0) / (t1 - t0) * (OBEN - UNTEN)
                    d = dichte(x, y, z, True)
                    if d <= 0:
                        continue
                    tief, m = 0.0, 18.0
                    for _ in range(6):                                # Weg zur Sonne
                        tief += dichte(x + S[0] * m, y + S[1] * m, z + S[2] * m, _ < 3) * m * 0.75
                        m *= 1.75
                    o = tief * 0.011
                    licht = (0.62 * math.exp(-o) + 0.26 * math.exp(-0.28 * o) + 0.12 * math.exp(-0.07 * o))
                    h = (z - UNTEN) / (OBEN - UNTEN)
                    amb = 0.42 + 0.75 * min(1.0, h * 1.6)
                    e = math.exp(-d * dt * 0.013)
                    v = durch * (1 - e)
                    so = 2.3 * licht * (0.72 + 0.28 * ph)
                    lr += v * (so * 1.00 + 0.235 * amb)
                    lg += v * (so * 0.965 + 0.262 * amb)
                    lb += v * (so * 0.91 + 0.315 * amb)
                    durch *= e
                    if durch < 0.01:
                        break
                deck = 1 - durch
                fern = math.exp(-t0 / 6500.0)                        # ferne Wolken verblassen im Dunst
                aus[j, i, 0] = hr * (1 - deck * fern) + lr * fern
                aus[j, i, 1] = hg * (1 - deck * fern) + lg * fern
                aus[j, i, 2] = hb * (1 - deck * fern) + lb * fern
        return aus

    # doppelt so fein rechnen und mitteln, damit die Ränder glatt sind
    gross = bild(breite * 2)
    return (gross[0::2, 0::2] + gross[1::2, 0::2] + gross[0::2, 1::2] + gross[1::2, 1::2]) / 4


def speichern(bild, pfad):
    import bpy
    import numpy as np
    h, b = bild.shape[:2]
    im = bpy.data.images.new("himmel_2035", b, h, float_buffer=True)
    voll = np.ones((h, b, 4), np.float32)
    voll[..., :3] = bild[::-1]                                        # Blender zählt Zeilen von unten
    im.pixels.foreach_set(voll.ravel())
    sz = bpy.context.scene
    e = sz.render.image_settings
    e.file_format, e.color_mode, e.color_depth, e.exr_codec = "OPEN_EXR", "RGB", "16", "DWAA"
    im.save_render(pfad, scene=sz)


if __name__ == "__main__":
    speichern(rechnen(int(sys.argv[1])), sys.argv[2])
