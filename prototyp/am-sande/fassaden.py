"""Fassaden-Baukasten für Am Sande 1890 (Blender).

Baut auf den Umrissen aus fassaden_analyse.py echte Geometrie: Wand mit Öffnungen, Laibungen, Fensterrahmen,
Sprossen, Glas, Raum dahinter, Gardinen, Sohlbänke, Faschen, Gesimse, Staffel- und Volutengiebel, Fachwerk,
Läden mit Schildern, Haustüren mit Stufen, Dachrinnen und Fallrohre.

Alle Teile eines Materials landen in einem gemeinsamen Mesh (wenige Objekte, schnell). Farben und Zufallswerte
je Haus stehen als Attribute am Mesh ("tint", "var", "hb") und werden im Shader gelesen.
"""
import math
import random
import zlib

import bpy
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

import fassaden_analyse as FA


def lin(c):
    """sRGB (0..1) nach linear."""
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c)


# ---------------------------------------------------------------- Sammler je Material
class Acc:
    def __init__(self, name):
        self.name = name
        self.V, self.F, self.UV, self.HB = [], [], [], []
        self.tint, self.var, self.flag = [], [], []

    def add(self, pts3, uvs, hb, tint, var, flag=0.0):
        i = len(self.V)
        self.V.extend(pts3)
        self.UV.extend(uvs)
        self.HB.extend(hb)
        self.F.append(tuple(range(i, i + len(pts3))))
        self.tint.append(tint)
        self.var.append(var)
        self.flag.append(flag)

    def to_object(self, mat, coll):
        if not self.F:
            return None
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.V, [], self.F)
        uvl = me.uv_layers.new(name="UVMap")
        # Ecken in derselben Reihenfolge wie Punkte (jede Fläche hat eigene Punkte)
        loop_v = [0] * len(me.loops)
        me.loops.foreach_get("vertex_index", loop_v)
        flat = []
        for vi in loop_v:
            flat.extend(self.UV[vi])
        uvl.data.foreach_set("uv", flat)
        a = me.attributes.new("tint", "FLOAT_COLOR", "FACE")
        a.data.foreach_set("color", [c for t in self.tint for c in (*t, 1.0)])
        a = me.attributes.new("var", "FLOAT", "FACE")
        a.data.foreach_set("value", self.var)
        a = me.attributes.new("flag", "FLOAT", "FACE")
        a.data.foreach_set("value", self.flag)
        a = me.attributes.new("hb", "FLOAT", "POINT")
        a.data.foreach_set("value", self.HB)
        me.materials.append(mat)
        ob = bpy.data.objects.new(self.name, me)
        coll.objects.link(ob)
        return ob


GIEBEL_ZU = False   # True: Giebeldreieck auch bei Traufstil mitbauen, sonst schaut man in den Dachraum (z. B. Nr. 50-52)


# ---------------------------------------------------------------- Fassadenebene
class Fr:
    """Lokale Fassadenkoordinaten: u entlang (nach rechts von der Straße gesehen), z absolut, d nach außen."""

    def __init__(self, f):
        self.N = Vector((f["n"][0], f["n"][1], 0.0))
        self.U = Vector((f["u"][0], f["u"][1], 0.0))
        self.O = self.N * f["off"]
        self.zb = f["zb"]

    def P(self, u, z, d=0.0):
        return self.O + self.U * u + self.N * d + Vector((0.0, 0.0, z))


def _lnormal(pts):
    nx = ny = nz = 0.0
    for i in range(len(pts)):
        x1, y1, z1 = pts[i]
        x2, y2, z2 = pts[(i + 1) % len(pts)]
        nx += (y1 - y2) * (z1 + z2)
        ny += (z1 - z2) * (x1 + x2)
        nz += (x1 - x2) * (y1 + y2)
    return nx, ny, nz


def _inside(p, poly, m=0.0):
    """Punkt im Polygon (gerade/ungerade) und mindestens m vom Rand entfernt."""
    x, y = p
    inside = False
    n = len(poly)
    dmin = 1e9
    for i in range(n):
        (ax, ay), (bx, by) = poly[i], poly[(i + 1) % n]
        if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
            inside = not inside
        ex, ey = bx - ax, by - ay
        L2 = ex * ex + ey * ey or 1e-9
        t = max(0.0, min(1.0, ((x - ax) * ex + (y - ay) * ey) / L2))
        dmin = min(dmin, math.hypot(x - ax - t * ex, y - ay - t * ey))
    return inside and dmin >= m


class Ctx:
    """Ein Haus: Fassadenebene, Farben, Zufall, Sammler."""
    rejected = 0

    def __init__(self, K, fr, rng, tint, var):
        self.K, self.fr, self.rng, self.tint, self.var = K, fr, rng, tint, var
        self.n_ax = None
        self.eg = None          # Erdgeschosshöhe (Foto)
        self.geschosse = None   # Zahl der Obergeschosse unter der Traufe (Foto)

    def face(self, mat, pts, want, tint=None, var=None, flag=0.0):
        """pts: (u, z, d) lokal; want: gewünschte Normalrichtung lokal (u, z, d)."""
        n = _lnormal(pts)
        if n[0] * want[0] + n[1] * want[1] + n[2] * want[2] < 0:
            pts = pts[::-1]
            n = (-n[0], -n[1], -n[2])
        an = (abs(n[0]), abs(n[1]), abs(n[2]))
        if an[2] >= an[0] and an[2] >= an[1]:
            uvs = [(p[0], p[1]) for p in pts]
        elif an[0] >= an[1]:
            uvs = [(p[2], p[1]) for p in pts]
        else:
            uvs = [(p[0], p[2]) for p in pts]
        P3 = [self.fr.P(*p) for p in pts]
        hb = [p[1] - self.fr.zb for p in pts]
        self.K[mat].add(P3, uvs, hb, tint or self.tint, self.var if var is None else var, flag)

    def poly_with_holes(self, mat, outline, holes, d=0.0, want=(0, 0, 1), tint=None, var=None, flag=0.0):
        # Nur Löcher, die ganz in der Wand liegen und sich nicht überschneiden (sonst verwirft die Triangulierung
        # die ganze Wand und Rahmen schweben frei)
        ok = []
        boxes = []
        for h in holes:
            if not all(_inside(p, outline, 0.03) for p in h):
                continue
            bb = (min(p[0] for p in h), min(p[1] for p in h), max(p[0] for p in h), max(p[1] for p in h))
            if any(bb[0] < o[2] + 0.02 and o[0] < bb[2] + 0.02 and bb[1] < o[3] + 0.02 and o[1] < bb[3] + 0.02
                   for o in boxes):
                continue
            boxes.append(bb)
            ok.append(h)
        Ctx.rejected += len(holes) - len(ok)
        loops = [[(u, z, d) for u, z in outline]] + [[(u, z, d) for u, z in h] for h in ok]
        flat = [p for L in loops for p in L]
        try:
            tris = tessellate_polygon(loops)
            if not tris:
                raise ValueError
        except Exception:  # noqa: BLE001
            loops = loops[:1]
            flat = loops[0]
            tris = tessellate_polygon(loops)
        for t in tris:
            self.face(mat, [flat[i] for i in t], want, tint, var, flag)

    def reveal(self, mat, poly, d0, d1, tint=None, var=None, flag=0.0):
        cu = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        for i in range(len(poly)):
            a, b = poly[i], poly[(i + 1) % len(poly)]
            mu, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            self.face(mat, [(a[0], a[1], d0), (b[0], b[1], d0), (b[0], b[1], d1), (a[0], a[1], d1)],
                      (cu - mu, cz - mz, 0.0), tint, var, flag)

    def outward_sides(self, mat, poly, d0, d1, tint=None, var=None, edges=None):
        cu = sum(p[0] for p in poly) / len(poly)
        cz = sum(p[1] for p in poly) / len(poly)
        for i in range(len(poly)):
            if edges is not None and not edges(poly[i], poly[(i + 1) % len(poly)]):
                continue
            a, b = poly[i], poly[(i + 1) % len(poly)]
            mu, mz = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            self.face(mat, [(a[0], a[1], d0), (b[0], b[1], d0), (b[0], b[1], d1), (a[0], a[1], d1)],
                      (mu - cu, mz - cz, 0.0), tint, var)

    def box(self, mat, u0, u1, z0, z1, d0, d1, tint=None, var=None, back=False, flag=0.0):
        F = self.face
        F(mat, [(u0, z0, d1), (u1, z0, d1), (u1, z1, d1), (u0, z1, d1)], (0, 0, 1), tint, var, flag)
        F(mat, [(u0, z1, d0), (u1, z1, d0), (u1, z1, d1), (u0, z1, d1)], (0, 1, 0), tint, var, flag)
        F(mat, [(u0, z0, d0), (u1, z0, d0), (u1, z0, d1), (u0, z0, d1)], (0, -1, 0), tint, var, flag)
        F(mat, [(u0, z0, d0), (u0, z1, d0), (u0, z1, d1), (u0, z0, d1)], (-1, 0, 0), tint, var, flag)
        F(mat, [(u1, z0, d0), (u1, z1, d0), (u1, z1, d1), (u1, z0, d1)], (1, 0, 0), tint, var, flag)
        if back:
            F(mat, [(u0, z0, d0), (u1, z0, d0), (u1, z1, d0), (u0, z1, d0)], (0, 0, -1), tint, var, flag)

    def strip(self, mat, A, B, prof, tint=None, var=None, caps=True):
        """Gesims entlang der Linie A->B (u, z) mit Querschnitt prof [(h, d)] (h senkrecht zur Linie)."""
        tu, tz = B[0] - A[0], B[1] - A[1]
        L = math.hypot(tu, tz)
        if L < 1e-4:
            return
        tu, tz = tu / L, tz / L
        pu, pz = -tz, tu
        hc = sum(h for h, _ in prof) / len(prof)
        dc = sum(d for _, d in prof) / len(prof)

        def at(P, h, d):
            return (P[0] + pu * h, P[1] + pz * h, d)

        for (h1, d1), (h2, d2) in zip(prof, prof[1:]):
            mh, md = (h1 + h2) / 2 - hc, (d1 + d2) / 2 - dc
            want = (pu * mh, pz * mh, md)
            self.face(mat, [at(A, h1, d1), at(B, h1, d1), at(B, h2, d2), at(A, h2, d2)], want, tint, var)
        if caps:
            for P, s in ((A, -1), (B, 1)):
                pts = [at(P, h, d) for h, d in prof]
                if len(pts) >= 3:
                    loops = [pts]
                    try:
                        tris = tessellate_polygon(loops)
                    except Exception:  # noqa: BLE001
                        continue
                    for t in tris:
                        self.face(mat, [pts[i] for i in t], (tu * s, tz * s, 0), tint, var)


# ---------------------------------------------------------------- Formen
def shp(kind, x0, z0, w, h, rise=0.0, seg=10):
    if kind == "circle":
        cx, cz, r = x0 + w / 2, z0 + h / 2, w / 2
        return [(cx + r * math.cos(2 * math.pi * k / 20), cz + r * math.sin(2 * math.pi * k / 20)) for k in range(20)]
    if kind == "rect" or rise <= 0.01:
        return [(x0, z0), (x0 + w, z0), (x0 + w, z0 + h), (x0, z0 + h)]
    if kind in ("seg", "round"):
        rise = min(rise, w / 2)  # mehr als ein Halbkreis würde über die Seiten hinausragen
    zs = z0 + h - rise
    pts = [(x0, z0), (x0 + w, z0), (x0 + w, zs)]
    if kind in ("seg", "round"):
        R = (w * w / 4 + rise * rise) / (2 * rise)
        cx, cz = x0 + w / 2, zs + rise - R
        a0 = math.atan2(zs - cz, x0 + w - cx)
        a1 = math.pi - a0
        for k in range(1, seg):
            a = a0 + (a1 - a0) * k / seg
            pts.append((cx + R * math.cos(a), cz + R * math.sin(a)))
    elif kind == "point":
        R = (w * w / 4 + rise * rise) / w
        c1 = x0 + w - R
        th = math.atan2(rise, (x0 + w / 2) - c1)
        for k in range(1, seg // 2 + 1):
            a = th * k / (seg // 2)
            pts.append((c1 + R * math.cos(a), zs + R * math.sin(a)))
        c2 = x0 + R
        for k in range(1, seg // 2):
            a = (math.pi - th) + th * k / (seg // 2)
            pts.append((c2 + R * math.cos(a), zs + R * math.sin(a)))
    pts.append((x0, zs))
    return pts


def inset_params(kind, x0, z0, w, h, rise, f):
    return kind, x0 + f, z0 + f, w - 2 * f, h - 2 * f, (max(0.02, rise - 0.6 * f) if rise > 0 else 0.0)


# ---------------------------------------------------------------- Bauteile
def window(c, kind, x0, z0, w, h, rise=0.0, reveal=0.2, d0=0.0, wall="brick", fcol=None,
           sill=True, fasche=0.0, bars=True, curtain=None):
    """Fenster in einer Öffnung (Loch schneidet der Aufrufer). Gibt das Lochpolygon zurück."""
    fcol = fcol or c.frame_col
    P = shp(kind, x0, z0, w, h, rise)
    hole = P
    front = d0
    if fasche > 0:
        fb = 0.05 if sill else fasche  # unten etwas überstehen lassen, sonst berührt das Loch den Rand
        Q = shp(kind, x0 - fasche, z0 - fb, w + 2 * fasche, h + fasche + fb,
                rise + ((fasche if kind == "round" else fasche * 0.6) if rise > 0 else 0))
        hole = Q
        c.poly_with_holes("trim", Q, [P], d=d0 + 0.03)
        c.outward_sides("trim", Q, d0, d0 + 0.03)
        front = d0 + 0.03
    c.reveal(wall, P, front, d0 - reveal)
    fd = d0 - reveal
    fw = 0.075 if w > 0.7 else 0.055
    ip = inset_params(kind, x0, z0, w, h, rise, fw)
    Pi = shp(*ip)
    c.poly_with_holes("frame", P, [Pi], d=fd, tint=fcol)
    c.reveal("frame", Pi, fd, fd - 0.05, tint=fcol)
    c.poly_with_holes("glass", Pi, [], d=fd - 0.035, var=c.rng.random())
    zt = (z0 + h - rise) if rise > 0.01 else z0 + 0.7 * h
    if kind != "circle":
        if w > 0.75:
            c.box("frame", x0 + w / 2 - 0.035, x0 + w / 2 + 0.035, z0 + fw, zt, fd - 0.055, fd, tint=fcol)
        if h > 1.2:
            c.box("frame", x0 + fw, x0 + w - fw, zt - 0.035, zt + 0.035, fd - 0.055, fd, tint=fcol)
            if bars:
                zm = z0 + fw + (zt - z0 - fw) * 0.5
                c.box("frame", x0 + fw, x0 + w - fw, zm - 0.013, zm + 0.013, fd - 0.045, fd - 0.012, tint=fcol)
    # Raum dahinter und Gardinen
    c.face("interior", [(x0 - 0.1, z0 - 0.1, fd - 0.75), (x0 + w + 0.1, z0 - 0.1, fd - 0.75),
                        (x0 + w + 0.1, z0 + h + 0.1, fd - 0.75), (x0 - 0.1, z0 + h + 0.1, fd - 0.75)],
           (0, 0, 1), var=c.rng.random())
    if curtain is None:
        curtain = c.rng.random() < 0.7
    if curtain and kind != "circle":
        cv = c.rng.random()
        cw = w * c.rng.uniform(0.18, 0.32)
        for a, b in ((x0 + fw, x0 + fw + cw), (x0 + w - fw - cw, x0 + w - fw)):
            c.face("curtain", [(a, z0 + fw, fd - 0.12), (b, z0 + fw, fd - 0.12),
                               (b, zt - 0.02, fd - 0.12), (a, zt - 0.02, fd - 0.12)], (0, 0, 1), var=cv)
        if c.rng.random() < 0.5:  # Scheibengardine unten
            c.face("curtain", [(x0 + fw, z0 + fw, fd - 0.1), (x0 + w - fw, z0 + fw, fd - 0.1),
                               (x0 + w - fw, z0 + fw + (zt - z0) * 0.45, fd - 0.1),
                               (x0 + fw, z0 + fw + (zt - z0) * 0.45, fd - 0.1)], (0, 0, 1), var=cv + 1.0)
    if sill:
        c.box("stone", x0 - 0.08 - fasche, x0 + w + 0.08 + fasche, z0 - 0.08, z0, fd, d0 + 0.07 + (0.03 if fasche else 0))
    return hole


def door(c, kind, x0, z0, w, h, rise=0.0, reveal=0.35, wall="brick", col=None, steps=1):
    col = col or c.door_col
    P = shp(kind, x0, z0, w, h, rise)
    c.reveal(wall, P, 0.0, -reveal)
    fd = -reveal
    zs = (z0 + h - rise) if rise > 0.01 else z0 + h - 0.55
    # Oberlicht
    top = shp(kind, x0, zs, w, z0 + h - zs, rise) if rise > 0.01 else shp("rect", x0, zs, w, z0 + h - zs)
    c.poly_with_holes("glass", top, [], d=fd - 0.02, var=c.rng.random())
    c.face("interior", [(x0, zs, fd - 0.6), (x0 + w, zs, fd - 0.6), (x0 + w, z0 + h, fd - 0.6), (x0, z0 + h, fd - 0.6)],
           (0, 0, 1), var=0.1)
    c.box("wood", x0, x0 + w, zs - 0.06, zs + 0.04, fd - 0.04, fd + 0.02, tint=col)
    if w > 0.8:
        c.box("wood", x0 + w / 2 - 0.02, x0 + w / 2 + 0.02, zs, z0 + h - (rise if rise > 0 else 0), fd - 0.03, fd, tint=col)
    # zwei Flügel mit Füllungen
    leaves = 2 if w > 1.1 else 1
    lw = w / leaves
    for k in range(leaves):
        a = x0 + k * lw
        c.face("wood", [(a, z0, fd), (a + lw, z0, fd), (a + lw, zs - 0.06, fd), (a, zs - 0.06, fd)], (0, 0, 1), tint=col)
        ph = (zs - 0.06 - z0 - 0.3) / 3
        for r in range(3):
            pz = z0 + 0.15 + r * ph
            c.box("wood", a + 0.12, a + lw - 0.12, pz + 0.06, pz + ph - 0.06, fd, fd + 0.025, tint=col)
    for s in range(steps):
        c.box("stone", x0 - 0.2 - 0.1 * (steps - s), x0 + w + 0.2 + 0.1 * (steps - s), z0 - 0.17 * (s + 1),
              z0 - 0.17 * s, -reveal, 0.35 * (steps - s))
    return P


def shopfront(c, x0, z0, w, h, col=None, sign=None, wall="plaster", awning=False):
    """Ladenfront 1890: Holzpfosten, Brüstung, große Scheiben, Tür in der Mitte, Schildbrett darüber."""
    col = col or c.door_col
    P = shp("rect", x0, z0, w, h)
    c.reveal(wall, P, 0.0, -0.12)
    fd = -0.12
    # Rahmen außen
    c.box("wood", x0 - 0.2, x0 + 0.02, z0 - 0.02, z0 + h + 0.02, -0.02, 0.1, tint=col)
    c.box("wood", x0 + w - 0.02, x0 + w + 0.2, z0 - 0.02, z0 + h + 0.02, -0.02, 0.1, tint=col)
    c.box("wood", x0 - 0.3, x0 + w + 0.3, z0 + h, z0 + h + 0.62, -0.02, 0.13, tint=col)
    c.strip("wood", (x0 - 0.36, z0 + h + 0.62), (x0 + w + 0.36, z0 + h + 0.62),
            [(0.0, -0.02), (0.0, 0.18), (0.06, 0.2), (0.1, 0.12), (0.1, -0.02)], tint=col)
    bays = max(1, round(w / 1.45))
    bw = w / bays
    door_bay = bays // 2 if bays >= 2 else -1
    for k in range(bays):
        a, b = x0 + k * bw, x0 + (k + 1) * bw
        if k > 0:
            c.box("wood", a - 0.06, a + 0.06, z0, z0 + h, fd - 0.05, fd + 0.06, tint=col)
        if k == door_bay:
            dd = fd - 0.7
            c.face("wood", [(a + 0.06, z0, fd), (a + 0.06, z0 + h, fd), (a + 0.06, z0 + h, dd), (a + 0.06, z0, dd)],
                   (1, 0, 0), tint=col)
            c.face("wood", [(b - 0.06, z0, fd), (b - 0.06, z0 + h, fd), (b - 0.06, z0 + h, dd), (b - 0.06, z0, dd)],
                   (-1, 0, 0), tint=col)
            c.face("wood", [(a + 0.06, z0 + h, fd), (b - 0.06, z0 + h, fd), (b - 0.06, z0 + h, dd), (a + 0.06, z0 + h, dd)],
                   (0, -1, 0), tint=col)
            c.face("stone", [(a, z0 + 0.001, fd), (b, z0 + 0.001, fd), (b, z0 + 0.001, dd), (a, z0 + 0.001, dd)], (0, 1, 0))
            # Tür mit Glas oben
            c.face("wood", [(a + 0.06, z0, dd), (b - 0.06, z0, dd), (b - 0.06, z0 + 1.0, dd), (a + 0.06, z0 + 1.0, dd)],
                   (0, 0, 1), tint=col)
            c.box("wood", a + 0.06, b - 0.06, z0 + 1.0, z0 + 1.1, dd, dd + 0.03, tint=col)
            c.box("wood", a + 0.06, a + 0.16, z0 + 1.1, z0 + h - 0.45, dd, dd + 0.03, tint=col)
            c.box("wood", b - 0.16, b - 0.06, z0 + 1.1, z0 + h - 0.45, dd, dd + 0.03, tint=col)
            c.box("wood", a + 0.06, b - 0.06, z0 + h - 0.45, z0 + h, dd, dd + 0.03, tint=col)
            c.face("glass", [(a + 0.16, z0 + 1.1, dd + 0.01), (b - 0.16, z0 + 1.1, dd + 0.01),
                             (b - 0.16, z0 + h - 0.45, dd + 0.01), (a + 0.16, z0 + h - 0.45, dd + 0.01)],
                   (0, 0, 1), var=c.rng.random())
            c.face("interior", [(a, z0, dd - 1.2), (b, z0, dd - 1.2), (b, z0 + h, dd - 1.2), (a, z0 + h, dd - 1.2)],
                   (0, 0, 1), var=0.95)
            continue
        # Brüstung und Schaufenster
        c.box("wood", a, b, z0, z0 + 0.6, fd - 0.08, fd + 0.04, tint=col)
        c.box("wood", a + 0.12, b - 0.12, z0 + 0.12, z0 + 0.48, fd + 0.04, fd + 0.06, tint=col)
        zt = z0 + h - 0.42
        c.box("wood", a, b, zt - 0.05, zt + 0.05, fd - 0.06, fd + 0.03, tint=col)
        c.face("glass", [(a + 0.05, z0 + 0.6, fd - 0.03), (b - 0.05, z0 + 0.6, fd - 0.03),
                         (b - 0.05, zt - 0.05, fd - 0.03), (a + 0.05, zt - 0.05, fd - 0.03)], (0, 0, 1),
               var=c.rng.random())
        c.face("glass", [(a + 0.05, zt + 0.05, fd - 0.03), (b - 0.05, zt + 0.05, fd - 0.03),
                         (b - 0.05, z0 + h, fd - 0.03), (a + 0.05, z0 + h, fd - 0.03)], (0, 0, 1),
               var=c.rng.random())
        c.face("interior", [(a, z0, fd - 1.4), (b, z0, fd - 1.4), (b, z0 + h, fd - 1.4), (a, z0 + h, fd - 1.4)],
               (0, 0, 1), var=0.9 + 0.1 * c.rng.random())
        # Auslage: Regalbretter
        for sz in (z0 + 0.9, z0 + 1.5, z0 + 2.1):
            if sz < zt - 0.2:
                c.box("wood", a + 0.1, b - 0.1, sz, sz + 0.03, fd - 1.35, fd - 0.9, tint=(0.25, 0.17, 0.1))
    c.signs.append((sign, x0 + w / 2, z0 + h + 0.31, 0.135, min(0.36, 0.5)))
    if awning:
        c.awnings.append((x0 - 0.2, x0 + w + 0.2, z0 + h - 0.05))
    return P


def spans(f, z, u0=None, u1=None, tol=0.15, step=0.1):
    """u-Abschnitte, in denen die Wand mindestens bis z reicht (Dachprofile haben oft Kerben)."""
    u0 = f["umin"] if u0 is None else u0
    u1 = f["umax"] if u1 is None else u1
    out, start = [], None
    n = max(1, int((u1 - u0) / step))
    for i in range(n + 1):
        u = u0 + (u1 - u0) * i / n
        ok = FA.profile_at(f["top"], u) >= z - tol
        if ok and start is None:
            start = u
        if (not ok or i == n) and start is not None:
            end = u if ok else u - (u1 - u0) / n
            if end - start > 0.3:
                out.append((start, end))
            start = None
    return out


def fits(f, u0, u1, ztop):
    return all(FA.profile_at(f["top"], u0 + (u1 - u0) * t / 4) >= ztop for t in range(5))


def cornice(c, mat, u0, u1, z, size=1.0, tint=None):
    s = size
    c.strip(mat, (u0 - 0.1 * s, z), (u1 + 0.1 * s, z),
            [(0.0, -0.02), (0.0, 0.06 * s), (0.08 * s, 0.1 * s), (0.14 * s, 0.22 * s), (0.22 * s, 0.3 * s),
             (0.3 * s, 0.32 * s), (0.34 * s, 0.2 * s), (0.34 * s, -0.02)], tint=tint)


def band(c, mat, u0, u1, z, h=0.12, d=0.035, tint=None):
    c.box(mat, u0, u1, z, z + h, -0.01, d, tint=tint)


# ---------------------------------------------------------------- Raster
def axes(u0, u1, n):
    W = u1 - u0
    return [u0 + W * (k + 0.5) / n for k in range(n)]


def floors_fit(c, zb, eave, ground_h, floor_h, top_margin=0.6):
    """Wie floors(), aber mit Foto-Vorgaben (Erdgeschosshöhe, Zahl der Geschosse) und ohne Lücke unter der Traufe."""
    gh = c.eg or ground_h
    avail = eave - zb - gh - top_margin
    if avail < 2.2:  # Traufe kaum über dem Erdgeschoss: kein Obergeschoss
        return gh, [(zb, zb + gh)]
    n = c.geschosse or max(1, round(avail / floor_h))
    fh = avail / n
    return gh, [(zb, zb + gh)] + [(zb + gh + i * fh, zb + gh + (i + 1) * fh) for i in range(n)]


def floors(zb, eave, ground_h, floor_h, top_margin=0.6):
    out = [(zb, zb + ground_h)]
    z = zb + ground_h
    while z + floor_h <= eave - top_margin + 0.4:
        out.append((z, z + floor_h))
        z += floor_h
    return out


# ---------------------------------------------------------------- Stile
def ground_floor(c, f, umin, umax, zb, gh, wall, holes, n_ax, axs, style):
    """Erdgeschoss: Läden, Haustür, Fenster."""
    rng = c.rng
    W = umax - umin
    kinds = c.gf or ("laden" if rng.random() < 0.65 else "wohn")
    if kinds == "laden" and W >= 4.0:
        # Laden über die mittleren Achsen, Tür in einer Randachse
        if n_ax >= 4:
            lw_ax = n_ax - 1 if rng.random() < 0.5 else n_ax - 2
        else:
            lw_ax = max(1, n_ax - 1)
        start = 0 if rng.random() < 0.5 else n_ax - lw_ax
        aw = W / n_ax
        x0 = umin + start * aw + 0.25
        x1 = umin + (start + lw_ax) * aw - 0.25
        h = min(gh - 1.0, 3.0)
        holes.append(shopfront(c, x0, zb + 0.15, x1 - x0, h, sign=c.sign, wall=wall, awning=c.awning))
        rest = [k for k in range(n_ax) if not (start <= k < start + lw_ax)]
        for i, k in enumerate(rest):
            u = axs[k]
            if i == 0:
                holes.append(door(c, "seg" if style == "brick" else "rect", u - 0.6, zb + 0.17, 1.2, min(gh - 0.7, 2.9),
                                  0.25 if style == "brick" else 0.0, wall=wall))
            else:
                holes.append(window(c, "rect", u - 0.55, zb + 1.1, 1.1, min(gh - 1.6, 2.1), wall=wall,
                                    fasche=0.14 if style == "plaster" else 0.0))
    else:
        door_k = n_ax // 2 if style == "brick" else (0 if rng.random() < 0.5 else n_ax - 1)
        for k, u in enumerate(axs):
            if k == door_k:
                dw = 1.5 if style == "brick" and W > 6 else 1.2
                holes.append(door(c, "round" if style == "brick" else "rect", u - dw / 2, zb + 0.17, dw,
                                  min(gh - 0.6, 3.2), dw / 2 if style == "brick" else 0.0, wall=wall))
            else:
                holes.append(window(c, "seg" if style == "brick" else "rect", u - 0.55, zb + 1.0, 1.1,
                                    min(gh - 1.5, 2.2), 0.18 if style == "brick" else 0.0, wall=wall,
                                    fasche=0.14 if style == "plaster" else 0.0))


def style_staffel(c, f, cl, n=5, rich=False):
    """Backstein-Staffelgiebel mit Blendnischen, Lisenen und glasierten Bändern."""
    rng = c.rng
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    apex = max(cl["apex"], eave + 0.55 * W)
    n = max(3, min(n, int(W / 1.2) | 1))
    sw = W / n
    cidx = (n - 1) / 2
    tops = []
    for i in range(n):
        a, b = umin + i * sw, umin + (i + 1) * sw
        inner = b if i < cidx else (a if i > cidx else None)
        if inner is None:
            tops.append(apex + 0.7)
        else:
            t = abs(inner - (umin + W / 2)) / (W / 2)
            tops.append(apex - (apex - eave) * t + 0.5)
    outline = [(umin, zb), (umax, zb)]
    for i in range(n - 1, -1, -1):
        a, b = umin + i * sw, umin + (i + 1) * sw
        outline += [(b, tops[i]), (a, tops[i])]
    # Lochliste
    holes = []
    gh = 4.2 if W > 7 else 3.8
    fl = floors(zb, eave, gh, 3.2)
    n_ax = n if sw >= 1.35 else max(2, round(W / 1.8))
    axs = axes(umin, umax, n_ax)
    ground_floor(c, f, umin, umax, zb, gh, "brick", holes, n_ax, axs, "brick")
    for (z0, z1) in fl[1:]:
        for u in axs:
            holes.append(window(c, "seg", u - 0.55, z0 + 0.9, 1.1, min(1.95, z1 - z0 - 1.1), 0.16, wall="brick"))
        band(c, "glazed", umin, umax, z0 + 0.05, 0.13)
    gb = max(fl[-1][1], eave) + 0.1
    band(c, "glazed", umin, umax, gb - 0.15, 0.15)
    # Giebel: Nischen je Abschnitt
    niche_mat = c.niche_mat
    pil = 0.32
    for i in range(n):
        a, b = umin + i * sw, umin + (i + 1) * sw
        x0, x1 = a + pil / 2 + 0.1, b - pil / 2 - 0.1
        if i == 0:
            x0 = a + 0.25
        if i == n - 1:
            x1 = b - 0.25
        nz0, nz1 = gb + 0.25, tops[i] - 0.45
        if x1 - x0 < 0.4 or nz1 - nz0 < 1.0:
            continue
        nw = x1 - x0
        P = shp("point", x0, nz0, nw, nz1 - nz0, min(nw * 0.75, (nz1 - nz0) * 0.5))
        holes.append(P)
        c.reveal("brick", P, 0.0, -0.13)
        inner = []
        # Fenster und Luken in den Nischen
        zz = nz0 + 0.4
        while zz + 1.5 < nz1 - nw * 0.5:
            ww = min(0.8, nw - 0.3)
            if i == int(cidx) and zz + 1.6 > nz1 - nw * 0.5 - 1.5 and rich is False:
                Pw = shp("rect", x0 + (nw - ww) / 2, zz, ww, 1.2)
                c.reveal("brick", Pw, -0.13, -0.3)
                c.face("wood", [(p[0], p[1], -0.3) for p in Pw], (0, 0, 1), tint=c.door_col)
                inner.append(Pw)
            else:
                inner.append(window(c, "seg", x0 + (nw - ww) / 2, zz, ww, 1.25, 0.1, reveal=0.14, d0=-0.13,
                                    wall="brick", sill=True, curtain=rng.random() < 0.3))
            zz += 1.9
        c.poly_with_holes(niche_mat, P, inner, d=-0.13)
        # Lisenen bis über die Stufen, mit Aufsatz
    for k in range(n + 1):
        u = umin + k * sw
        hi = max(tops[max(0, k - 1)], tops[min(n - 1, k)]) if 0 < k < n else tops[0 if k == 0 else n - 1]
        u0, u1 = (u - pil / 2, u + pil / 2) if 0 < k < n else ((u, u + pil) if k == 0 else (u - pil, u))
        if hi < gb + 0.5:
            continue
        c.box("brick", u0, u1, gb, hi + 0.05, -0.02, 0.09)
        c.box("brick", u0 - 0.04, u1 + 0.04, hi + 0.05, hi + 0.5, -0.06, 0.12)
        c.face("brick", [(u0 - 0.04, hi + 0.5, 0.12), (u1 + 0.04, hi + 0.5, 0.12), ((u0 + u1) / 2, hi + 0.95, 0.03)],
               (0, 0.4, 1))
        c.face("brick", [(u0 - 0.04, hi + 0.5, -0.06), (u0 - 0.04, hi + 0.5, 0.12), ((u0 + u1) / 2, hi + 0.95, 0.03)],
               (-1, 0.4, 0))
        c.face("brick", [(u1 + 0.04, hi + 0.5, -0.06), (u1 + 0.04, hi + 0.5, 0.12), ((u0 + u1) / 2, hi + 0.95, 0.03)],
               (1, 0.4, 0))
    # Abdeckung der Stufen
    for i in range(n):
        a, b = umin + i * sw, umin + (i + 1) * sw
        c.box("stone", a, b, tops[i] - 0.04, tops[i] + 0.07, -0.5, 0.05, tint=(0.35, 0.33, 0.3))
    if rich:
        for (z0, z1) in fl[1:]:
            band(c, "glazed", umin, umax, z1 - 0.25, 0.08)
    c.poly_with_holes("brick", outline, holes)
    c.outward_sides("brick", outline, 0.0, -0.5, edges=lambda p, q: min(p[1], q[1]) > eave - 0.5)
    # Kranbalken in der Mitte
    if rng.random() < 0.6:
        mu = umin + W / 2
        c.box("wood", mu - 0.1, mu + 0.1, tops[int(cidx)] - 1.2, tops[int(cidx)] - 1.0, -0.2, 0.9,
              tint=(0.15, 0.1, 0.07))
    return outline


def style_volute(c, f, cl):
    """Verputzter Volutengiebel nach dem Sandkrug: breite erste Giebelstufe mit Schnecken an den Fußecken,
    schmale zweite Stufe mit Rundbogenfenster, halbrunde Bekrönung. Ecklisenen, Faschen, Gesimse."""
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    mu = umin + W / 2
    holes = []
    gh, fl = floors_fit(c, zb, eave, 4.2, 3.3, top_margin=0.3)
    ge = fl[-1][1] + 0.3
    H = max(cl["apex"] + 0.5 - ge, 0.8 * W)            # Giebelhöhe über dem Hauptgesims
    i1 = 0.09 * W                                      # Einzug der ersten Stufe
    h1 = 0.42 * H
    z1 = ge + h1
    w2 = max(1.7, 0.34 * W)                            # Breite der zweiten Stufe
    z2 = ge + 0.72 * H
    rc = w2 / 2
    # obere Stufe und Bekrönung über dem echten First (LoD2-Dächer sind oft nicht mittig), sonst schaut
    # neben der schmalen zweiten Stufe die Dachkante vorbei
    mg = min(max(cl.get("apex_u", mu), umin + i1 + w2 / 2 + 0.6), umax - i1 - w2 / 2 - 0.6)
    xa, xa_l = umax - i1, umin + i1

    def side(edge, sgn, xb_):
        pts = [(edge, ge)]
        for k in range(1, 7):                          # Kehle am Fuß (sitzt hinter der Schnecke)
            a_ = math.pi / 2 * k / 6
            pts.append((edge + sgn * i1 * math.sin(a_), ge + 1.0 * (1 - math.cos(a_))))
        xa_ = edge + sgn * i1
        pts.append((xa_, z1))
        for k in range(1, 9):                          # Schulter zur zweiten Stufe
            a_ = math.pi / 2 * k / 8
            pts.append((xb_ + (xa_ - xb_) * math.cos(a_), z1 + 0.25 + 1.1 * math.sin(a_)))
        pts.append((xb_, z2))
        return pts
    right = side(umax, -1, mg + w2 / 2)
    left = side(umin, 1, mg - w2 / 2)
    crown = [(mg + rc * math.cos(math.pi * k / 12), z2 + rc * math.sin(math.pi * k / 12)) for k in range(1, 12)]
    outline = [(umin, zb), (umax, zb)] + right + crown + left[::-1]
    n_ax = c.n_ax or max(2, round(W / 1.8))
    axs = axes(umin, umax, n_ax)
    ground_floor(c, f, umin, umax, zb, gh, "plaster", holes, n_ax, axs, "plaster")
    for (z0, z1_) in fl[1:]:
        fh = z1_ - z0
        wh = min(2.0, fh - 1.1)
        for u in (axs if wh > 0.7 else []):
            holes.append(window(c, "rect", u - 0.52, z0 + 0.85, 1.04, wh, wall="plaster", fasche=0.13))
        cornice(c, "trim", umin, umax, z0 - 0.05, 0.45)
    cornice(c, "trim", umin, umax, ge - 0.12, 0.9)
    # erste Giebelstufe: bis zu so viele Fenster wie Achsen, enger gestellt
    avail = W / 2 - i1 - 0.3
    n1 = max(1, min(len(axs), int(2 * avail / 1.5)))
    sp = min(2.0, (2 * avail - 0.85) / max(n1 - 1, 1))
    wh1 = min(1.45, h1 - 0.95)
    if wh1 > 0.7:
        for k in range(n1):
            u = mu + (k - (n1 - 1) / 2) * sp
            holes.append(window(c, "rect", u - 0.42, ge + 0.5, 0.84, wh1, wall="plaster", fasche=0.11))
    cornice(c, "trim", xa_l, xa, z1 - 0.05, 0.45)
    # zweite Stufe: ein Rundbogenfenster
    wh2 = min(1.5, z2 - z1 - 0.95)
    if wh2 > 0.8 and w2 > 1.3:
        holes.append(window(c, "round", mg - 0.38, z1 + 0.55, 0.76, wh2, 0.38, wall="plaster", fasche=0.1))
    cornice(c, "trim", mg - rc, mg + rc, z2 - 0.05, 0.35)
    c.poly_with_holes("plaster", outline, holes)
    c.outward_sides("plaster", outline, 0.0, -0.4, edges=lambda p, q: min(p[1], q[1]) > ge - 0.3)
    # Abdeckprofil entlang der Kontur
    contour = right + crown + left[::-1]
    for p, q in zip(contour, contour[1:]):
        c.strip("trim", p, q, [(-0.02, -0.4), (-0.02, 0.06), (0.06, 0.09), (0.1, 0.0), (0.1, -0.4)], caps=False)
    # Ecklisenen am Haus und an der ersten Giebelstufe
    for u0, u1 in ((umin, umin + 0.32), (umax - 0.32, umax)):
        c.box("trim", u0, u1, zb + 0.5, ge - 0.12, -0.01, 0.06)
    for u0, u1 in ((xa_l, xa_l + 0.26), (xa - 0.26, xa)):
        c.box("trim", u0, u1, ge + 0.9, z1 - 0.05, -0.01, 0.06)
    # Schnecken an den Fußecken: Scheibe, Ring, Auge
    for sgn in (1, -1):
        cu, cz = mu + sgn * (W / 2 - 0.42), ge + 0.5
        for r, dd in ((0.46, 0.1), (0.3, 0.16), (0.13, 0.22)):
            ring = [(cu + r * math.cos(2 * math.pi * k / 18), cz + r * math.sin(2 * math.pi * k / 18)) for k in range(18)]
            c.poly_with_holes("trim", ring, [], d=dd)
            c.outward_sides("trim", ring, dd - 0.06, dd)
        # kleine Schnecken an den Schultern
        su, sz = (xa - 0.1 if sgn > 0 else xa_l + 0.1), z1 + 0.3
        ring = [(su + 0.2 * math.cos(2 * math.pi * k / 14), sz + 0.2 * math.sin(2 * math.pi * k / 14)) for k in range(14)]
        c.poly_with_holes("trim", ring, [], d=0.12)
        c.outward_sides("trim", ring, 0.0, 0.12)
    # Bekrönung: kleine Deckplatte
    top = z2 + rc
    c.box("trim", mg - 0.35, mg + 0.35, top, top + 0.18, -0.3, 0.12)
    c.box("trim", mg - 0.2, mg + 0.2, top + 0.18, top + 0.32, -0.2, 0.08)
    return outline

def style_schweif(c, f, cl):
    """Backstein-Schweifgiebel (16. Jh., wie Am Sande 20–22 heute): geschwungene Kontur, halbrunder Aufsatz,
    Rundbogenblenden in Reihen, glasierte Taustab-Bänder, Rundbogenfenster mit weißen Rahmen."""
    rng = c.rng
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    G = max(cl["apex"] - eave, 0.6 * W)
    mu = umin + W / 2
    t1u, t1z = umin + 0.2 * W, eave + 0.38 * G
    t2u, t2z = umin + 0.33 * W, eave + 0.72 * G
    pts_l = []
    for k in range(0, 9):  # Schulter: Viertelkreis nach außen
        a = math.pi / 2 * k / 8
        pts_l.append((umin + (t1u - umin) * (1 - math.cos(a)) * 0.9, eave + (t1z - eave) * math.sin(a)))
    pts_l.append((t1u, t1z))
    for k in range(1, 9):
        a = math.pi / 2 * k / 8
        pts_l.append((t1u + (t2u - t1u) * (1 - math.cos(a)), t1z + (t2z - t1z) * math.sin(a)))
    R = mu - t2u
    crown = [(mu - R * math.cos(math.pi * k / 16), t2z + R * math.sin(math.pi * k / 16)) for k in range(17)]
    right_up = [(2 * mu - u, z) for u, z in pts_l]
    outline = _dedupe([(umin, zb), (umax, zb)] + right_up + list(reversed(crown)) + pts_l[::-1])
    holes = []
    gh = 4.0
    fl = floors(zb, eave, gh, 3.1)
    n_ax = c.n_ax or max(2, round(W / 1.6))
    axs = axes(umin, umax, n_ax)
    ground_floor(c, f, umin, umax, zb, gh, "brick", holes, n_ax, axs, "brick")
    for (z0, z1) in fl[1:]:
        for u in axs:
            holes.append(window(c, "round", u - 0.5, z0 + 0.8, 1.0, min(2.0, z1 - z0 - 1.0), 0.5, 0.18, wall="brick"))
        band(c, "glazed", umin, umax, z0 + 0.0, 0.16, 0.05)
    ge = max(fl[-1][1], eave)
    band(c, "glazed", umin, umax, ge - 0.1, 0.18, 0.06)

    def half_width(z):
        if z < t1z:
            t = (z - eave) / max(0.01, t1z - eave)
            return W / 2 - (t1u - umin) * 0.9 * (1 - math.sqrt(max(0.0, 1 - t * t)))
        if z < t2z:
            t = (z - t1z) / max(0.01, t2z - t1z)
            return mu - t1u - (t2u - t1u) * (1 - math.sqrt(max(0.0, 1 - t * t)))
        return max(0.0, math.sqrt(max(0.0, R * R - (z - t2z) ** 2)))

    # Blendenreihen
    rows = [(ge + 0.35, t1z - 0.35), (t1z + 0.35, t2z - 0.3)]
    for ri, (z0, z1) in enumerate(rows):
        h = z1 - z0
        if h < 1.4:
            continue
        hw = half_width(z1) - 0.35
        n = max(1, int(2 * hw / 0.95))
        nw = 2 * hw / n - 0.22
        if nw < 0.4:
            continue
        for k in range(n):
            x0 = mu - hw + k * (nw + 0.22) + 0.11
            P = shp("round", x0, z0, nw, h, nw / 2)
            holes.append(P)
            c.reveal("brick", P, 0.0, -0.16)
            inner = []
            if (k + ri) % 2 == 0 and h > 1.9:
                inner.append(window(c, "round", x0 + nw * 0.2, z0 + 0.35, nw * 0.6, h - 0.75, nw * 0.3, reveal=0.12,
                                    d0=-0.16, wall="brick", sill=False, curtain=False))
            c.poly_with_holes("brick", P, inner, d=-0.16, var=c.var + 0.1)
        band(c, "glazed", mu - half_width(z1 + 0.15), mu + half_width(z1 + 0.15), z1 + 0.1, 0.14, 0.05)
    oz = t2z + R * 0.35
    if R > 0.8:
        holes.append(window(c, "circle", mu - 0.32, oz - 0.32, 0.64, 0.64, wall="brick", sill=False, curtain=False))
    c.poly_with_holes("brick", outline, holes)
    c.outward_sides("brick", outline, 0.0, -0.45, edges=lambda p, q: min(p[1], q[1]) > eave - 0.3)
    contour = right_up + list(reversed(crown)) + pts_l[::-1]
    for p, q in zip(contour, contour[1:]):
        c.strip("glazed", p, q, [(-0.02, -0.45), (-0.02, 0.07), (0.12, 0.07), (0.12, -0.45)], caps=False)
    c.box("metal", mu - 0.025, mu + 0.025, t2z + R, t2z + R + 1.1, -0.05, 0.0, tint=(0.08, 0.08, 0.08))
    return outline


def style_putz_traufe(c, f, cl, rich=False, pediment=False):
    """Historistische Putzfassade (1870–1882), traufständig: Rustika, Faschen, Verdachungen, Kranzgesims."""
    rng = c.rng
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    outline = [(umin, zb), (umax, zb)] + [(u, z if GIEBEL_ZU and cl["gable"] else min(z, eave + 0.02)) for u, z in reversed(f["top"])]
    outline = _dedupe(outline)
    holes = []
    if c.eg or c.geschosse:
        gh, fl = floors_fit(c, zb, eave, 4.0, 3.35 if rich else 3.1, top_margin=0.6)
    else:
        gh = 4.0
        fl = floors(zb, eave, gh, 3.35 if rich else 3.1, top_margin=0.9)
    n_ax = c.n_ax or max(2, round(W / 1.75))
    axs = axes(umin, umax, n_ax)
    ground_floor(c, f, umin, umax, zb, gh, "plaster", holes, n_ax, axs, "plaster")
    for j, (z0, z1) in enumerate(fl[1:], start=1):
        last = j == len(fl) - 1
        fh = z1 - z0
        so = 0.85 if fh >= 2.6 else 0.22 * fh          # Brüstung
        wh = min(2.1 if j == 1 else 1.85, fh - 1.05) if fh >= 2.6 else 0.66 * fh
        if last and len(fl) > 3 and fh >= 2.6:
            wh = min(1.5, wh)
        for k, u in enumerate(axs):
            if not fits(f, u - 0.9, u + 0.9, z0 + so + wh + 0.8):
                continue
            holes.append(window(c, "rect", u - 0.55, z0 + so, 1.1, wh, wall="plaster", fasche=0.15))
            if j == 1 and fh >= 2.6 and (rich or rng.random() < 0.5):
                top = z0 + so + wh + 0.15
                if rich and k % 2 == 0:
                    # Dreiecksverdachung
                    for A, B in (((u - 0.82, top + 0.1), (u, top + 0.55)), ((u, top + 0.55), (u + 0.82, top + 0.1))):
                        c.strip("trim", A, B, [(0, -0.01), (0, 0.12), (0.1, 0.14), (0.12, -0.01)], caps=True)
                    c.box("trim", u - 0.82, u + 0.82, top, top + 0.1, -0.01, 0.14)
                else:
                    c.strip("trim", (u - 0.8, top), (u + 0.8, top),
                            [(0, -0.01), (0, 0.08), (0.06, 0.15), (0.16, 0.17), (0.16, -0.01)])
                    for cu in (u - 0.7, u + 0.62):
                        c.box("trim", cu, cu + 0.08, top - 0.3, top, -0.01, 0.1)
        # Gurtgesims
        for a, b in spans(f, z0 + 0.5):
            cornice(c, "trim", a, b, z0 - 0.02, 0.5 if j == 1 else 0.35)
        for a, b in spans(f, z0 + 1.0):
            band(c, "trim", a, b, z0 + 0.72, 0.1, 0.04)
    # Rustika im Erdgeschoss (Fugen im Shader), Sockel
    c.box("stone", umin, umax, zb - 0.3, zb + 0.55, -0.01, 0.05, tint=(0.42, 0.4, 0.37))
    # Ecklisenen mit Quaderung
    for u0 in (umin, umax - 0.3):
        z = zb + 0.55
        k = 0
        while z < eave - 0.6:
            hq = 0.42
            w_ = 0.3 if k % 2 == 0 else 0.2
            uu0 = u0 if u0 == umin else umax - w_
            c.box("trim", uu0, uu0 + w_, z + 0.02, z + hq - 0.02, -0.01, 0.045)
            z += hq
            k += 1
    # Kranzgesims mit Konsolen
    ce = eave - 0.45
    top_sp = spans(f, eave)
    for a, b in top_sp:
        cornice(c, "trim", a, b, ce, 1.45)
        for k in range(int((b - a) / 0.55)):
            u = a + 0.3 + k * 0.55
            if u > b - 0.3:
                break
            c.box("trim", u - 0.05, u + 0.05, ce - 0.22, ce + 0.02, -0.01, 0.22)
        # Dachrinne
        gutter(c, a, b, eave + 0.02, 0.5)
    for u in (umin + 0.25,) if rng.random() < 0.5 else (umax - 0.25,):
        downpipe(c, u, zb, eave)
    if pediment and W > 6:
        pw = min(W * 0.55, 7.0)
        mu = umin + W / 2
        tri = [(mu - pw / 2, eave + 0.05), (mu + pw / 2, eave + 0.05), (mu, eave + 0.05 + pw * 0.22)]
        c.poly_with_holes("plaster", tri, [], d=0.0)
        c.outward_sides("plaster", tri, 0.0, -0.6)
        c.strip("trim", tri[0], tri[2], [(0, -0.6), (0, 0.18), (0.14, 0.22), (0.2, -0.6)])
        c.strip("trim", tri[2], tri[1], [(0, -0.6), (0, 0.18), (0.14, 0.22), (0.2, -0.6)])
    c.poly_with_holes("plaster", outline, holes, flag=1.0)
    # Erdgeschoss als Rustika markieren: zweite Lage dicht davor ist zu teuer, Shader nutzt hb < gh
    return outline


def style_brick_traufe(c, f, cl):
    """Backsteinfassade traufständig: Segmentbogenfenster, glasierte Bänder, Zahnfries unter der Traufe."""
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    outline = _dedupe([(umin, zb), (umax, zb)] + [(u, z if GIEBEL_ZU and cl["gable"] else min(z, eave + 0.02)) for u, z in reversed(f["top"])])
    holes = []
    gh = 3.9
    fl = floors(zb, eave, gh, 3.1, top_margin=0.8)
    n_ax = c.n_ax or max(2, round(W / 1.7))
    axs = axes(umin, umax, n_ax)
    ground_floor(c, f, umin, umax, zb, gh, "brick", holes, n_ax, axs, "brick")
    for (z0, z1) in fl[1:]:
        wh = min(1.9, z1 - z0 - 1.1)
        for u in axs:
            if not fits(f, u - 0.9, u + 0.9, z0 + 0.9 + wh + 0.6):
                continue
            holes.append(window(c, "seg", u - 0.55, z0 + 0.9, 1.1, wh, 0.15, wall="brick"))
        for a, b in spans(f, z0 + 0.3):
            band(c, "glazed", a, b, z0 + 0.05, 0.12)
    ce = eave - 0.55
    for a, b in spans(f, eave):
        for k in range(int((b - a) / 0.3)):
            u = a + 0.1 + k * 0.3
            c.box("brick", u, u + 0.14, ce, ce + 0.18, -0.01, 0.07)
        c.box("brick", a, b, ce + 0.18, ce + 0.3, -0.01, 0.12)
        c.box("brick", a, b, ce + 0.3, ce + 0.42, -0.01, 0.18)
        gutter(c, a, b, eave + 0.02, 0.25)
    c.box("stone", umin, umax, zb - 0.3, zb + 0.45, -0.01, 0.05, tint=(0.3, 0.29, 0.28))
    downpipe(c, umax - 0.25 if c.rng.random() < 0.5 else umin + 0.25, zb, eave)
    c.poly_with_holes("brick", outline, holes)
    return outline


def style_tower(c, f, cl):
    """Turm von St. Johannis nach heutigem Foto: glatter Backsteinschaft, oben zwei Reihen mit vier Spitzbogen-
    Schallöffnungen und weißen Zierfriesen (Kreuzmuster), Giebel mit Maßwerk, Rosette und Uhr."""
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    outline = _dedupe([(umin, zb), (umax, zb)] + list(reversed(f["top"])))
    eave = cl["eave"]
    top = f["ztop"]
    holes = []
    mu = umin + W / 2
    west = c.main
    if west:
        holes.append(door(c, "point", mu - 1.5, zb + 0.2, 3.0, 5.5, 1.8, reveal=1.0, wall="brick",
                          col=lin((0.12, 0.16, 0.14)), steps=3))
        holes.append(window(c, "point", mu - 1.1, zb + 9.0, 2.2, 7.0, 1.6, reveal=0.6, wall="brick", curtain=False))

    def frieze(z, h=1.1):
        """Weißer Fries mit Kreuzmuster aus Backstein."""
        c.box("niche", umin + 0.2, umax - 0.2, z, z + h, -0.01, 0.04)
        n = int((W - 0.4) / 0.9)
        cw = (W - 0.4) / n
        for k in range(n):
            x0 = umin + 0.2 + k * cw
            for A, B in (((x0 + 0.12, z + 0.12), (x0 + cw - 0.12, z + h - 0.12)),
                         ((x0 + 0.12, z + h - 0.12), (x0 + cw - 0.12, z + 0.12))):
                c.strip("brick", A, B, [(-0.05, 0.04), (-0.05, 0.07), (0.05, 0.07), (0.05, 0.04)], caps=False)
        c.box("brick", umin + 0.1, umax - 0.1, z + h, z + h + 0.2, -0.01, 0.1)
        c.box("brick", umin + 0.1, umax - 0.1, z - 0.2, z, -0.01, 0.1)

    zA, zB = eave - 15.5, eave - 7.4
    for zr, hr in ((zA, 5.6), (zB, 5.8)):
        frieze(zr - 1.5)
        n = 4
        ow = 1.15
        gap = (W - n * ow) / (n + 1)
        for k in range(n):
            x0 = umin + gap + k * (ow + gap)
            P = shp("point", x0, zr, ow, hr, ow * 0.85)
            holes.append(P)
            c.reveal("brick", P, 0.0, -0.7)
            c.face("interior", [(x0, zr, -1.5), (x0 + ow, zr, -1.5), (x0 + ow, zr + hr, -1.5), (x0, zr + hr, -1.5)],
                   (0, 0, 1), var=0.0)
            zz = zr + 0.3
            while zz < zr + hr - 1.1:
                c.box("wood", x0, x0 + ow, zz, zz + 0.1, -0.7, -0.62, tint=lin((0.1, 0.08, 0.06)))
                zz += 0.32
            # weißer Rahmen um die Öffnung
            Q = shp("point", x0 - 0.12, zr - 0.12, ow + 0.24, hr + 0.24, ow * 0.95)
            c.poly_with_holes("niche", Q, [P], d=0.02)
    frieze(eave - 1.3, 0.9)
    # Giebel: weißes Maßwerkfeld, Rosette, Uhr
    apex_u = mu
    G = top - eave
    tri_in = [(umin + 1.0, eave + 0.3), (umax - 1.0, eave + 0.3), (mu, top - 1.6)]
    holes.append(tri_in)
    c.reveal("brick", tri_in, 0.0, -0.2)
    c.poly_with_holes("niche", tri_in, [], d=-0.2)
    cz = eave + G * 0.36
    rr = min(2.6, W * 0.18)
    ring = [(mu + rr * math.cos(2 * math.pi * k / 40), cz + rr * math.sin(2 * math.pi * k / 40)) for k in range(40)]
    c.poly_with_holes("brick", ring, [], d=-0.1, var=0.6)
    c.outward_sides("brick", ring, -0.2, -0.1)
    for k in range(16):
        a = 2 * math.pi * k / 16
        px, pz = mu + rr * 0.86 * math.cos(a), cz + rr * 0.86 * math.sin(a)
        pet = [(px + 0.28 * math.cos(2 * math.pi * j / 10), pz + 0.28 * math.sin(2 * math.pi * j / 10)) for j in range(10)]
        c.poly_with_holes("niche", pet, [], d=-0.07)
    dial = [(mu + rr * 0.62 * math.cos(2 * math.pi * k / 32), cz + rr * 0.62 * math.sin(2 * math.pi * k / 32))
            for k in range(32)]
    gold = lin((0.85, 0.65, 0.3))
    c.poly_with_holes("timber", dial, [], d=-0.05, tint=lin((0.03, 0.04, 0.06)))
    for k in range(12):
        a = 2 * math.pi * k / 12
        c.box("metal", mu + rr * 0.5 * math.cos(a) - 0.06, mu + rr * 0.5 * math.cos(a) + 0.06,
              cz + rr * 0.5 * math.sin(a) - 0.1, cz + rr * 0.5 * math.sin(a) + 0.1, -0.05, -0.03, tint=gold)
    c.box("metal", mu - 0.04, mu + 0.04, cz, cz + rr * 0.42, -0.03, -0.01, tint=gold)
    c.box("metal", mu - 0.04, mu + rr * 0.3, cz - 0.04, cz + 0.04, -0.01, 0.01, tint=gold)
    # Vierpass über der Uhr
    qz = cz + rr + 1.6
    if qz + 1.0 < top - 2.0:
        for dx, dz in ((0.45, 0), (-0.45, 0), (0, 0.45), (0, -0.45)):
            pet = [(mu + dx + 0.5 * math.cos(2 * math.pi * j / 12), qz + dz + 0.5 * math.sin(2 * math.pi * j / 12))
                   for j in range(12)]
            c.poly_with_holes("niche", pet, [], d=-0.15)
    c.poly_with_holes("brick", outline, holes)
    c.outward_sides("brick", outline, 0.0, -1.0, edges=lambda p, q: min(p[1], q[1]) > eave - 0.5)
    for A, B in (((umin, eave), (apex_u, top)), ((apex_u, top), (umax, eave))):
        c.strip("stone", A, B, [(-0.05, -1.0), (-0.05, 0.08), (0.18, 0.08), (0.18, -1.0)], tint=(0.4, 0.38, 0.35))
    return outline


def style_kirche(c, f, cl):
    """Backsteingotik der Hallenkirche: Strebepfeiler, hohe Spitzbogenfenster mit Maßwerk und Bleiverglasung,
    Sockel, glasierter Fries unter der Traufe, weiße Blendnischen in den Giebeln."""
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    outline = _dedupe([(umin, zb), (umax, zb)] + list(reversed(f["top"])))
    holes = []
    lead = lin((0.03, 0.03, 0.035))
    nb = max(1, round(W / 7.2))
    bw = W / nb
    wins = []  # (u0, u1, Oberkante) der Fenster, damit die Giebelnischen darüber bleiben
    # Fenster je Joch
    for i in range(nb):
        uc = umin + (i + 0.5) * bw
        ww = min(2.9, bw - 2.0)
        if ww < 1.2:
            continue
        ztop = min(FA.profile_at(f["top"], uc + t * ww * 0.7) for t in (-1, -0.5, 0, 0.5, 1)) - 1.6
        z0 = zb + 3.0
        h = min(ztop - z0, 15.0)
        if h < 4.0:
            continue
        rise = ww * 0.75
        P = shp("point", uc - ww / 2, z0, ww, h, rise)
        # abgetrepptes Gewände: äußerer Rücksprung in Backstein, dann das Fenster
        Q = shp("point", uc - ww / 2 - 0.25, z0 - 0.1, ww + 0.5, h + 0.35, rise + 0.3)
        holes.append(Q)
        wins.append((uc - ww / 2 - 0.3, uc + ww / 2 + 0.3, z0 + h + 0.25))
        c.reveal("brick", Q, 0.0, -0.25)
        c.poly_with_holes("brick", Q, [P], d=-0.25)
        c.reveal("brick", P, -0.25, -0.65)
        fd = -0.65
        c.poly_with_holes("glass", P, [], d=fd, var=0.15 + 0.1 * c.rng.random())
        c.face("interior", [(uc - ww, z0, fd - 2.0), (uc + ww, z0, fd - 2.0), (uc + ww, z0 + h, fd - 2.0),
                            (uc - ww, z0 + h, fd - 2.0)], (0, 0, 1), var=0.05)
        zs = z0 + h - rise
        # Maßwerk aus Sandstein: zwei Pfosten, Kreis im Bogen, Bleiruten
        for t in (-1 / 6, 1 / 6):
            uu = uc + t * ww
            c.box("stone", uu - 0.07, uu + 0.07, z0, zs + 0.15, fd - 0.02, fd + 0.12, tint=(0.62, 0.58, 0.52))
        rr = ww * 0.22
        ring_o = [(uc + rr * math.cos(2 * math.pi * k / 16), zs + rise * 0.45 + rr * math.sin(2 * math.pi * k / 16))
                  for k in range(16)]
        ring_i = [(uc + (rr - 0.1) * math.cos(2 * math.pi * k / 16), zs + rise * 0.45 + (rr - 0.1) * math.sin(2 * math.pi * k / 16))
                  for k in range(16)]
        c.poly_with_holes("stone", ring_o, [ring_i], d=fd + 0.1, tint=(0.62, 0.58, 0.52))
        z = z0 + 0.45
        while z < zs:
            c.box("frame", uc - ww / 2, uc + ww / 2, z, z + 0.025, fd + 0.005, fd + 0.02, tint=lead)
            z += 0.45
        c.box("stone", uc - ww / 2 - 0.3, uc + ww / 2 + 0.3, z0 - 0.25, z0 - 0.05, -0.1, 0.18,
              tint=(0.55, 0.52, 0.47))
    # Blendnischen im Giebelfeld (wo das Profil deutlich über die Traufe steigt)
    k = 0
    u = umin + 0.9
    while u < umax - 0.9:
        zt = FA.profile_at(f["top"], u) - 1.0
        zt = min(zt, FA.profile_at(f["top"], u - 0.4) - 1.0, FA.profile_at(f["top"], u + 0.4) - 1.0)
        z0 = max([eave + 1.2] + [wt + 0.6 for a, b_, wt in wins if a - 0.45 < u < b_ + 0.45])
        if zt - z0 > 1.8:
            Pn = shp("point", u - 0.36, z0, 0.72, zt - z0, 0.5)
            holes.append(Pn)
            c.reveal("brick", Pn, 0.0, -0.16)
            c.poly_with_holes(c.niche_mat, Pn, [], d=-0.16)
        u += 1.25
        k += 1
    c.poly_with_holes("brick", outline, holes)
    # Strebepfeiler an den Jochgrenzen
    for i in range(nb + 1):
        uu = umin + i * bw
        uu = min(max(uu, umin + 0.6), umax - 0.6)
        zt = min(FA.profile_at(f["top"], uu), eave) - 1.8
        if zt - zb < 4:
            continue
        zm = zb + 0.55 * (zt - zb)
        c.box("brick", uu - 0.55, uu + 0.55, zb, zm, 0.0, 1.35, var=c.var + 0.05)
        c.box("brick", uu - 0.5, uu + 0.5, zm, zt, 0.0, 0.85, var=c.var + 0.05)
        c.strip("stone", (uu - 0.6, zm), (uu + 0.6, zm), [(0.0, 1.4), (0.0, 0.0), (0.5, 0.0), (0.5, 0.85)],
                tint=(0.55, 0.52, 0.47))
        c.strip("stone", (uu - 0.55, zt), (uu + 0.55, zt), [(0.0, 0.9), (0.0, 0.0), (0.9, 0.0)],
                tint=(0.55, 0.52, 0.47))
        c.box("stone", uu - 0.6, uu + 0.6, zb - 0.3, zb + 0.9, 0.0, 1.45, tint=(0.45, 0.43, 0.4))
    # Sockel und glasierter Fries unter der Traufe
    c.box("stone", umin, umax, zb - 0.3, zb + 0.9, -0.01, 0.12, tint=(0.45, 0.43, 0.4))
    for a, b in spans(f, eave):
        band(c, "glazed", a, b, eave - 1.1, 0.3, 0.06)
        band(c, "brick", a, b, eave - 0.35, 0.3, 0.14)
    return outline


def style_spitz(c, f, cl):
    """Schlichtes Putzhaus mit spitzem Giebel (Satteldach zur Straße), Faschen, Ortgangprofil."""
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    mu = umin + W / 2
    apex = max(cl["apex"], eave + 0.5 * W)
    outline = [(umin, zb), (umax, zb), (umax, eave), (mu, apex), (umin, eave)]
    holes = []
    gh = 3.8
    fl = floors(zb, eave, gh, 3.0, top_margin=0.4)
    n_ax = c.n_ax or max(2, round(W / 1.8))
    axs = axes(umin, umax, n_ax)
    ground_floor(c, f, umin, umax, zb, gh, "plaster", holes, n_ax, axs, "plaster")
    for (z0, z1) in fl[1:]:
        for u in axs:
            holes.append(window(c, "rect", u - 0.5, z0 + 0.8, 1.0, min(1.75, z1 - z0 - 1.0), wall="plaster",
                                fasche=0.12))
        band(c, "trim", umin, umax, z0 - 0.06, 0.12, 0.05)
    ge = max(fl[-1][1], eave)
    cornice(c, "trim", umin, umax, ge - 0.12, 0.6)
    # Giebel: Fensterreihen, solange sie unter die Dachschrägen passen
    gz = ge + 0.6
    while True:
        half = (apex - (gz + 1.75)) / (apex - eave) * W / 2  # halbe Breite des Giebels oberhalb des Fensters
        row = [u for u in axs if abs(u - mu) + 0.75 < half]
        if not row:
            if half > 0.6 and gz + 1.2 < apex - 0.6:
                holes.append(window(c, "rect", mu - 0.35, gz, 0.7, 1.0, wall="plaster", fasche=0.1))
            break
        for u in row:
            holes.append(window(c, "rect", u - 0.45, gz, 0.9, 1.4, wall="plaster", fasche=0.12))
        gz += 2.4
    c.poly_with_holes("plaster", outline, holes, flag=1.0)
    # Ortgang: weißes Profil entlang der Dachschrägen, Dach ragt leicht vor
    for A, B in (((umin - 0.15, eave - 0.1), (mu, apex + 0.12)), ((mu, apex + 0.12), (umax + 0.15, eave - 0.1))):
        c.strip("trim", A, B, [(-0.05, -0.3), (-0.05, 0.12), (0.12, 0.16), (0.16, -0.3)])
    c.box("stone", umin, umax, zb - 0.3, zb + 0.45, -0.01, 0.05, tint=(0.4, 0.39, 0.36))
    downpipe(c, umin + 0.15, zb, eave)
    return outline


def style_fachwerk(c, f, cl):
    """Fachwerk: Putzgefache hell, Hölzer dunkel, Geschosse vorkragend."""
    rng = c.rng
    umin, umax, zb = f["umin"], f["umax"], f["zb"]
    W = umax - umin
    eave = cl["eave"]
    gable = cl["gable"]
    apex = max(cl["apex"], eave + 0.45 * W) if gable else eave
    tim = c.timber_col
    holes = []
    gh = 3.6
    fl = floors(zb, eave, gh, 2.8, top_margin=0.3)
    n_ax = c.n_ax or max(2, round(W / 1.55))
    axs = axes(umin, umax, n_ax)
    # Erdgeschoss massiv verputzt
    gf_outline = [(umin, zb), (umax, zb), (umax, zb + gh), (umin, zb + gh)]
    gholes = []
    ground_floor(c, f, umin, umax, zb, gh, "plaster", gholes, n_ax, axs, "plaster")
    c.poly_with_holes("plaster", gf_outline, gholes)
    # Obergeschosse, je 0.25 m vorkragend
    d = 0.0
    for j, (z0, z1) in enumerate(fl[1:], start=1):
        d = 0.15 * j
        zt = min(z1, eave) if not gable else z1
        if z0 >= eave - 0.3 and not gable:
            break
        if not gable and (j == len(fl) - 1 or fl[j + 1][0] >= eave - 0.3):
            zt = eave  # oberstes Geschoss bis zur Traufe, sonst bleibt ein Spalt unter der Rinne
        ol = [(umin, z0), (umax, z0), (umax, zt), (umin, zt)]
        wh = []
        for u in axs:
            wh.append(window(c, "rect", u - 0.45, z0 + 0.8, 0.9, min(1.45, zt - z0 - 1.0), reveal=0.12, d0=d,
                             wall="plaster", fasche=0.0, sill=False, fcol=c.frame_col))
        c.poly_with_holes("plaster", ol, wh, d=d)
        c.box("plaster", umin, umax, z0 - 0.02, z0, 0.0, d)
        for uu, sg in ((umin, -1), (umax, 1)):
            c.face("plaster", [(uu, z0, 0.0), (uu, zt, 0.0), (uu, zt, d), (uu, z0, d)], (sg, 0, 0))
        # Hölzer
        tb = 0.18
        c.box("timber", umin, umax, z0, z0 + 0.2, d, d + 0.03, tint=tim)          # Schwelle
        c.box("timber", umin, umax, zt - 0.2, zt, d, d + 0.03, tint=tim)          # Rähm
        posts = sorted(set([umin + 0.09, umax - 0.09] + [u + s * 0.62 for u in axs for s in (-1, 1)]))
        for pu in posts:
            if umin + 0.05 < pu < umax - 0.05:
                c.box("timber", pu - tb / 2, pu + tb / 2, z0 + 0.2, zt - 0.2, d, d + 0.03, tint=tim)
        for u in axs:
            c.box("timber", u - 0.62, u + 0.62, z0 + 0.62, z0 + 0.76, d, d + 0.03, tint=tim)  # Brustriegel
        # Streben an den Enden
        for a, b in ((umin + 0.18, umin + 1.0), (umax - 0.18, umax - 1.0)):
            c.strip("timber", (a, z0 + 0.2), (b, zt - 0.2), [(-0.08, d), (-0.08, d + 0.03), (0.08, d + 0.03),
                                                              (0.08, d)], tint=tim, caps=False)
        # Balkenköpfe unter der Vorkragung
        for k in range(int(W / 0.9)):
            u = umin + 0.4 + k * 0.9
            c.box("timber", u - 0.09, u + 0.09, z0 - 0.22, z0, d - 0.15, d + 0.02, tint=tim)
    if gable:
        z0 = max(fl[-1][1], eave)
        mu = umin + W / 2
        tri = [(umin, z0), (umax, z0), (mu, apex)]
        gw = []
        if apex - z0 > 2.5:
            gw.append(window(c, "rect", mu - 0.4, z0 + 0.7, 0.8, 1.2, reveal=0.1, d0=d, wall="plaster", sill=False))
        c.poly_with_holes("plaster", tri, gw, d=d)
        c.outward_sides("plaster", tri, 0.0, d, edges=lambda p, q: True)
        for A, B in ((tri[0], tri[2]), (tri[2], tri[1])):
            c.strip("timber", A, B, [(-0.2, d), (-0.2, d + 0.04), (0.05, d + 0.04), (0.05, d - 0.3)], tint=tim)
        c.box("timber", umin, umax, z0, z0 + 0.2, d, d + 0.03, tint=tim)
        c.box("timber", mu - 0.09, mu + 0.09, z0 + 0.2, apex - 0.3, d, d + 0.03, tint=tim)
        return gf_outline
    for a, b in spans(f, eave):
        gutter(c, a, b, eave + 0.02, d + 0.3)
    return gf_outline


def gutter(c, u0, u1, z, d):
    ring = [(0.09 * math.cos(math.pi + math.pi * k / 6), 0.09 * math.sin(math.pi + math.pi * k / 6)) for k in range(7)]
    c.strip("metal", (u0, z - 0.02), (u1, z - 0.02), [(h, d + 0.09 + dd) for dd, h in ring], caps=False)


def downpipe(c, u, zb, eave):
    c.box("metal", u - 0.045, u + 0.045, zb + 0.1, eave - 0.1, 0.06, 0.15)
    for z in range(int(zb + 1.5), int(eave), 2):
        c.box("metal", u - 0.06, u + 0.06, z, z + 0.04, 0.0, 0.16)


def awning(c, u0, u1, z, depth=1.5, drop=0.65):
    """Markise aus gestreiftem Segeltuch mit Volant."""
    v = c.rng.random()
    n = max(2, int((u1 - u0) / 0.5))
    c.face("awning", [(u0, z, 0.05), (u1, z, 0.05), (u1, z - drop, depth), (u0, z - drop, depth)], (0, 1, 0.4), var=v)
    for k in range(n):
        a, b = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
        m = (a + b) / 2
        c.face("awning", [(a, z - drop, depth), (b, z - drop, depth), (m, z - drop - 0.28, depth)], (0, 0, 1), var=v)
    for u in (u0, u1):
        c.box("metal", u - 0.015, u + 0.015, z - drop - 0.02, z, 0.0, depth, tint=(0.05, 0.05, 0.05))


def sidewalk(c, f, k):
    """Bürgersteig aus Granitplatten mit Bordstein vor der Fassade."""
    u0, u1, zb = f["umin"] - 0.4, f["umax"] + 0.4, f["zb"]
    e = 0.002 * (k % 7)
    c.box("sidewalk", u0, u1, zb - 0.6, zb + 0.1 + e, -0.3, 1.75, var=c.rng.random())
    c.box("stone", u0, u1, zb - 0.6, zb + 0.12 + e, 1.75, 1.97, tint=lin((0.62, 0.62, 0.6)))


def _dedupe(pts):
    out = []
    for p in pts:
        if not out or abs(out[-1][0] - p[0]) + abs(out[-1][1] - p[1]) > 1e-3:
            out.append(p)
    if len(out) > 2 and abs(out[0][0] - out[-1][0]) + abs(out[0][1] - out[-1][1]) < 1e-3:
        out.pop()
    return out


# ---------------------------------------------------------------- Zuordnung Haus -> Stil (research/1890/02)
HAUS = {
    1: dict(stil="staffel", n=7, rich=True, sign="Zum Schütting", font="fraktur", niche="brick"),
    2: dict(stil="staffel", n=5),
    3: dict(stil="volute", sign="Bäckerei"),
    4: dict(stil="staffel", n=5),                     # Vorgänger (Neubau erst 1908)
    5: dict(stil="putz", gf="laden", sign="Manufacturwaaren"),  # Vorgänger, Nachkriegsbau heute
    6: dict(stil="staffel", n=7), 7: dict(stil="staffel", n=7),
    8: dict(stil="staffel", n=5, sign="Gastwirthschaft"),
    9: dict(stil="staffel", n=5, rich=True, sign="Hotel Wellenkamp", gf="wohn", wallsign=True),
    10: dict(stil="staffel", n=5, geschlaemmt=True, niche="white"),
    11: dict(stil="volute"),
    12: dict(stil="volute"),
    13: dict(stil="putz", sign="Colonialwaaren"),
    14: dict(stil="volute"), 15: dict(stil="staffel", n=5),   # Vorgänger (Neubau erst 1907)
    16: dict(stil="volute", sign="Uhrmacher"),
    17: dict(stil="putz", farbe=(0.93, 0.92, 0.88)),
    18: dict(stil="putz", gf="wohn"),
    19: dict(stil="fachwerk"),                               # Vorgänger (Neubau erst 1894)
    20: dict(stil="schweif"), 21: dict(stil="schweif"),
    22: dict(stil="schweif", sign="Branntweinbrennerei"),
    23: dict(stil="putz", rich=True, pediment=True, sign="Schuhwaaren", farbe=(0.94, 0.93, 0.9)),
    24: dict(stil="putz", sign="Eisenwaaren", farbe=(0.95, 0.94, 0.9)),
    25: dict(stil="putz", rich=True, gf="wohn", sign="Hotel", wallsign=True),
    26: dict(stil="putz"),
    # 27-29 nach Foto (Blick nach Osten auf St. Johannis): Sandkrug cremefarbener Volutengiebel mit 3 Achsen und
    # Schriftzug über dem Erdgeschoss, schmales weißes Spitzgiebelhaus, breites weißes Traufhaus mit Kranzgesims
    27: dict(stil="volute", gf="wohn", achsen=3, eg=4.4, geschosse=1, sign="Zum Sandkrug", wallsign=True,
             schild_z=3.75,
             farbe=(0.96, 0.91, 0.72)),
    28: dict(stil="spitz", achsen=2, gf="laden", farbe=(0.97, 0.97, 0.96)),
    29: dict(stil="putz", rich=True, achsen=3, gf="laden", eg=2.9, geschosse=3, sign="Tuchhandlung", farbe=(0.97, 0.96, 0.94)),
    # heute Flachdachbau; für 1890 angenommen: Backstein-Treppengiebel mit Satteldach (ohne Fotobeleg)
    30: dict(stil="staffel", n=5, satteldach=True, sign="Buchdruckerei"),
    31: dict(stil="putz"),
    32: dict(stil="staffel", n=5),                           # Vorgänger (Neubau erst 1909)
    33: dict(stil="putz", gf="wohn"),
    36: dict(stil="staffel", n=5, sign="Schmiede"), 37: dict(stil="staffel", n=5),
    38: dict(stil="putz", rich=True), 39: dict(stil="putz", rich=True),
    40: dict(stil="fachwerk"), 41: dict(stil="fachwerk"), 42: dict(stil="fachwerk"),
    43: dict(stil="putz"),
    44: dict(stil="staffel", n=5),
    46: dict(stil="staffel", n=5), 47: dict(stil="volute"),
    48: dict(stil="volute"),                                 # Nachkriegsbau heute
    49: dict(stil="staffel", n=5, sign="Tapeten"),           # Vorgänger (Neubau erst 1901)
    50: dict(stil="putz", rich=True, pediment=True),
    51: dict(stil="putz", sign="Weinhandlung"), 52: dict(stil="putz", rich=True, sign="Weinhandlung"),
    53: dict(stil="staffel", n=5),
    54: dict(stil="staffel", n=7, rich=True, sign="Apotheke", font="fraktur"),
}

PUTZ = [lin(c) for c in [(0.94, 0.93, 0.89), (0.95, 0.91, 0.78), (0.9, 0.85, 0.74), (0.93, 0.86, 0.66),
                         (0.88, 0.76, 0.58), (0.86, 0.72, 0.62), (0.8, 0.8, 0.78), (0.92, 0.88, 0.8),
                         (0.84, 0.82, 0.72), (0.9, 0.8, 0.66)]]
RAHMEN = [lin(c) for c in [(0.86, 0.84, 0.78)] * 5 + [(0.2, 0.13, 0.08), (0.12, 0.2, 0.14), (0.36, 0.12, 0.08)]]
TUEREN = [lin(c) for c in [(0.12, 0.22, 0.15), (0.24, 0.14, 0.08), (0.34, 0.1, 0.07), (0.1, 0.12, 0.16),
                           (0.18, 0.12, 0.08)]]
HOLZ = [lin(c) for c in [(0.17, 0.1, 0.06), (0.1, 0.07, 0.05), (0.28, 0.1, 0.06)]]


TOWER_ID = "DENILD8700002yTP"
TOWER_CORNERS = [(238.5, -13.0), (242.85, -27.75), (257.2, -23.6), (252.8, -8.6)]


def add_gable_roof(b, f, cl, pitch=0.62, max_depth=13.0):
    """Flachdach (Neubau) durch ein Satteldach mit Giebel zur Straße ersetzen: Dachflächen und Rückgiebel
    kommen in die LoD2-Daten, das Höhenprofil der Fassade bekommt die Giebelspitze."""
    fr = Fr(f)
    umin, umax = f["umin"], f["umax"]
    W = umax - umin
    eave = cl["eave"]
    H = pitch * W
    mid = (umin + umax) / 2
    # Tiefe: am weitesten hinten liegender Grundrisspunkt innerhalb der Fassadenbreite
    D = 6.0
    for k, p in b["s"]:
        if k != "ground":
            continue
        for q in p:
            u = q[0] * f["u"][0] + q[1] * f["u"][1]
            if umin - 0.5 <= u <= umax + 0.5:
                D = max(D, f["off"] - (q[0] * f["n"][0] + q[1] * f["n"][1]))
    D = min(D, max_depth)

    def P(u, z, d):
        v = fr.P(u, z, d)
        return [v.x, v.y, v.z]
    A0, A1, R0 = P(umin, eave, 0.25), P(umax, eave, 0.25), P(mid, eave + H, 0.25)
    B0, B1, R1 = P(umin, eave, -D), P(umax, eave, -D), P(mid, eave + H, -D)
    b["s"].append(["roof", [A0, R0, R1, B0]])
    b["s"].append(["roof", [A1, B1, R1, R0]])
    b["s"].append(["wall", [B1, B0, R1]])
    f["top"] = [(umin, eave), (mid, eave + H), (umax, eave)]
    return FA.classify(f)


def address_number(b):
    for a in b.get("addr", []):
        if a.startswith("Am Sande "):
            num = "".join(ch for ch in a[9:] if ch.isdigit())
            if num:
                return int(num)
    return None


def build(data, coll, mats, path, skip_ids=(), seed=1890, max_dist=55.0):
    """Baut alle Straßenfassaden. Gibt (ersetzte Wandpolygone als id()-Menge, Schilder, Objekte) zurück."""
    K = {k: Acc("Fassade_" + k) for k in mats}
    replaced = set()
    signs = []
    lanterns = []
    sel = FA.street_facades(data["buildings"], max_dist=max_dist, path=path)
    done = 0
    for b, f, cl in sel:
        if b["id"] in skip_ids:
            continue
        if cl["W"] < 3.5 or cl["apex"] - f["zb"] < 4.0:
            continue
        num = address_number(b)
        rng = random.Random(zlib.crc32(("%s|%.1f" % (b["id"], f["off"])).encode()) ^ seed)
        cfg = dict(HAUS.get(num, {})) if num else {}
        if cfg.get("satteldach") and not cl["gable"] and f["dist"] < 30:
            cl = add_gable_roof(b, f, cl)
        if not cfg:
            r = rng.random()
            if cl["gable"]:
                cfg = dict(stil="staffel" if r < 0.4 else ("schweif" if r < 0.7 else "volute"), n=5)
            else:
                cfg = dict(stil="putz" if r < 0.6 else "backstein")
        # Hauptfassade am Platz hat das Schild, Nebenfassaden nicht
        main = f["dist"] < 30
        stil = cfg["stil"]
        if stil == "spitz" and not cl["gable"]:
            stil = "putz"
        if stil == "staffel" and not cl["gable"]:
            stil = "backstein"
        if stil in ("volute", "schweif") and not cl["gable"]:
            stil = "putz"
        if stil == "staffel" and cl["W"] < 4.5:
            stil = "backstein"
        tint = rng.choice(PUTZ) if stil in ("putz", "volute", "fachwerk") else (1.0, 1.0, 1.0)
        if cfg.get("farbe"):
            tint = lin(cfg["farbe"])
        if cfg.get("geschlaemmt"):
            tint = lin((0.86, 0.8, 0.7))
        # Fassade auf die vorderste Flucht des Hauses setzen: LoD2 zerlegt Fronten in Streifen mit kleinen
        # Versätzen; läge die neue Fassade in der hinteren Ebene, ragten Seitenwand und Dachkante davor heraus
        ux_, uy_ = f["u"]
        u_all = [q[0] * ux_ + q[1] * uy_ for p in f["polys"] for q in p]
        front = f["off"]
        for k, p in b["s"]:
            if k != "wall" or len(p) < 3:
                continue
            offs = [q[0] * f["n"][0] + q[1] * f["n"][1] for q in p]
            us = [q[0] * ux_ + q[1] * uy_ for q in p]
            if (max(offs) - min(offs) < 0.15 and f["off"] < sum(offs) / len(offs) < f["off"] + 1.0
                    and min(us) > min(u_all) - 0.3 and max(us) < max(u_all) + 0.3):
                front = max(front, sum(offs) / len(offs))
        if front > f["off"] + 0.05:
            f = dict(f, off=front)
        c = Ctx(K, Fr(f), rng, tint, rng.random())
        c.frame_col = rng.choice(RAHMEN)
        c.door_col = rng.choice(TUEREN)
        c.timber_col = rng.choice(HOLZ)
        c.niche_mat = "niche" if cfg.get("niche", "white" if rng.random() < 0.55 else "brick") == "white" else "brick"
        c.sign = cfg.get("sign") if main else None
        c.gf = cfg.get("gf")
        c.n_ax = cfg.get("achsen")
        c.eg = cfg.get("eg")
        c.geschosse = cfg.get("geschosse")
        c.awning = main and f["n"][1] < -0.3 and rng.random() < 0.6  # Südseite des Platzes? Markise nur bei Sonne
        c.signs, c.awnings = [], []
        if stil == "staffel":
            style_staffel(c, f, cl, cfg.get("n", 5), cfg.get("rich", False))
        elif stil == "volute":
            style_volute(c, f, cl)
        elif stil == "fachwerk":
            style_fachwerk(c, f, cl)
        elif stil == "backstein":
            style_brick_traufe(c, f, cl)
        elif stil == "schweif":
            style_schweif(c, f, cl)
        elif stil == "spitz":
            style_spitz(c, f, cl)
        else:
            style_putz_traufe(c, f, cl, cfg.get("rich", False), cfg.get("pediment", False))
        if cfg.get("wallsign") and main and c.sign:
            zz = f["zb"] + cfg.get("schild_z", 4.0 + 3.1 + 0.25)
            c.signs.append((c.sign.upper(), (f["umin"] + f["umax"]) / 2, zz, 0.0, 0.42))
        for s in c.signs:
            if s[0]:
                signs.append((Fr(f), cfg.get("font", "antiqua"), *s))
        for (a0, a1, az) in c.awnings:
            awning(c, a0, a1, az)
        if f["dist"] < 45:
            sidewalk(c, f, done)
        if f["dist"] < 32 and cl["W"] > 5 and done % 3 == 0:
            p = c.fr.P((f["umin"] + f["umax"]) / 2, f["zb"] + 0.1, 2.25)
            lanterns.append((p, math.atan2(f["n"][1], f["n"][0])))
        # Schmale Wandteile, die weit über die Hauptwand der Gruppe ragen (z. B. hoher Hausteil hinter einem
        # niedrigen Ladenanbau in fast gleicher Flucht), baut der Stil nicht mit: die LoD2-Wand bleibt stehen,
        # 8 cm zurückgesetzt, sonst schaut man durch ein Loch ins dunkle Hausinnere.
        tx, ty = -f["n"][1], f["n"][0]

        def width_top(p):
            us = [q[0] * tx + q[1] * ty for q in p]
            return max(us) - min(us), max(q[2] for q in p)
        ref_top = max(f["polys"], key=lambda p: width_top(p)[0])
        ref_top = width_top(ref_top)[1]
        for p in f["polys"]:
            w_, t_ = width_top(p)
            if w_ < 3.5 and t_ > ref_top + 3.0:
                for i, q in enumerate(p):
                    p[i] = [q[0] - f["n"][0] * 0.08, q[1] - f["n"][1] * 0.08, q[2]]
                continue
            replaced.add(id(p))
        # Wandstreifen desselben Hauses in leicht versetzter Ebene (LoD2 zerlegt Fronten oft in Streifen):
        # liegen sie parallel, höchstens 1.5 m vor oder hinter der Fassade und innerhalb ihrer Breite und
        # Höhe, deckt die neue Fassade sie ab. Sonst stünde roher Backstein vor oder neben dem Giebel.
        u_lo = min(q[0] * tx + q[1] * ty for p in f["polys"] for q in p)
        u_hi = max(q[0] * tx + q[1] * ty for p in f["polys"] for q in p)
        z_hi = max(q[2] for p in f["polys"] for q in p)
        own = {id(p) for p in f["polys"]}
        for k, p in b["s"]:
            if k not in ("wall", "roof") or id(p) in own or len(p) < 3:
                continue
            offs = [q[0] * f["n"][0] + q[1] * f["n"][1] for q in p]
            us = [q[0] * tx + q[1] * ty for q in p]
            # vorspringende Bauteile (Erker, Zwerchhaus samt Dach) ganz vor der Fassadenebene: weg
            if (min(offs) > f["off"] - 0.05 and max(offs) < f["off"] + 2.0 and max(offs) > f["off"] + 0.1
                    and min(us) > u_lo - 0.3 and max(us) < u_hi + 0.3 and max(q[2] for q in p) < z_hi + 0.5):
                replaced.add(id(p))
                continue
            if k != "wall":
                continue
            ex, ey = p[1][0] - p[0][0], p[1][1] - p[0][1]
            if math.hypot(ex, ey) < 1e-3:
                ex, ey = p[2][0] - p[1][0], p[2][1] - p[1][1]
            L_ = math.hypot(ex, ey)
            if L_ < 1e-3 or abs(ex / L_ * tx + ey / L_ * ty) < 0.95:
                continue
            off_p = sum(q[0] * f["n"][0] + q[1] * f["n"][1] for q in p) / len(p)
            us = [q[0] * tx + q[1] * ty for q in p]
            if (abs(off_p - f["off"]) < 1.5 and min(us) > u_lo - 0.3 and max(us) < u_hi + 0.3
                    and max(q[2] for q in p) < z_hi + 0.5):
                replaced.add(id(p))
        done += 1
    # Turm von St. Johannis: quadratischer Schaft aus den LoD2-Ecken, Traufe 51 m, Giebel 69,7 m (Ortshöhen relativ)
    for b in data["buildings"]:
        if b["id"] != TOWER_ID:
            continue
        sq = TOWER_CORNERS
        cxs = sum(p[0] for p in sq) / 4; cys = sum(p[1] for p in sq) / 4
        zb = min(q[2] for k, p in b["s"] if k == "ground" for q in p)

        def inside(q, m=1.3):
            # Punkt im (vergrößerten) Turmquadrat?
            for i in range(4):
                (ax, ay), (bx, by) = sq[i], sq[(i + 1) % 4]
                ex, ey = bx - ax, by - ay
                L = math.hypot(ex, ey)
                nx, ny = ey / L, -ex / L
                if (nx * (cxs - ax) + ny * (cys - ay)) > 0:
                    nx, ny = -nx, -ny
                if nx * (q[0] - ax) + ny * (q[1] - ay) > m:
                    return False
            return True
        for k, p in b["s"]:
            if k == "wall" and all(inside(q) for q in p):
                replaced.add(id(p))
        for i in range(4):
            (ax, ay), (bx, by) = sq[i], sq[(i + 1) % 4]
            ex, ey = bx - ax, by - ay
            L = math.hypot(ex, ey)
            nx, ny = ey / L, -ex / L
            mx, my = (ax + bx) / 2, (ay + by) / 2
            if nx * (mx - cxs) + ny * (my - cys) < 0:
                nx, ny = -nx, -ny
            ux, uy = -ny, nx
            ua, ub = ax * ux + ay * uy, bx * ux + by * uy
            umin, umax = min(ua, ub), max(ua, ub)
            f = {"n": (nx, ny), "u": (ux, uy), "off": mx * nx + my * ny, "umin": umin, "umax": umax,
                 "top": [(umin, zb + 44.9), ((umin + umax) / 2, zb + 63.5), (umax, zb + 44.9)],
                 "bottom": [(umin, zb), (umax, zb)], "zb": zb, "ztop": zb + 63.5, "polys": []}
            cl = FA.classify(f)
            c = Ctx(K, Fr(f), random.Random(7 + i), (1, 1, 1), 0.3)
            c.frame_col, c.door_col, c.timber_col = RAHMEN[0], TUEREN[1], HOLZ[0]
            c.main = nx < -0.8   # Westseite zum Platz
            c.signs, c.awnings = [], []
            c.niche_mat = "niche"
            style_tower(c, f, cl)
    # Kirchenschiff von St. Johannis: alle Wände außer dem Turm, die am Boden stehen und nicht ganz abgewandt sind
    nk = 0
    for b in data["buildings"]:
        if b["id"] != TOWER_ID:
            continue
        zb = min(q[2] for k, p in b["s"] if k == "ground" for q in p)
        bb = {"id": b["id"], "s": [(k, p) for k, p in b["s"] if not (k == "wall" and id(p) in replaced)]}
        parts = []
        for f in FA.facades_of(bb, 4.0):
            # Lücken (z. B. wo der Turm steht) nicht überbauen: Fassade in zusammenhängende Stücke teilen
            ux, uy = f["u"]
            spans_ = sorted((min(q[0] * ux + q[1] * uy for q in p), max(q[0] * ux + q[1] * uy for q in p), p)
                            for p in f["polys"])
            groups, cur, end = [], [], -1e9
            for a, b_, p in spans_:
                if cur and a > end + 0.5:
                    groups.append(cur)
                    cur = []
                cur.append(p)
                end = max(end, b_) if len(cur) > 1 else b_
            if cur:
                groups.append(cur)
            for g in groups:
                uz = [[(q[0] * ux + q[1] * uy, q[2]) for q in p] for p in g]
                u0 = min(u for P_ in uz for u, _ in P_)
                u1 = max(u for P_ in uz for u, _ in P_)
                if u1 - u0 < 4.0:
                    continue
                bot = FA.envelope(uz, "bottom")
                parts.append(dict(f, umin=u0, umax=u1, top=FA.envelope(uz, "top"), bottom=bot,
                                  zb=min(z for _, z in bot), polys=g))
        for f in parts:
            if f["zb"] - zb > 1.5:
                continue
            um = 0.5 * (f["umin"] + f["umax"])
            cx = f["n"][0] * f["off"] + f["u"][0] * um
            cy = f["n"][1] * f["off"] + f["u"][1] * um
            dd, pp, _ = FA.nearest_on_path(cx, cy, path)
            if dd > 110:
                continue
            cl = FA.classify(f)
            c = Ctx(K, Fr(f), random.Random(zlib.crc32(("%.1f" % f["off"]).encode())), (1, 1, 1), 0.3)
            c.frame_col, c.door_col, c.timber_col = RAHMEN[0], TUEREN[1], HOLZ[0]
            c.signs, c.awnings = [], []
            c.niche_mat = "niche"
            style_kirche(c, f, cl)
            for p in f["polys"]:
                replaced.add(id(p))
            nk += 1
    print("Kirchenschiff: Wände gebaut", nk)
    objs = {k: K[k].to_object(mats[k], coll) for k in K}
    print("Baukasten: Fassaden gebaut", done, "| Flächen", sum(len(a.F) for a in K.values()),
          "| verworfene Öffnungen", Ctx.rejected)
    return replaced, signs, objs, lanterns
