"""Häuser 2035 nach der Vorlage, modelliert in Claudes "3D Builds", hier in die Szene gesetzt.

Die LoD2-Daten kennen Am Sande 8 nur als flachen Kasten. An seine Stelle treten der große Stufengiebel, das kleine
Backsteinhaus daneben und das Glashaus mit Gründach auf dessen Dach (stadtmodell/2035/haeuser/am-sande-8.glb).
Form kommt aus der GLB, Ziegel, Putz, Glas und Pflanzen aus dieser Szene.

Lokale Achsen der GLB in Metern: x nach rechts (von der Straße gesehen), y in das Haus hinein, z nach oben.
"""
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

import fassaden as FK

HAUSNUMMER = 8
RECHTS = 4.70                       # Abstand der Modellmitte vom rechten Ende der Fassade
KLEIN_X, GLAS_Y, GLAS_Z = -8.2, 1.25, 10.3      # kleines Haus, Vorderkante und Boden des Glashauses
# Objekt -> (Material aus KIT_MATS, "dach" oder Name in Umbau.M, var, Farbton)
WEISS, SAND, EICHE = (0.90, 0.89, 0.85), (0.78, 0.70, 0.54), (0.13, 0.09, 0.07)
STOFF = {
    "mauer": ("brick", 0.42, None), "kappen": ("brick", 0.12, None), "sockel": ("brick", 0.42, None),
    "hkoerper": ("brick", 0.3, None), "kmauer": ("brick", 0.75, None), "kkappen": ("brick", 0.2, None),
    "koerper": ("brick", 0.6, None), "putz": ("plaster", 0.5, (0.78, 0.68, 0.48)), "stein": ("stone", 0.5, SAND),
    "kstein": ("stone", 0.5, SAND), "fenster": ("frame", 0.5, WEISS), "erker": ("frame", 0.5, WEISS),
    "kfenster": ("frame", 0.5, WEISS), "holz": ("wood", 0.5, EICHE), "zink": ("metal", 0.5, None),
    "glas": ("glass", 0.3, None), "erkerglas": ("glass", 0.6, None), "kglas": ("glass", 0.8, None),
    "hdach": ("dach", 0.5, None), "gstahl": ("weisslack", 0.5, None), "gglas": ("glas", 0.5, None), "ggruen": ("erde", 0.5, None),
}
# Fenster für Gardinen: (Mitte x, unten z, Breite, Höhe, Tiefe y)
FENSTER = [(x, 6.27, 1.6, 1.7, 0.33) for x in (-3.1, 0, 3.1)] + [(-3.7 + 1.48 * k, 9.35, 0.65, 1.25, 0.33) for k in range(6)]
FENSTER += [(x, 3.65, 0.98, 1.45, 0.33) for x in (-3.3, -0.6)] + [(-3.3, 1.3, 0.98, 1.15, 0.33)]
FENSTER += [(KLEIN_X + x, 5.0, 1.05, 1.85, 0.26) for x in (-2.05, 0, 2.05)] + [(KLEIN_X + x, 7.9, 0.52, 1.0, 0.26) for x in (-1.5, 0, 1.5)]
# Durchgehende Pflanzkästen wie in der Vorlage: (x von, x bis, z, Größe)
KAESTEN = [(-4.3, 1.5, 11.15, 1.5), (3.5, 4.6, 11.4, 1.5), (-4.5, 4.5, 9.1, 1.5), (-4.4, 4.4, 5.95, 1.35),
           (KLEIN_X - 3.2, KLEIN_X + 3.2, 7.5, 1.35), (KLEIN_X - 3.1, KLEIN_X + 3.1, 4.85, 1.25)]
LAGE = {}


def vorbereiten(data, achse):
    """Vor fassaden.build aufrufen: merkt sich die Lage der Fassade und nimmt den LoD2-Kasten heraus."""
    for b, f, _ in FK.FA.street_facades(data["buildings"], path=[(p[0], p[1]) for p in achse]):
        if FK.address_number(b) == HAUSNUMMER and f["umax"] - f["umin"] > 12:
            fr = FK.Fr(f)
            o = fr.P(f["umax"] - RECHTS, f["zb"])
            LAGE["m"] = Matrix(((fr.U.x, -fr.N.x, 0, o.x), (fr.U.y, -fr.N.y, 0, o.y), (0, 0, 1, o.z), (0, 0, 0, 1)))
            data["buildings"] = [q for q in data["buildings"] if q["id"] != b["id"]]
            return
    raise RuntimeError("Am Sande %d nicht in den Gebäudedaten gefunden" % HAUSNUMMER)


def kacheln(me):
    """UV in Metern je Fläche: u waagerecht, v die Fläche hinauf. So laufen Ziegelschichten und Dachpfannen richtig."""
    uv = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    for f in me.polygons:
        n = f.normal
        u = Vector((0, 0, 1)).cross(n)
        u = u.normalized() if u.length > 0.05 else Vector((1, 0, 0))
        v = n.cross(u)
        for i in f.loop_indices:
            p = me.vertices[me.loops[i].vertex_index].co
            uv.data[i].uv = (p.dot(u), p.dot(v))


def merkmale(me, var, farbe):
    n = len(me.polygons)
    for name, wert in (("var", var), ("flag", 0.0)):
        me.attributes.new(name, "FLOAT", "FACE").data.foreach_set("value", [wert] * n)
    me.attributes.new("tint", "FLOAT_COLOR", "FACE").data.foreach_set("color", list((*FK.lin(farbe or (0.5, 0.5, 0.5)), 1.0)) * n)
    me.attributes.new("hb", "FLOAT", "POINT").data.foreach_set("value", [v.co.z for v in me.vertices])


def dachziegel(S):
    """Dachmaterial der Szene mit festem, kräftigem Ton: der Zufall je Haus ließ dieses große Dach blassrosa werden."""
    m = S["M_ROOF"].copy()
    nt = m.node_tree
    for n in nt.nodes:
        if n.type == "HUE_SAT" and n.inputs["Hue"].is_linked:
            for name, wert in (("Hue", 0.5), ("Saturation", 1.0), ("Value", 0.62)):
                for l in list(n.inputs[name].links):
                    nt.links.remove(l)
                n.inputs[name].default_value = wert
    nt.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.2
    return m


def aufstellen(U):
    """U: zukunft_2035.Umbau. Lädt die GLB, gibt Materialien, Innenräume und Pflanzen dazu."""
    S, m = U.S, LAGE["m"]
    pfad = os.environ.get("HAEUSER_2035") or os.path.join(S["HERE"], "..", "..", "stadtmodell", "2035", "haeuser")
    alt = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(pfad, "am-sande-8.glb"))
    for o in set(bpy.data.objects) - alt:
        for k in list(o.users_collection):
            k.objects.unlink(o)
        U.coll.objects.link(o)
        stoff, var, farbe = STOFF[o.name.split(".")[0]]
        o.data.transform(o.matrix_basis)              # der Importer kann die Achsen im Objekt drehen
        kacheln(o.data); merkmale(o.data, var, farbe)
        o.data.materials.clear()
        o.data.materials.append(dachziegel(S) if stoff == "dach" else S["KIT_MATS"].get(stoff) or U.M[stoff])
        o.matrix_world = m
        o.name = "Z_Haus8_" + o.name
    innen(U, m)
    pflanzen(U, m)


def innen(U, m):
    """Dunkle Räume und Gardinen hinter den Scheiben."""
    kit = U.S["KIT_MATS"]

    def flaeche(name, V, F, mat, var):
        o = U.mesh(name, V, F, mat)
        kacheln(o.data); merkmale(o.data, var, None)
        o.matrix_world = m
    k = KLEIN_X
    flaeche("Z_Haus8_innen", [(-4.6, 0.62, 0.05), (4.6, 0.62, 0.05), (4.6, 0.62, 13), (0, 0.62, 20), (-4.6, 0.62, 13),
                              (k - 3.4, 0.56, 3.6), (k + 3.4, 0.56, 3.6), (k + 3.4, 0.56, 10), (k + 0.8, 0.56, 13), (k - 0.8, 0.56, 13), (k - 3.4, 0.56, 10)],
            [(0, 1, 2, 3, 4), (5, 6, 7, 8, 9, 10)], kit["interior"], 0.4)
    flaeche("Z_Haus8_laden", [(k - 3.0, 2.2, 0.02), (k + 3.0, 2.2, 0.02), (k + 3.0, 2.2, 3.5), (k - 3.0, 2.2, 3.5)], [(0, 1, 2, 3)], kit["interior"], 0.95)
    V, F = [], []
    for x, z, b, h, y in FENSTER:
        for x0, x1 in ((x - b / 2, x - b * 0.22), (x + b * 0.22, x + b / 2)):
            i = len(V)
            V += [(x0, y, z), (x1, y, z), (x1, y, z + h), (x0, y, z + h)]
            F.append((i, i + 1, i + 2, i + 3))
    flaeche("Z_Haus8_gardinen", V, F, kit["curtain"], 0.4)


def pflanzen(U, m):
    r = random.Random(8)
    ang = math.atan2(m[1][0], m[0][0])                # Straße liegt bei -y, die Vorlagen zeigen mit +y nach außen
    P = lambda x, y, z: m @ Vector((x, y, z))

    def reihe(x0, x1, y, z, gr, sorten=(0, 1, 2)):
        n = max(1, round((x1 - x0) / (0.85 * gr)))
        for k in range(n):
            e = U.setze(U.haengend[r.choice(sorten)], P(x0 + (k + 0.5) * (x1 - x0) / n, y, z + r.uniform(-.06, .06)), ang + math.pi, 1.0, "Z_Blumenkasten")
            e.scale = ((x1 - x0) / n * 1.08, gr, gr * r.uniform(0.95, 1.25))
    for x0, x1, z, gr in KAESTEN:
        reihe(x0, x1, -0.10, z, gr, (0, 2, 2))
    k = KLEIN_X
    reihe(k - 3.3, k + 3.3, GLAS_Y - 0.45, GLAS_Z + 0.65, 1.6)                 # Trog vor dem Glashaus
    dach = GLAS_Z + 7.8
    reihe(k - 3.4, k + 3.4, GLAS_Y + 2.5, dach + 0.05, 1.9)                     # Gründach hängt über das Glas
    for _ in range(150):                                                        # Gründach
        U.setze(U.stauden[r.randrange(3)], P(k + r.uniform(-3.3, 3.3), GLAS_Y + r.uniform(2.6, 8.2), dach), r.uniform(0, 6.28), r.uniform(0.8, 1.7), "Z_Staude")
    for _ in range(9):
        U.setze(r.choice(U.baeume), P(k + r.uniform(-3, 3), GLAS_Y + r.uniform(3.4, 8), dach - 0.6), r.uniform(0, 6.28), r.uniform(0.3, 0.45), "Z_Baum")
    for x in (-2.4, -0.8, 0.8, 2.4):                                            # Pflanzen im Glashaus
        for y in (1.3, 3.4, 5.6):
            U.setze(r.choice(U.baeume), P(k + x + r.uniform(-.3, .3), GLAS_Y + y, GLAS_Z), r.uniform(0, 6.28), r.uniform(0.6, 0.95), "Z_Baum")
    for _ in range(90):
        U.setze(U.stauden[r.randrange(3)], P(k + r.uniform(-3, 3), GLAS_Y + r.uniform(0.5, 6), GLAS_Z + 0.1), r.uniform(0, 6.28), r.uniform(1.0, 2.0), "Z_Staude")
