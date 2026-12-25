"""Am Sande 2035 als Variante über denselben Gebäuden (build_scene.py -- --jahr 2035).

Häuser, Gelände, Kamera und Fahrlinie bleiben die von 1890, damit beide Fahrten Bild für Bild zusammenpassen.
Dieses Modul nimmt weg, was nur 1890 da war, und setzt das Zukunftsbild darüber
(research/2035/03-zukunftsbild-am-sande.md, drehbuch/02-fahrt-2035.md, Szene E3).

Querschnitt (seitlicher Abstand zur Platzachse in m, links positiv, Fahrtrichtung Osten):
  +16 Häuser | +13 Café | +7 Bäume und Beete | 0 freies Pflaster | -9 grüne Spur | -12.8 Wasserlauf | -16 Café | -18.5 Häuser

Riesenrad und Luftschiff aus der Vorlage sind bewusst weggelassen (Entscheidung vom 23.12.2026).

Vorlage: "Lüneburg 2045", Reinventing Society & Render Vision, CC BY-NC-SA 4.0. Diese Szene ist eine Ableitung davon.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

import bus_innen_2035
import fassaden as FK
import haeuser_2035

SPUR_B = 2.3            # halbe Breite der grünen Spur
WASSER = -3.75          # Mitte des Wasserlaufs, gemessen von der Mitte der Spur
PLATZ = (12.0, 172.0)   # Lauflänge, auf der der Platz umgestaltet wird
NUR_1890 = ("Insel", "Bordstein", "Anbindebalken", "Ringe", "Heu", "Traenkwasser", "Handkarren", "Schild_")
SOLAR_HAEUSER = {54, 52, 51, 50, 48, 46, 44, 11, 12, 16, 17, 22}
FENSTER = []            # (Fr, x0, z0, w, h) aller gebauten Fenster, gefüllt über fenster_merken()


def fenster_merken():
    """Vor fassaden.build aufrufen: merkt sich jedes Fenster, damit Blumenkästen genau darunter sitzen."""
    def turmschaft(c, f, cl):              # nur die glatte Wand; das Mauerwerk davor kommt aus haeuser_2035.turm()
        c.poly_with_holes("brick", [(f["umin"], f["zb"]), (f["umax"], f["zb"])] + list(reversed(f["top"])), [])
    FK.style_tower = turmschaft
    orig = FK.window

    def window(c, kind, x0, z0, w, h, *a, **kw):
        FENSTER.append((c.fr, x0, z0, w, h))
        return orig(c, kind, x0, z0, w, h, *a, **kw)
    FK.window = window


class Umbau:
    def __init__(self, S):
        self.S = S
        self.rng = random.Random(2035)
        self.coll = bpy.data.collections.new("Zukunft_2035")
        S["scene"].collection.children.link(self.coll)
        self.lin = S["lin"]
        self.materialien()

    # ------------------------------------------------------------ Hilfen
    def pt(self, s, lat, dz=0.0):
        x, y, ang = self.S["path_pt"](s, lat)
        return Vector((x, y, self.S["terrain_z"](x, y) - 0.05 + dz)), ang

    def spur(self, s):
        """Mitte der grünen Spur: die Kamera (Weg der Kutsche) fährt im rechten Fahrstreifen."""
        return self.S["lane_offset"](s) + 1.15

    def mat(self, name, rgb, rough=0.6, metallic=0.0, **kw):
        m = self.S["plain_material"](name, self.lin(rgb), rough)
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Metallic"].default_value = metallic
        for k, v in kw.items():
            b.inputs[k.replace("_", " ")].default_value = v
        return m

    def blatt(self, name, a, b):
        """Laub: zwei Grüntöne je Blatt, etwas Licht scheint durch."""
        m, nt, bsdf = self.S["node_mat"](name)
        g = nt.nodes.new("ShaderNodeNewGeometry")
        o = nt.nodes.new("ShaderNodeObjectInfo")
        f = self.S["mth"](nt, "FRACT", self.S["mth"](nt, "ADD", g.outputs["Random Per Island"], o.outputs["Random"]))
        nt.links.new(self.S["mix_rgb"](nt, f, (*self.lin(a), 1), (*self.lin(b), 1)), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.5
        tr = nt.nodes.new("ShaderNodeBsdfTranslucent")
        tr.inputs["Color"].default_value = (*self.lin(b), 1)
        mx = nt.nodes.new("ShaderNodeMixShader"); mx.inputs[0].default_value = 0.3
        out = [n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"][0]
        nt.links.new(bsdf.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
        nt.links.new(mx.outputs[0], out.inputs["Surface"])
        return m

    def materialien(self):
        M = self.M = {}
        M["laub"] = self.blatt("Z_Laub", (0.20, 0.34, 0.12), (0.42, 0.55, 0.20))
        M["ranke"] = self.blatt("Z_Ranke", (0.22, 0.38, 0.15), (0.45, 0.58, 0.24))
        M["lila"] = self.blatt("Z_Bluete_lila", (0.50, 0.34, 0.68), (0.74, 0.60, 0.84))
        M["rot"] = self.blatt("Z_Bluete_rot", (0.80, 0.18, 0.10), (0.96, 0.46, 0.22))
        M["weiss"] = self.blatt("Z_Bluete_weiss", (0.90, 0.88, 0.80), (0.96, 0.93, 0.88))
        M["rinde"] = self.mat("Z_Rinde", (0.34, 0.28, 0.22), 0.9)
        M["erde"] = self.mat("Z_Erde", (0.22, 0.16, 0.11), 1.0)
        M["trog"] = self.mat("Z_Trog", (0.27, 0.29, 0.29), 0.5, 0.4)
        M["kasten"] = self.mat("Z_Blumenkasten", (0.30, 0.30, 0.29), 0.6)
        M["stein"] = self.mat("Z_Betonstein", (0.62, 0.61, 0.58), 0.8)
        # Dächer 2035: frisch gedeckt, kräftigeres Ziegelrot als die verwitterten Pfannen von 1890
        nt = self.S["M_ROOF"].node_tree
        bsdf = nt.nodes["Principled BSDF"]
        alt = bsdf.inputs["Base Color"].links[0].from_socket
        satt = nt.nodes.new("ShaderNodeHueSaturation")
        satt.inputs["Saturation"].default_value = 1.45; satt.inputs["Value"].default_value = 0.85
        nt.links.new(alt, satt.inputs["Color"]); nt.links.new(satt.outputs["Color"], bsdf.inputs["Base Color"])
        M["weisslack"] = self.mat("Z_Weisslack", (0.90, 0.90, 0.88), 0.35)
        M["stahl"] = self.mat("Z_Stahl", (0.78, 0.79, 0.80), 0.16, 1.0)
        M["dunkel"] = self.mat("Z_Dunkel", (0.10, 0.11, 0.12), 0.45)
        M["holz"] = self.mat("Z_Holz", (0.62, 0.45, 0.29), 0.6)
        M["schirm_w"] = self.mat("Z_Schirm_weiss", (0.93, 0.91, 0.86), 0.9)
        M["schirm_g"] = self.mat("Z_Schirm_gelb", (0.93, 0.72, 0.16), 0.9)
        M["markierung"] = self.mat("Z_Markierung", (0.93, 0.94, 0.90), 0.6)
        M["led"] = self.mat("Z_LED", (0.3, 0.6, 1.0), 0.4)
        b = M["led"].node_tree.nodes["Principled BSDF"]
        b.inputs["Emission Color"].default_value = (0.1, 0.35, 1.0, 1); b.inputs["Emission Strength"].default_value = 2.5
        # grüne Spur: Farbasphalt mit feiner Körnung
        m, nt, bsdf = self.S["node_mat"]("Z_Gruene_Spur")
        n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.2; n.inputs["Detail"].default_value = 12
        nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], n.inputs["Vector"])
        nt.links.new(self.S["mix_rgb"](nt, n.outputs["Fac"], (*self.lin((0.42, 0.52, 0.43)), 1),
                                       (*self.lin((0.53, 0.63, 0.53)), 1)), bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.8
        M["spur"] = m
        # Wasser: klar über dunklem Grund, kleine Wellen, die mit der Zeit wandern
        m, nt, bsdf = self.S["node_mat"]("Z_Wasser")
        bsdf.inputs["Base Color"].default_value = (*self.lin((0.16, 0.32, 0.36)), 1)
        bsdf.inputs["Roughness"].default_value = 0.04
        # UV: u = Meter entlang des Laufs. Wellen und Schaum wandern mit der Strömung, 0,8 m/s nach Westen
        uv = nt.nodes.new("ShaderNodeUVMap").outputs["UV"]
        def fluss(tempo, sx, sy, detail):
            q = nt.nodes.new("ShaderNodeMapping"); nt.links.new(uv, q.inputs["Vector"])
            q.inputs["Scale"].default_value = (sx, sy, 1)
            q.inputs["Location"].driver_add("default_value", 0).driver.expression = "frame / %g * %g" % (self.S["FPS"], tempo * sx)
            r = nt.nodes.new("ShaderNodeTexNoise"); r.noise_dimensions = "4D"; r.inputs["Scale"].default_value = 1.0; r.inputs["Detail"].default_value = detail
            r.inputs["W"].driver_add("default_value").driver.expression = "frame / %g * 0.35" % self.S["FPS"]
            nt.links.new(q.outputs["Vector"], r.inputs["Vector"])
            return r.outputs["Fac"]
        welle = self.S["mth"](nt, "ADD", fluss(0.8, 2.2, 5.0, 3), self.S["mth"](nt, "MULTIPLY", fluss(1.1, 7.0, 12.0, 2), 0.4))
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.07
        nt.links.new(welle, bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
        schaum = self.S["mth"](nt, "MULTIPLY", self.S["mth"](nt, "SUBTRACT", fluss(0.8, 0.9, 6.5, 6), 0.60), 7.0); schaum.node.use_clamp = True
        nt.links.new(self.S["mix_rgb"](nt, schaum, (*self.lin((0.16, 0.32, 0.36)), 1), (*self.lin((0.86, 0.92, 0.93)), 1)), bsdf.inputs["Base Color"])
        M["wasser"] = m
        # Solarmodul: 6 x 10 dunkelblaue Zellen mit gebrochenen Ecken, feine Leiterbahnen, Glas darüber (UV in Metern je Modul)
        m, nt, bsdf = self.S["node_mat"]("Z_Solarmodul")
        T = lambda op, *a: self.S["mth"](nt, op, *a)
        uv = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeUVMap").outputs["UV"], uv.inputs[0])
        zx, zy = T("DIVIDE", T("SUBTRACT", uv.outputs["X"], 0.034), 0.177), T("DIVIDE", T("SUBTRACT", uv.outputs["Y"], 0.03), 0.17)
        fx, fy = T("ABSOLUTE", T("SUBTRACT", T("FRACT", zx), 0.5)), T("ABSOLUTE", T("SUBTRACT", T("FRACT", zy), 0.5))
        fuge = T("MAXIMUM", T("GREATER_THAN", T("MAXIMUM", fx, fy), 0.484), T("GREATER_THAN", T("ADD", fx, fy), 0.90))
        aussen = T("MAXIMUM", T("MAXIMUM", T("LESS_THAN", zx, 0.0), T("GREATER_THAN", zx, 6.0)), T("MAXIMUM", T("LESS_THAN", zy, 0.0), T("GREATER_THAN", zy, 10.0)))
        rahmen = T("MAXIMUM", T("GREATER_THAN", T("ABSOLUTE", T("SUBTRACT", uv.outputs["X"], 0.565)), 0.545), T("GREATER_THAN", T("ABSOLUTE", T("SUBTRACT", uv.outputs["Y"], 0.88)), 0.86))
        bahn = T("LESS_THAN", T("ABSOLUTE", T("SUBTRACT", T("FRACT", T("MULTIPLY", zx, 5.0)), 0.5)), 0.045)
        kz = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(T("FLOOR", zx), kz.inputs[0]); nt.links.new(T("FLOOR", zy), kz.inputs[1])
        nt.links.new(nt.nodes.new("ShaderNodeNewGeometry").outputs["Random Per Island"], kz.inputs[2])
        rausch = nt.nodes.new("ShaderNodeTexWhiteNoise"); nt.links.new(kz.outputs[0], rausch.inputs["Vector"])
        farbe = self.S["mix_rgb"](nt, rausch.outputs["Value"], (*self.lin((0.05, 0.09, 0.20)), 1), (*self.lin((0.08, 0.14, 0.29)), 1))
        farbe = self.S["mix_rgb"](nt, T("MULTIPLY", bahn, 0.45), farbe, (*self.lin((0.62, 0.66, 0.72)), 1))
        farbe = self.S["mix_rgb"](nt, T("MAXIMUM", fuge, aussen), farbe, (*self.lin((0.36, 0.41, 0.48)), 1))
        farbe = self.S["mix_rgb"](nt, rahmen, farbe, (*self.lin((0.74, 0.75, 0.77)), 1))
        nt.links.new(farbe, bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.35
        bsdf.inputs["Coat Weight"].default_value = 1.0; bsdf.inputs["Coat Roughness"].default_value = 0.03
        M["solar"] = m
        M["alu"] = self.mat("Z_Alu", (0.72, 0.73, 0.75), 0.35, 0.9)
        m, nt, bsdf = self.S["node_mat"]("Z_Glas")
        bsdf.inputs["Base Color"].default_value = (0.9, 0.97, 0.95, 1); bsdf.inputs["Roughness"].default_value = 0.02
        bsdf.inputs["Transmission Weight"].default_value = 1.0; bsdf.inputs["Thin Wall"].default_value = True
        M["glas"] = m

    def mesh(self, name, V, F, mat, uv=None, smooth=False, coll=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(v) for v in V], [], F)
        if uv:
            l = me.uv_layers.new(name="UVMap")
            for i, lp in enumerate(me.loops):
                l.data[i].uv = uv[lp.vertex_index]
        me.materials.append(mat)
        if smooth:
            me.shade_smooth()
        o = bpy.data.objects.new(name, me)
        (coll or self.coll).objects.link(o)
        return o

    def quader(self, L, mitte, ang, a, b, z0, z1):
        """Quader an die Liste L=(V, F): a, b halbe Kanten längs und quer."""
        V, F = L
        i = len(V)
        ca, sa = math.cos(ang), math.sin(ang)
        for z in (z0, z1):
            for u, v in ((-a, -b), (a, -b), (a, b), (-a, b)):
                V.append(Vector((mitte.x + u * ca - v * sa, mitte.y + u * sa + v * ca, mitte.z + z)))
        F += [(i + 3, i + 2, i + 1, i), (i + 4, i + 5, i + 6, i + 7)]
        F += [(i + k, i + (k + 1) % 4, i + 4 + (k + 1) % 4, i + 4 + k) for k in range(4)]

    def rohr(self, L, P, r, seg=8, zu=False):
        """Rohr entlang der Punkte P."""
        V, F = L
        i0, n = len(V), len(P)
        for k, p in enumerate(P):
            p = Vector(p)
            t = (Vector(P[(k + 1) % n if zu else min(k + 1, n - 1)]) - Vector(P[k - 1 if zu or k else 0])).normalized()
            a = t.cross(Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))).normalized()
            b = t.cross(a)
            rk = r[k] if isinstance(r, (list, tuple)) else r
            V += [p + (a * math.cos(2 * math.pi * j / seg) + b * math.sin(2 * math.pi * j / seg)) * rk for j in range(seg)]
        for k in range(n if zu else n - 1):
            k2 = (k + 1) % n
            F += [(i0 + k * seg + j, i0 + k * seg + (j + 1) % seg, i0 + k2 * seg + (j + 1) % seg, i0 + k2 * seg + j)
                  for j in range(seg)]

    def blaetter(self, L, mitte, radius, n, gr, stauch=(1, 1, 1), hohl=0.5):
        """n Blätter als kleine geknickte Vierecke in einem Ellipsoid."""
        V, F = L
        r = self.rng
        for _ in range(n):
            d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * (hohl + (1 - hohl) * r.random()) * radius
            p = Vector(mitte) + Vector((d.x * stauch[0], d.y * stauch[1], d.z * stauch[2]))
            a = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, .6))).normalized()
            b = a.cross(Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1)))).normalized()
            g = gr * r.uniform(0.7, 1.3)
            i = len(V)
            V += [p - a * g, p + b * g * 0.45, p + a * g, p - b * g * 0.45]
            F.append((i, i + 1, i + 2, i + 3))

    def vorlage(self, name, teile):
        c = bpy.data.collections.new("Z_Vorlage_" + name)
        for k, (L, mat, smooth) in enumerate(teile):
            self.mesh("%s_%d" % (name, k), L[0], L[1], mat, smooth=smooth, coll=c)
        return c

    def setze(self, vorlage, p, ang=0.0, s=1.0, name="Z"):
        e = bpy.data.objects.new(name, None)
        e.instance_type = "COLLECTION"; e.instance_collection = vorlage
        e.location = p; e.rotation_euler = (0, 0, ang); e.scale = (s, s, s)
        self.coll.objects.link(e)
        return e

    # ------------------------------------------------------------ 1890 abräumen
    def abraeumen(self):
        rig = self.S["rig"]
        weg = [o for o in bpy.data.objects if o.name.startswith(NUR_1890)]
        weg += [o for o in rig.children_recursive if o.type != "CAMERA"]
        for o in set(weg):
            bpy.data.objects.remove(o, do_unlink=True)

    # ------------------------------------------------------------ Boden
    def band_mesh(self, name, s0, s1, lat0, lat1, dz, mat, ds=0.5, auf_spur=False):
        V, F, n = [], [], int((s1 - s0) / ds) + 1
        for i in range(n):
            s = s0 + (s1 - s0) * i / (n - 1)
            for q in (lat0, lat1):
                V.append(self.pt(s, self.spur(s) + q, dz)[0])
        # quer waagerecht, sonst kippt das Band mit dem Gelände
        for i in range(n):
            z = max(V[2 * i].z, V[2 * i + 1].z)
            if auf_spur:                  # Markierung auf die Höhe der Spur heben
                s = s0 + (s1 - s0) * i / (n - 1)
                z = max(self.pt(s, self.spur(s) + q, dz)[0].z for q in (-SPUR_B, SPUR_B))
            V[2 * i].z = V[2 * i + 1].z = z
        F = [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) if lat1 > lat0 else (2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)
             for i in range(n - 1)]
        return self.mesh(name, V, F, mat, [(s0 + (s1 - s0) * (k // 2) / (n - 1), (lat0, lat1)[k % 2]) for k in range(2 * n)])

    def boden(self):
        B = SPUR_B
        o = self.band_mesh("Z_Spur", 6, 205, -B, B, 0.075, self.M["spur"])
        md = o.modifiers.new("Dicke", "SOLIDIFY"); md.thickness = 0.4; md.offset = -1.0
        for q in (-B, B - 0.12):
            self.band_mesh("Z_Rand", 6, 205, q, q + 0.12, 0.085, self.M["markierung"], auf_spur=True)
        s = 8.0
        while s < 203:
            self.band_mesh("Z_Mitte", s, s + 2.5, -0.06, 0.06, 0.085, self.M["markierung"], auf_spur=True)
            s += 5.0
        for s in range(16, 200, 26):      # Zeichen "e" auf beiden Fahrstreifen
            for seite, dreh in ((-1.15, 0.0), (1.15, math.pi)):
                cu = bpy.data.curves.new("Z_e", "FONT"); cu.body = "e"; cu.size = 2.0
                cu.align_x = cu.align_y = "CENTER"
                cu.materials.append(self.M["markierung"])
                o = bpy.data.objects.new("Z_e", cu); self.coll.objects.link(o)
                p, a = self.pt(s, self.spur(s) + seite, 0.1)
                p.z = max(self.pt(s, self.spur(s) + q)[0].z for q in (-B, B)) + 0.09
                o.location = p; o.rotation_euler = (0, 0, a - math.pi / 2 + dreh)

    def wasserlauf(self):
        a, b = PLATZ[0], PLATZ[1] - 4
        self.band_mesh("Z_Wasser", a, b, WASSER - 0.62, WASSER + 0.62, 0.12, self.M["wasser"])
        blatt = self.mesh("Z_Treibgut_0", [(-.07, 0, 0), (0, -.035, .01), (.07, 0, 0), (0, .035, .01)], [(0, 1, 2, 3)], self.M["lila"])
        for k in range(46):               # Blütenblätter treiben mit der Strömung nach Westen
            o = blatt if k == 0 else blatt.copy()
            if k:
                o.data = blatt.data.copy() if k < 3 else o.data; self.coll.objects.link(o)
                if k < 3:
                    o.data.materials[0] = self.M[("rot", "weiss")[k - 1]]
            q = WASSER + self.rng.uniform(-.5, .5)
            self.fahrt(o, a + 2 + k * 5.4, lambda s, q=q: self.spur(s) + q, -0.8, 0.135, ab=a + 0.5)
        L = ([], [])
        s = a
        while s < b - 0.1:                # Einfassung aus Betonstein
            for q in (WASSER - 0.75, WASSER + 0.75):
                p0, _ = self.pt(s, self.spur(s) + q); p1, _ = self.pt(s + 2, self.spur(s + 2) + q)
                self.quader(L, (p0 + p1) / 2, math.atan2(p1.y - p0.y, p1.x - p0.x), (p1 - p0).length / 2, 0.14, -0.2, 0.26)
            s += 2
        self.mesh("Z_Rinne", *L, self.M["stein"])
        D, G = ([], []), ([], [])
        for s in range(int(a) + 8, int(b) - 4, 21):   # flache Bogenbrücken mit Geländer
            m, ang = self.pt(s, self.spur(s) + WASSER)
            quer = Vector((-math.sin(ang), math.cos(ang), 0)); laengs = Vector((math.cos(ang), math.sin(ang), 0))
            bogen = [m + quer * (u * 1.25) + Vector((0, 0, 0.12 + 0.36 * (1 - u * u))) for u in [k / 6 - 1 for k in range(13)]]
            for p, q in zip(bogen, bogen[1:]):
                i = len(D[0])
                D[0].extend([p - laengs * 0.8, p + laengs * 0.8, q + laengs * 0.8, q - laengs * 0.8])
                D[1].append((i, i + 1, i + 2, i + 3))
            for sg in (-0.8, 0.8):
                self.rohr(G, [p + laengs * sg + Vector((0, 0, 0.75 * math.sin(math.pi * k / 12))) for k, p in enumerate(bogen)], 0.03)
        o = self.mesh("Z_Bruecken", *D, self.M["holz"])
        md = o.modifiers.new("Dicke", "SOLIDIFY"); md.thickness = 0.08
        self.mesh("Z_Gelaender", *G, self.M["weisslack"], smooth=True)

    # ------------------------------------------------------------ Pflanzen
    def pflanzen_vorlagen(self):
        self.baeume = []
        for k in range(3):
            St, La = ([], []), ([], [])
            for j in range(3):
                a = 2.1 * j + k
                top = (0.8 * math.cos(a), 0.8 * math.sin(a), 2.6 + 0.3 * j)
                self.rohr(St, [(0.1 * math.cos(a), 0.1 * math.sin(a), 0), (0.35 * math.cos(a), 0.35 * math.sin(a), 1.4), top],
                          [0.09, 0.07, 0.03])
            for _ in range(20):
                a, q = self.rng.uniform(0, 6.28), self.rng.uniform(0, 1.35)
                self.blaetter(La, (q * math.cos(a), q * math.sin(a), self.rng.uniform(2.4, 4.6)), 0.85, 420, 0.085, hohl=0.35)
            self.baeume.append(self.vorlage("Baum%d" % k, [(St, self.M["rinde"], True), (La, self.M["laub"], False)]))
        # Platzbäume: ein Stamm, Äste und eine breite Krone ab 2,9 m, darunter Schatten für Tische und Bänke. 7 m hoch, 5,5 m breit
        self.platzbaeume = []
        for k in range(3):
            St, La, r = ([], []), ([], []), self.rng
            self.rohr(St, [(0, 0, 0), (0.05, 0.02, 1.4), (0.0, 0.05, 2.7), (0.06, 0, 4.4), (0, 0, 5.8)], [0.17, 0.13, 0.115, 0.075, 0.02], 10)
            for j in range(9):
                a, z = 2.4 * j + k, 2.3 + 0.32 * j
                w = 2.1 - 0.12 * j
                sp = Vector((w * math.cos(a), w * math.sin(a), z + 1.35))
                self.rohr(St, [(0.02, 0.02, z), (0.5 * sp.x, 0.5 * sp.y, z + 0.5), sp], [0.075, 0.05, 0.018], 6)
                self.blaetter(La, sp, 0.95, 900, 0.075, (1.0, 1.0, 0.8), 0.25)
            for _ in range(26):
                a, z = r.uniform(0, 6.28), r.uniform(3.3, 6.4)
                w = r.uniform(0.5, 1.0) * 2.15 * math.sqrt(max(0.05, 1 - ((z - 4.5) / 2.3) ** 2))
                self.blaetter(La, (w * math.cos(a), w * math.sin(a), z), 0.8, 620, 0.075, (1.0, 1.0, 0.75), 0.3)
            self.platzbaeume.append(self.vorlage("Platzbaum%d" % k, [(St, self.M["rinde"], True), (La, self.M["laub"], False)]))
        self.stauden, self.buesche = [], []
        for bl in ("lila", "rot", "weiss"):
            G, B = ([], []), ([], [])
            self.blaetter(G, (0, 0, 0.18), 0.42, 320, 0.075, (1.0, 1.0, 0.7), 0.2)
            self.blaetter(B, (0, 0, 0.32), 0.40, 90, 0.04, (1.0, 1.0, 0.75), 0.7)
            self.stauden.append(self.vorlage("Staude_" + bl, [(G, self.M["laub"], False), (B, self.M[bl], False)]))
        self.haengend = []
        for bl in ("lila", "lila", "rot"):   # Blumenkasten 1 m: oben Blüten, unten hängende Ranken; +y zeigt nach außen
            G, B, K = ([], []), ([], []), ([], [])
            self.quader(K, Vector((0, 0.13, 0)), 0, 0.5, 0.11, -0.2, 0.0)
            for _ in range(10):
                u = self.rng.uniform(-0.5, 0.5)
                self.blaetter(G, (u, 0.2, -0.02), 0.2, 45, 0.055, hohl=0.1)
                self.blaetter(G, (u, 0.27, -0.28), 0.18, 30, 0.05, (0.7, 0.5, 1.5), 0.1)
                self.blaetter(B, (u, 0.2, 0.12), 0.15, 16, 0.035, hohl=0.4)
            self.haengend.append(self.vorlage("Kasten_%s_%d" % (bl, len(self.haengend)),
                                              [(G, self.M["ranke"], False), (B, self.M[bl], False), (K, self.M["kasten"], False)]))
        self.efeu = []
        for _ in range(3):
            G = ([], [])
            self.blaetter(G, (0, 0.08, 0), 0.55, 230, 0.07, (1.0, 0.16, 1.0), 0.0)
            self.efeu.append(self.vorlage("Efeu%d" % len(self.efeu), [(G, self.M["ranke"], False)]))
        self.wand = {}                       # flache Polster für begrünte Wände: Laub, Blauregen, Kletterrose
        for art, bl, n in (("laub", None, 0), ("blauregen", "lila", 46), ("rose", "weiss", 34)):
            for k in range(3):
                G, B = ([], []), ([], [])
                self.blaetter(G, (0, 0.10, 0), 0.42, 210, 0.062, (1.0, 0.22, 1.0), 0.0)
                self.blaetter(G, (0, 0.05, 0), 0.40, 70, 0.075, (1.0, 0.08, 1.0), 0.0)      # dichte hintere Lage
                if bl:
                    self.blaetter(B, (0, 0.17, -0.05), 0.34, n, 0.036, (1.0, 0.25, 1.1), 0.2)
                self.wand.setdefault(art, []).append(self.vorlage("Wand_%s_%d" % (art, k),
                                                     [(G, self.M["ranke"], False)] + ([(B, self.M[bl], False)] if bl else [])))

    def beet(self, T, E, s, lat, la, lb, h=0.42, baum=False):
        """Trog mit Erde, Stauden und auf Wunsch Bäumen."""
        m, ang = self.pt(s, lat)
        t = 0.05
        for u, v, a, b in ((0, lb, la, t), (0, -lb, la, t), (la, 0, t, lb), (-la, 0, t, lb)):
            q = m + Vector((u * math.cos(ang) - v * math.sin(ang), u * math.sin(ang) + v * math.cos(ang), 0))
            self.quader(T, q, ang, a, b, -0.2, h)
        self.quader(E, m, ang, la, lb, -0.2, h - 0.07)
        r, sorte = self.rng, self.rng.randrange(3)
        for _ in range(int(la * lb * 4 / 0.28)):
            u, v = r.uniform(-la + .2, la - .2), r.uniform(-lb + .2, lb - .2)
            q = m + Vector((u * math.cos(ang) - v * math.sin(ang), u * math.sin(ang) + v * math.cos(ang), h - 0.08))
            self.setze(self.stauden[sorte if r.random() < 0.65 else r.randrange(3)], q, r.uniform(0, 6.28), r.uniform(0.7, 1.25), "Z_Staude")
        if baum:
            n = max(1, int(la / 2.6))
            for k in range(n):
                u = (k + 0.5) / n * 2 * la - la
                self.setze(r.choice(self.platzbaeume), m + Vector((u * math.cos(ang), u * math.sin(ang), h - 0.1)),
                           r.uniform(0, 6.28), r.uniform(0.85, 1.1), "Z_Baum")

    def beete(self):
        T, E = ([], []), ([], [])
        # Vordergrund der Vorlage: dichte Beete links und rechts, schon ab dem Platzeingang
        for i, s in enumerate((13, 20.5, 28, 35.5, 43)):
            self.beet(T, E, s, 8.2 + (i % 2) * 0.8, 2.6, 0.95, baum=i % 2 == 1)
        for s in (12, 19, 26, 33, 40):
            self.beet(T, E, s, self.spur(s) + SPUR_B + 1.1, 1.9, 0.45)
        for i, s in enumerate((14, 22, 30, 38, 46, 53)):
            self.beet(T, E, s, self.spur(s) + WASSER - 1.75, 3.2, 0.6, baum=i % 3 == 2)
            self.beet(T, E, s + 2, -13.6 - (i % 2), 2.8, 1.0, baum=i % 2 == 0)
        for i, s in enumerate(range(52, 168, 9)):
            self.beet(T, E, s, 7.0 + (i % 2) * 1.0, 3.0, 0.9, baum=True)
        for i, s in enumerate(range(47, 168, 11)):       # niedriger Streifen links an der Spur
            self.beet(T, E, s, self.spur(s) + SPUR_B + 1.1, 2.4, 0.45)
        for i, s in enumerate(range(60, 166, 21)):       # rechts zwischen Wasser und Café
            self.beet(T, E, s, self.spur(s) + WASSER - 1.55, 3.0, 0.45, baum=i % 2 == 0)
        self.mesh("Z_Troege", *T, self.M["trog"]); self.mesh("Z_Erde", *E, self.M["erde"])

    def fassadengruen(self):
        """Blumenkästen unter den Obergeschossfenstern, Kletterpflanzen an einzelnen Häusern (reversibel, am Rankgitter)."""
        r, S = self.rng, self.S
        haus = {}
        for w in FENSTER:
            fr = w[0]
            haus.setdefault((round(fr.N.x, 2), round(fr.N.y, 2), round((fr.O).length, 1), round(fr.zb, 1)), []).append(w)
        n = polster = 0
        for key, ws in haus.items():
            fr = ws[0][0]
            p = fr.P(sum(w[1] for w in ws) / len(ws), fr.zb)
            s, lat = S["path_sl"](p.x, p.y)
            if not (12 < s < 200 and abs(lat) < 27) or p.x > 236:
                continue
            ang = math.atan2(fr.U.y, fr.U.x)
            if fr.U.cross(Vector((0, 0, 1))).dot(fr.N) > 0:   # +y der Vorlage soll nach außen zeigen
                ang += math.pi
            h = random.Random(str(key))
            sorte, dichte = h.randrange(3), h.choice((1.0, 1.0, 0.85, 0.7))
            zeilen = {}
            for w in ws:
                zeilen.setdefault(round(w[2] * 2), []).append(w)
            for zk, reihe in zeilen.items():
                if reihe[0][2] - fr.zb < 2.6 or h.random() > dichte:
                    continue
                for _, x0, z0, w, hh in reihe:
                    if w < 0.5 or hh < 0.8:
                        continue
                    e = self.setze(self.haengend[sorte], fr.P(x0 + w / 2, z0 - 0.02, 0.06), ang, 1.0, "Z_Blumenkasten")
                    e.scale = (w + 0.45, 1.35, 1.35)
                    n += 1
            polster += self.wandgruen(fr, ws, ang, h)
        print("2035: Blumenkästen", n, "Wandgrün", polster)

    def wandgruen(self, fr, ws, ang, h):
        """Begrünte Wand am Rankgerüst: wächst von unten in Bahnen hoch, Fenster und Türen bleiben frei.
        Der Zufall je Haus bestimmt Pflanze und Dichte, damit kein Haus dem anderen gleicht."""
        art = h.choice(("laub", "laub", "blauregen", "rose"))
        dichte = h.choice((0.75, 0.9, 1.0, 1.1))
        u0, u1 = min(w[1] for w in ws) - 0.6, max(w[1] + w[3] for w in ws) + 0.6
        oben = max(w[2] + w[4] for w in ws)
        bahnen = [(h.uniform(u0, u1), h.uniform(0.5, 1.0)) for _ in range(max(2, int((u1 - u0) / 3)))] + [(u0, 1.0), (u1, 0.9)]
        r, d, n = 0.42, 0.40, 0
        for j in range(int((oben - fr.zb) / d) + 1):
            z = fr.zb + 0.3 + j * d
            hoch = (z - fr.zb) / max(oben - fr.zb, 1)
            nah = [w for w in ws if w[2] + w[4] >= z - 0.3]        # nur so breit wie die Fenster darüber: bleibt im Giebel
            if not nah:
                break
            a, b = min(w[1] for w in nah) - 0.55, max(w[1] + w[3] for w in nah) + 0.55
            for i in range(int((b - a) / d) + 1):
                u = a + i * d + h.uniform(-.1, .1); zz = z + h.uniform(-.1, .1)
                wuchs = max((1 - abs(u - ub) / (0.5 + 2.6 * dichte)) * kraft for ub, kraft in bahnen)
                if z < fr.zb + 3.0:                                # Erdgeschoss: nur schmale Stämme, Schaufenster frei
                    wuchs = max((1 - abs(u - ub) / 0.6) * kraft for ub, kraft in bahnen[-2:])
                elif dichte > 0.5 and z < fr.zb + 3.6:
                    wuchs = 1.0                                    # geschlossenes Band über den Läden
                if wuchs < 0.18 + 0.45 * hoch * (1.1 - dichte) + h.uniform(-.12, .12):
                    continue
                if any(x0 - r * 0.72 < u < x0 + w + r * 0.72 and z0 - r * 0.4 < zz < z0 + hh + r * 0.72 for _, x0, z0, w, hh in ws):
                    continue
                e = self.setze(h.choice(self.wand[art if h.random() < 0.8 else "laub"]), fr.P(u, zz, 0.03), ang, h.uniform(0.85, 1.2), "Z_Wandgruen")
                n += 1
        return n

    # ------------------------------------------------------------ Dächer
    def solar(self):
        n, nrn = 0, set()
        for b in self.S["data"]["buildings"] + haeuser_2035.DAECHER:
            nr = FK.address_number(b)
            if nr not in SOLAR_HAEUSER or not any(a.startswith("Am Sande") for a in b.get("addr", [])):
                continue
            for kind, poly in b["s"]:
                if kind != "roof" or len(poly) < 3:
                    continue
                P = [Vector(q) for q in poly]
                if (P[0] - P[-1]).length < 1e-4:
                    P = P[:-1]
                N = Vector((0, 0, 0))
                for i in range(len(P)):
                    N += P[i].cross(P[(i + 1) % len(P)])
                fl = N.length / 2
                if fl < 22:
                    continue
                N.normalize()
                N = N if N.z > 0 else -N
                if N.z > 0.95:
                    continue
                c = sum(P, Vector()) / len(P)
                quer = Vector((0, 0, 1)).cross(N).normalized(); hoch = N.cross(quer)
                # Module 1,13 x 1,76 m mit Fuge, auf Schienen 9 cm über den Ziegeln, 0,9 m Abstand zu First, Traufe und Graten
                U = [((q - c).dot(quer), (q - c).dot(hoch)) for q in P]
                bx, by = 1.15, 1.78
                u0, u1, v0, v1 = min(u for u, _ in U), max(u for u, _ in U), min(v for _, v in U), max(v for _, v in U)
                nx, ny = int((u1 - u0 - 1.2) / bx), int((v1 - v0 - 1.4) / by)
                ax, ay = (u0 + u1 - nx * bx) / 2, (v0 + v1 - ny * by) / 2
                V, F, uv, R = [], [], [], ([], [])
                for j in range(ny):
                    belegt = []
                    for i in range(nx):
                        e0, e1, g0, g1 = ax + i * bx + 0.01, ax + (i + 1) * bx - 0.01, ay + j * by + 0.01, ay + (j + 1) * by - 0.01
                        E = [(e0, g0), (e1, g0), (e1, g1), (e0, g1)]
                        if not all(FK._inside(e, U, 0.6) for e in E):
                            continue
                        belegt += [e0, e1]
                        k = len(V)
                        for h in (0.13, 0.09):
                            V += [c + quer * u + hoch * v + N * h for u, v in E]
                            uv += [(0, 0), (1.13, 0), (1.13, 1.76), (0, 1.76)]
                        F += [(k, k + 1, k + 2, k + 3)] + [(k + q, k + 4 + q, k + 4 + (q + 1) % 4, k + (q + 1) % 4) for q in range(4)]
                    for q in (0.4, 1.36) if belegt else ():
                        v = ay + j * by + q
                        self.rohr(R, [c + quer * (min(belegt) - 0.08) + hoch * v + N * 0.06, c + quer * (max(belegt) + 0.08) + hoch * v + N * 0.06], 0.025, 4)
                if not F:
                    continue
                o = self.mesh("Z_Solarmodule", V, F, self.M["solar"], uv); nrn.add(nr)
                o.data.materials.append(self.M["alu"])
                for f in o.data.polygons:
                    f.material_index = 0 if f.index % 5 == 0 else 1
                self.mesh("Z_Solarschienen", *R, self.M["alu"])
                n += 1
        print("2035: Solarflächen", n, "auf Häusern", sorted(nrn))

    # ------------------------------------------------------------ Aufenthalt
    def moebel(self):
        M, r = self.M, self.rng
        schirme = []
        self.tische, self.liegen = [], []
        for name, mat in (("weiss", "schirm_w"), ("gelb", "schirm_g")):
            St, Tu = ([], []), ([], [])
            self.rohr(St, [(0, 0, 0), (0, 0, 2.95)], 0.035)
            self.quader(St, Vector((0, 0, 0)), 0, 0.35, 0.35, 0, 0.08)
            V = [(0, 0, 3.0)] + [(1.75 * math.cos(math.pi / 4 * k), 1.75 * math.sin(math.pi / 4 * k), 2.45) for k in range(8)]
            V += [(x, y, z - 0.2) for x, y, z in V[1:]]
            F = [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)] + [(1 + k, 9 + k, 9 + (k + 1) % 8, 1 + (k + 1) % 8) for k in range(8)]
            schirme.append(self.vorlage("Schirm_" + name, [(St, M["dunkel"], False), ((V, F), M[mat], False)]))
        Ti, Tb = ([], []), ([], [])
        self.rohr(Ti, [(0, 0, 0), (0, 0, 0.72)], 0.03); self.quader(Ti, Vector((0, 0, 0)), 0, .22, .22, 0, .03)
        self.rohr(Tb, [(0, 0, 0.70), (0, 0, 0.702), (0, 0, 0.74), (0, 0, 0.742)], [0.001, 0.4, 0.4, 0.001], 24)
        for a in (0.3, 2.4, 4.5):
            c = Vector((0.75 * math.cos(a), 0.75 * math.sin(a), 0))
            self.quader(Tb, c, a, 0.21, 0.21, 0.43, 0.47)
            self.quader(Tb, c * 1.28, a, 0.02, 0.21, 0.47, 0.88)
            for u, v in ((-.18, -.18), (.18, -.18), (.18, .18), (-.18, .18)):
                q = c + Vector((u * math.cos(a) - v * math.sin(a), u * math.sin(a) + v * math.cos(a), 0))
                self.rohr(Ti, [q, q + Vector((0, 0, 0.45))], 0.013, 6)
        tisch = self.vorlage("Tisch", [(Ti, M["dunkel"], False), (Tb, M["holz"], False)])
        Lb, Lh = ([], []), ([], [])
        prof = [(-0.75, 0.42), (-0.2, 0.30), (0.25, 0.36), (0.85, 0.95)]
        for (x0, z0), (x1, z1) in zip(prof, prof[1:]):
            i = len(Lb[0])
            Lb[0].extend([Vector((x0, -.3, z0)), Vector((x0, .3, z0)), Vector((x1, .3, z1)), Vector((x1, -.3, z1))]); Lb[1].append((i, i + 1, i + 2, i + 3))
        for y in (-.3, .3):
            self.rohr(Lh, [(-.75, y, .42), (.45, y, 0)], .02, 6); self.rohr(Lh, [(-.55, y, 0), (.85, y, .95)], .02, 6)
        liege = self.vorlage("Liege", [(Lb, M["schirm_w"], False), (Lh, M["holz"], False)])
        for seite, lat, sv, von in ((1, 11.6, 0, 16), (-1, -17.0, 1, 12)):
            s = von
            while s < 166:
                p, a = self.pt(s, lat, 0.03)
                self.setze(schirme[sv], p, a, 1.0, "Z_Schirm")
                for ds, dl in ((-1.1, 0.7), (1.1, 0.6), (0.1, -1.0)):
                    self.tische.append(self.setze(tisch, self.pt(s + ds, lat + dl * (1.0 if seite > 0 else 0.6), 0.03)[0], r.uniform(0, 6.28), 1.0, "Z_Tisch"))
                s += 4.6 if (int(s) // 24) % 3 else 9.0
        for s in (16.4, 18.1, 33.6, 44, 45.6, 57, 58.7, 70, 71.6, 84, 97, 98.5):
            p, a = self.pt(s, (3.6 if s > 40 else 5.9) + r.uniform(-.5, .5) * (s > 40), 0.03)
            self.liegen.append(self.setze(liege, p, a + r.uniform(-.5, .5) - 0.8, 1.0, "Z_Liege"))
        # Bänke am Wasser
        B = ([], [])
        for s in range(18, 164, 14):
            p, a = self.pt(s, self.spur(s) + WASSER + 1.15)
            self.quader(B, p, a, 0.9, 0.2, 0.40, 0.46)
            for u in (-.7, .7):
                self.quader(B, p + Vector((u * math.cos(a), u * math.sin(a), 0)), a, 0.04, 0.18, 0, 0.4)
        self.mesh("Z_Baenke", *B, M["holz"])
        # Lieferroboter
        K, D, Li = ([], []), ([], []), ([], [])
        self.quader(K, Vector((0, 0, 0)), 0, .33, .24, .2, .52); self.quader(D, Vector((0, 0, 0)), 0, .34, .25, .15, .22)
        self.quader(Li, Vector((.33, 0, 0)), 0, .012, .17, .40, .44)
        for x in (-.22, 0, .22):
            for y in (-.27, .27):
                self.rohr(D, [(x, y - .035, .1), (x, y - .034, .1), (x, y + .034, .1), (x, y + .035, .1)], [.001, .1, .1, .001], 14)
        self.rohr(D, [(-.28, .18, .5), (-.28, .18, 1.0)], .008, 6)
        robo = self.vorlage("Roboter", [(K, M["weisslack"], False), (D, M["dunkel"], False), (Li, M["led"], False)])
        for s, lat, v in ROBOTER:
            self.fahrt(self.setze(robo, (0, 0, 0), 0, 1.0, "Z_Roboter"), s, lambda _s, q=lat: q, v, 0.03)
        self.kiosk(58, self.spur(58) - 5.9 if self.spur(58) > -7 else -15.4)
        self.kiosk(26, -10.6, gruen=True)

    def kiosk(self, s, lat, gruen=False):
        """Kleines Gewächshaus; gruen: Rückwand, Seite und Dach berankt wie das Gartenhaus rechts vorn in der Vorlage."""
        M, r = self.M, self.rng
        m, a = self.pt(s, lat)
        R, Gl = ([], []), ([], [])
        X = Matrix.Translation(m) @ Matrix.Rotation(a, 4, "Z")
        w, t, h, g = 2.0, 1.4, 2.4, 3.5
        for x in (-w, -w / 3, w / 3, w):
            self.rohr(R, [X @ Vector(q) for q in ((x, -t, 0), (x, -t, h), (x, 0, g), (x, t, h), (x, t, 0))], 0.035, 6)
        for y, z in ((-t, h), (t, h), (0, g), (-t, .05), (t, .05)):
            self.rohr(R, [X @ Vector((-w, y, z)), X @ Vector((w, y, z))], 0.035, 6)
        for q in (((-w, -t, 0), (w, -t, 0), (w, -t, h), (-w, -t, h)), ((-w, t, 0), (w, t, 0), (w, t, h), (-w, t, h)),
                  ((-w, -t, h), (w, -t, h), (w, 0, g), (-w, 0, g)), ((-w, t, h), (w, t, h), (w, 0, g), (-w, 0, g)),
                  ((w, -t, 0), (w, t, 0), (w, t, h), (w, 0, g), (w, -t, h))):
            i = len(Gl[0]); Gl[0].extend(X @ Vector(v) for v in q); Gl[1].append(tuple(range(i, i + len(q))))
        self.mesh("Z_Kiosk_Rahmen", *R, M["dunkel"]); self.mesh("Z_Kiosk_Glas", *Gl, M["glas"])
        for k in range(16):
            self.setze(self.stauden[k % 3], X @ Vector((r.uniform(-1.7, 1.7), r.choice((-1.0, 1.0)), 0.8)), r.uniform(0, 6), 0.9, "Z_Staude")
        if not gruen:
            return
        for _ in range(230):
            u, v = r.uniform(-w, w), r.uniform(0, 1)
            seite = r.choice((-1, 1))
            self.setze(r.choice(self.wand["laub"]), X @ Vector((u, seite * t * (1 - v), h + (g - h) * v + 0.06)), a + (math.pi if seite < 0 else 0), r.uniform(0.8, 1.1), "Z_Wandgruen")
        for _ in range(170):
            self.setze(r.choice(self.wand["laub"]), X @ Vector((r.uniform(-w, w), -t - 0.03, r.uniform(0.2, h))), a + math.pi, r.uniform(0.8, 1.1), "Z_Wandgruen")
            self.setze(r.choice(self.wand["laub"]), X @ Vector((w + 0.03, r.uniform(-t, t), r.uniform(0.2, h))), a - math.pi / 2, r.uniform(0.8, 1.1), "Z_Wandgruen")

    def turmgruen(self):
        """St. Johannis wie in der Vorlage: der Turmschaft ist bis unter die Zifferblätter berankt, davor stehen große Bäume."""
        r, n = self.rng, 0
        boden = min(q[2] for b in self.S["data"]["buildings"] if b["id"] == FK.TOWER_ID for _, p in b["s"] for q in p)
        frei = [(x, 0.95, z0, z1) for xs, z0, z1 in (((-5.2, -1.75, 1.75, 5.2), 37.2, 41.6), ((-4.3, -1.75, 1.75, 4.3), 30.4, 34.5)) for x in xs]
        for m, lang in haeuser_2035.turmseiten():
            if m[0][1] < -0.5:                             # Rückseite, vom Platz nicht zu sehen
                continue
            ang = haeuser_2035.winkel(m) + math.pi
            for j in range(int(40.6 / 0.7)):
                z = 1.2 + 0.7 * j
                for i in range(int(lang / 0.68) + 1):
                    u = i * 0.68 - lang / 2 + r.uniform(-.2, .2)
                    if (z > 27 and r.random() < (z - 27) / 60) or any(abs(u - x) < w and z0 < z < z1 for x, w, z0, z1 in frei):
                        continue
                    self.setze(r.choice(self.wand["laub"]), Matrix.Translation((0, 0, boden)) @ m @ Vector((u, -0.06, z + r.uniform(-.2, .2))), ang,
                               r.uniform(1.5, 2.1), "Z_Wandgruen"); n += 1
        for s, lat, gr in ((206, 9, 2.0), (209, 3.0, 2.2), (213, -2.5, 1.7), (207, -14, 1.6), (201, 14.5, 1.6)):
            self.setze(r.choice(self.platzbaeume), self.pt(s, lat, -0.1)[0], r.uniform(0, 6.28), gr, "Z_Baum")
        # Kletterrosen am Fuß der Einhornwand
        m = haeuser_2035.LAGE[54]; ang = haeuser_2035.winkel(m)
        for _ in range(230):
            y = r.uniform(0.6, 15); z = r.uniform(0.2, 1.6 + 2.4 * abs(math.sin(y * 0.55)))
            self.setze(r.choice(self.wand["laub" if r.random() < 0.55 else "rose"]), m @ Vector((-3.86, y, z)), ang + math.pi / 2, r.uniform(0.9, 1.4), "Z_Wandgruen")
        print("2035: Ranken am Kirchturm", n)

    def skulptur(self):
        """Verdrehtes Band aus poliertem Stahl in der Platzmitte."""
        m, a = self.pt(92, -0.6, 0.0)
        V, F, n = [], [], 120
        for i in range(n):
            t = 2 * math.pi * i / n
            c = Vector((0.95 * math.sin(t) + 0.35 * math.sin(2 * t), 0.5 * math.sin(2 * t), 2.35 - 1.95 * math.cos(t)))
            d = Vector((math.cos(1.5 * t), math.sin(1.5 * t), 0.35)).normalized() * (0.18 + 0.2 * math.sin(t / 2) ** 2)
            V += [m + c - d, m + c + d]
        for i in range(n):       # Möbiusband: am Ende vertauscht anschließen
            j = (i + 1) % n
            F.append((2 * i, 2 * i + 1, 2 * j + 1, 2 * j) if j else (2 * i, 2 * i + 1, 0, 1))
        o = self.mesh("Z_Skulptur", V, F, self.M["stahl"], smooth=True)
        o.modifiers.new("Dicke", "SOLIDIFY").thickness = 0.04
        L = ([], []); self.quader(L, m, a, 0.9, 0.9, -0.2, 0.4)
        self.mesh("Z_Sockel", *L, self.M["stein"])

    # ------------------------------------------------------------ Bewegtes
    def fahrt(self, ob, s0, lat, v, dz=0.0, ab=4.0):
        """Objekt mit Tempo v (m/s, negativ = nach Westen) entlang der Fahrlinie bewegen."""
        sc, fps = self.S["scene"], self.S["FPS"]
        for f in range(sc.frame_start, sc.frame_end + fps, fps):
            roh = s0 + v * (f - 1) / fps
            s = max(ab, min(212.0, roh))
            p, _ = self.pt(s, lat(s), dz)
            q, _ = self.pt(s + 0.5, lat(s + 0.5), dz)
            ob.location = p
            ob.rotation_euler = (0, 0, math.atan2(q.y - p.y, q.x - p.x) + (math.pi if v < 0 else 0))
            ob.keyframe_insert("location", frame=f); ob.keyframe_insert("rotation_euler", frame=f)
            if ob.hide_render != (roh != s) or f == sc.frame_start:      # am Ende des Platzes ausblenden
                ob.hide_render = roh != s
                ob.keyframe_insert("hide_render", frame=f)

    def bus(self):
        pfad = os.environ.get("BUS_2035") or os.path.join(self.S["HERE"], "..", "..", "stadtmodell", "2035", "bus")
        def lade(datei):
            c = bpy.data.collections.new("Z_Vorlage_" + datei)
            alt = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(pfad, datei + ".glb"))
            for o in set(bpy.data.objects) - alt:
                for k in list(o.users_collection):
                    k.objects.unlink(o)
                c.objects.link(o)
            return c
        c = lade("bus_2035")
        lack = self.mat("Z_Buslack", (0.86, 0.89, 0.91), 0.18, 0.35, Coat_Weight=1.0)
        glas = self.mat("Z_Busglas", (0.10, 0.13, 0.15), 0.03)
        glas.node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.75
        ersatz = {"karosserie": lack, "glas": glas, "lichtband": self.M["led"], "rahmen": self.M["dunkel"]}
        for o in c.objects:
            if o.type == "MESH" and o.name.split(".")[0] in ersatz:
                o.data.materials.clear(); o.data.materials.append(ersatz[o.name.split(".")[0]])
            if o.type == "MESH":
                with bpy.context.temp_override(object=o, selected_editable_objects=[o], active_object=o):
                    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
        self.raeder(c, self.S["opt"]("--bus-tempo", 2.2))
        # entgegenkommender zweiter Bus auf der Gegenspur
        self.fahrt(self.setze(c, (0, 0, 0), 0, 1.0, "Z_Bus"), self.S["opt"]("--bus-start", 150.0), lambda s: self.spur(s) + 1.15, -self.S["opt"]("--bus-tempo", 2.2), 0.12)
        if self.S["MITFAHRT"]:
            bus_innen_2035.bauen(self, c)
        st = lade("haltestelle_stele")
        p, a = self.pt(104, self.spur(104) + SPUR_B + 0.5)
        for o in st.objects:
            if o.name.startswith("stele_bildschirm"):
                o.data.materials.clear(); o.data.materials.append(self.mat("Z_Bildschirm", (0.10, 0.20, 0.30), 0.1))
        self.setze(st, p, a + math.pi, 1.0, "Z_Stele")

    def raeder(self, c, tempo):
        """Vorder- und Hinterachse aus dem Busmodell lösen und passend zum Tempo rollen lassen (vorn ist +x)."""
        for o in [o for o in c.objects if o.name.split(".")[0] in ("raeder", "radkappen")]:
            me = o.data
            for vorn in (True, False):
                P = [f for f in me.polygons if (f.center.x > 0) == vorn]
                nr = {v: i for i, v in enumerate(sorted({v for f in P for v in f.vertices}))}
                V = [me.vertices[v].co for v in nr]
                achse = Vector([(min(q[k] for q in V) + max(q[k] for q in V)) / 2 for k in range(3)])
                neu = bpy.data.meshes.new(o.name + "_achse")
                neu.from_pydata([tuple(q - achse) for q in V], [], [[nr[v] for v in f.vertices] for f in P])
                for m in me.materials:
                    neu.materials.append(m)
                for a, b in zip(neu.polygons, P):
                    a.material_index = b.material_index; a.use_smooth = b.use_smooth
                w = bpy.data.objects.new(o.name + "_achse", neu)
                w.location = achse; c.objects.link(w)
                w.driver_add("rotation_euler", 1).driver.expression = "frame / %g * %g" % (self.S["FPS"], tempo / 0.33)
            bpy.data.objects.remove(o, do_unlink=True)

    # ------------------------------------------------------------ Menschen
    def figur(self, name):
        """GLB aus stadtmodell/2035/menschen als Vorlage laden, Bewegung endlos wiederholen."""
        if name in self.figuren:
            return self.figuren[name]
        pfad = os.environ.get("MENSCHEN_2035") or os.path.join(self.S["HERE"], "..", "..", "stadtmodell", "2035", "menschen")
        c = bpy.data.collections.new("Z_Mensch_" + name)
        alt = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(pfad, name + ".glb"))
        tempo = 0.0
        for o in set(bpy.data.objects) - alt:
            for k in list(o.users_collection):
                k.objects.unlink(o)
            if o.type == "MESH" and o.name.startswith("Icosphere"):      # Knochenform des Importers
                continue
            c.objects.link(o)
            if o.type == "ARMATURE":
                tempo = o.get("tempo", 0.0)
                akt = o.animation_data.action
                kurven = akt.fcurves if hasattr(akt, "fcurves") else [k for l in akt.layers for st in l.strips for b in st.channelbags for k in b.fcurves]
                for k in kurven:
                    k.modifiers.new("CYCLES")
        self.figuren[name] = (c, tempo)
        return self.figuren[name]

    def menschen(self):
        r = random.Random(35)
        sc = self.S["scene"]
        halb = (sc.frame_end - sc.frame_start) / self.S["FPS"] / 2
        n = 0
        # Hindernisse für die Gehenden: (s0, Tempo, Abstand von der Achse, Radius)
        hind = [(s, 0.0, lat, 0.8) for _, s, lat, _ in STEHENDE] + [(92.0, 0.0, -0.6, 1.5)]
        hind += [(s, v, lat, 0.8) for s, lat, v in ROBOTER]
        for o, rad in [(l, 1.35) for l in self.liegen] + [(t, 1.45) for t in self.tische]:
            s, lat = self.S["path_sl"](o.location.x, o.location.y)
            hind.append((s, 0.0, lat, rad))
        zeiten = [0.25 * k for k in range(int(8 * halb) + 1)]

        def frei(s0, v, lat):
            return all(math.hypot(s0 + v * t - s1 - v1 * t, lat - l1) > rad for s1, v1, l1, rad in hind for t in zeiten)
        # Gehende: Ort zur Mitte der Fahrt, Richtung +1 nach Osten. Wer jemandem begegnen würde, weicht seitlich aus.
        for name, s, lat, ri in GEHENDE:
            c, v = self.figur(name)
            s0 = s - ri * v * halb
            wege = sorted((lat + 0.1 * k for k in range(-60, 61) if -3.3 < lat + 0.1 * k < 3.0), key=lambda q: abs(q - lat))
            weg = next((q for q in wege if frei(s0, ri * v, q)), None)
            if weg is None:
                print("2035: kein freier Weg für", name, s)
                continue
            hind.append((s0, ri * v, weg, 0.8))
            self.fahrt(self.setze(c, (0, 0, 0), 0, 1.0, "Z_Mensch"), s0, lambda _s, q=weg: q, ri * v, 0.05); n += 1
        for name, s, seite, ri in RADELNDE:      # auf der grünen Spur, rechts fahrend
            c, v = self.figur(name)
            self.fahrt(self.setze(c, (0, 0, 0), 0, 1.0, "Z_Mensch"), s - ri * v * halb, lambda _s, q=seite: self.spur(_s) + q, ri * v, 0.14); n += 1
        for name, s, lat, blick in STEHENDE:
            p, a = self.pt(s, lat, 0.05)
            self.setze(self.figur(name)[0], p, a + math.radians(blick), 1.0, "Z_Mensch"); n += 1
        for t in self.tische:                    # Café: gut die Hälfte der Tische besetzt, zu zweit oder zu dritt
            if r.random() < 0.38:
                continue
            gaeste = r.sample(GAESTE, r.choice((1, 2, 2, 3)))
            for w, name in zip((0.3, 2.4, 4.5), gaeste):
                q = t.rotation_euler.z + w
                self.setze(self.figur(name)[0], t.location + Vector((math.cos(q), math.sin(q), 0)) * 0.74, q + math.pi, 1.0, "Z_Mensch"); n += 1
        for k, l in enumerate(self.liegen):
            if k % 4 != 2:
                self.setze(self.figur("liegend_%d" % (1 + k % 2))[0], l.location, l.rotation_euler.z + math.pi, 1.0, "Z_Mensch"); n += 1
        print("2035: Menschen", n, "aus", len(self.figuren), "Figuren")

    def bauen(self):
        self.abraeumen()
        self.figuren = {}
        for name in sorted({x[0] for x in GEHENDE + RADELNDE + STEHENDE} | set(GAESTE) | {"liegend_1", "liegend_2"}):
            self.figur(name)                 # zuerst laden: in der vollen Szene dauert der Import dreimal so lang
        self.boden(); self.wasserlauf()
        self.pflanzen_vorlagen(); self.beete(); self.fassadengruen()
        haeuser_2035.aufstellen(self); self.turmgruen()
        self.solar(); self.moebel(); self.skulptur()
        self.bus(); self.menschen()
        print("2035: Objekte", len(self.coll.objects))


# Besetzung des Platzes. Figuren: stadtmodell/2035/menschen/menschen_bauen.py
# (Figur, Weg s zur Mitte der Fahrt in m, Abstand von der Platzachse in m, Richtung)
GEHENDE = [("spaziergaengerin", 49, 1.6, -1), ("spaziergaenger", 57, 0.2, 1), ("mutter", 66, 1.9, -1), ("kind", 66.3, 1.0, -1),
           ("passantin", 74, 0.4, 1), ("spaziergaengerin", 101, 1.4, 1), ("passantin", 112, 0.2, -1),
           ("spaziergaenger", 121, 2.4, -1), ("mutter", 134, 1.2, 1), ("passant", 126, 0.6, 1), ("spaziergaengerin", 72, -1.5, 1),
           ("passantin", 60, -0.8, -1)]
ROBOTER = [(58, -2.4, 1.0), (79, 1.0, -0.8), (112, -3.2, 0.9), (140, -1.4, -1.0)]      # (s zu Beginn, Abstand, Tempo)
RADELNDE = [("radfahrer", 40, 1.2, -1), ("radfahrerin", 122, -1.2, 1), ("radfahrerin", 13, -1.2, 1)]      # mitfahrende immer vor der Kamera
# (Figur, s, Abstand, Blickrichtung in Grad gegen die Platzachse)
STEHENDE = [("aelterer_herr", 12.4, 6.0, 10), ("enkelin", 12.1, 5.3, 20), ("gespraech_1", 23.6, 6.4, -70), ("gespraech_2", 23.7, 5.3, 95),
            ("gaertner", 30.2, 6.3, 100), ("gespraech_2", 37.4, 6.6, -30), ("gespraech_1", 38.7, 6.2, 160),
            ("aelterer_herr", 53, 3.0, 0), ("enkelin", 52.7, 2.1, 15), ("gespraech_1", 88, 2.6, -80), ("gespraech_2", 88.1, 1.5, 85),
            ("gaertner", 63, 5.6, 90), ("gespraech_2", 108, 3.4, -20), ("gespraech_1", 109.3, 3.0, 165), ("aelterer_herr", 138, 3.2, 10),
            ("enkelin", 137.8, 2.3, 10), ("gaertner", 117, 5.3, 90)]
GAESTE = ["gast_1", "gast_2", "gast_3", "gast_4"]
