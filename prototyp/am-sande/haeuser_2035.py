"""Häuser 2035 nach der Vorlage, modelliert in Claudes "3D Builds", hier in die Szene gesetzt.

Die LoD2-Daten kennen diese Häuser nur als einfache Kästen. An ihre Stelle treten die GLB aus stadtmodell/2035/haeuser:
Am Sande 6 (dunkles Giebelhaus), 8 (Stufengiebel, kleines Backsteinhaus, Glashaus), 9 (breiter Stufengiebel) und
54 (Renaissancegiebel mit dem Einhorn auf der Westwand) sind von Hand beschrieben. Die übrigen Häuser schreibt
stadtmodell/2035/haeuser/bauen.py; zu jeder GLB liegt dort eine JSON mit Materialien, Fenstern, Pflanzkästen und Dachflächen.
Form kommt aus der GLB, Ziegel, Putz, Glas und Pflanzen aus dieser Szene.

Lokale Achsen der GLB in Metern: x nach rechts (von der Straße gesehen), y in das Haus hinein, z nach oben.
"""
import glob
import json
import math
import os
import random

import bpy
from mathutils import Matrix, Vector

import fassaden as FK

KLEIN_X, GLAS_Y, GLAS_Z = -8.2, 1.25, 10.3      # Nr. 8: kleines Haus, Vorderkante und Boden des Glashauses
WEISS, SAND, EICHE = (0.90, 0.89, 0.85), (0.78, 0.70, 0.54), (0.13, 0.09, 0.07)
LUKE, ROTBRAUN = (0.13, 0.27, 0.25), (0.26, 0.10, 0.08)
# Objekt -> (Material aus KIT_MATS, eigenes Material aus stoffe() oder Name in Umbau.M, var, Farbton)
STOFF_8 = {
    "mauer": ("brick", 0.42, None), "kappen": ("brick", 0.12, None), "sockel": ("brick", 0.42, None),
    "hkoerper": ("brick", 0.3, None), "kmauer": ("brick", 0.75, None), "kkappen": ("brick", 0.2, None),
    "koerper": ("brick", 0.6, None), "putz": ("plaster", 0.5, (0.78, 0.68, 0.48)), "stein": ("stone", 0.5, SAND),
    "kstein": ("stone", 0.5, SAND), "fenster": ("frame", 0.5, WEISS), "erker": ("frame", 0.5, WEISS),
    "kfenster": ("frame", 0.5, WEISS), "holz": ("wood", 0.5, EICHE), "zink": ("metal", 0.5, None),
    "glas": ("glass", 0.3, None), "erkerglas": ("glass", 0.6, None), "kglas": ("glass", 0.8, None),
    "hdach": ("dach", 0.5, None), "gstahl": ("weisslack", 0.5, None), "gglas": ("glas", 0.5, None), "ggruen": ("erde", 0.5, None),
}
STOFF_6 = {
    "h6_ziegel": ("dunkelziegel", 0.4, None), "h6_kappen": ("dunkelziegel", 0.15, None), "h6_koerper": ("dunkelziegel", 0.3, None),
    "h6_putz": ("plaster", 0.5, WEISS), "h6_rahmen": ("frame", 0.5, WEISS), "h6_glas": ("glass", 0.4, None),
    "h6_holz": ("wood", 0.5, LUKE), "h6_dach": ("dach", 0.5, None),
}
STOFF_9 = {
    "h9_ziegel": ("braunziegel", 0.45, None), "h9_kappen": ("braunziegel", 0.15, None), "h9_koerper": ("braunziegel", 0.3, None),
    "h9_stein": ("stone", 0.5, SAND), "h9_putz": ("plaster", 0.5, (0.74, 0.62, 0.45)), "h9_rahmen": ("frame", 0.5, WEISS),
    "h9_glas": ("glass", 0.6, None), "h9_gold": ("gold", 0.5, None), "h9_dach": ("dach", 0.5, None),
}
STOFF_54 = {
    "h54_feld": ("rotziegel", 0.5, None), "h54_koerper": ("bemalt", 0.5, None), "h54_putz": ("plaster", 0.5, WEISS),
    "h54_ziegel": ("brick", 0.4, None), "h54_rahmen": ("frame", 0.5, WEISS), "h54_holz": ("frame", 0.5, ROTBRAUN),
    "h54_glas": ("glass", 0.5, None), "h54_einhorn": ("plaster", 0.5, (0.95, 0.84, 0.80)), "h54_maehne": ("plaster", 0.5, (0.80, 0.62, 0.20)),
}
k = KLEIN_X
# Je Haus: mitte = Abstand der Modellmitte vom rechten Ende der Fassade (None: Fassadenmitte), breite = Fassadenbreite in LoD2,
# dach_bleibt = LoD2-Dach und Rückwand stehen lassen (trägt die Solarziegel), innen = dunkle Flächen hinter den Scheiben,
# fenster = Gardinen (Mitte x, unten z, Breite, Höhe, Tiefe y), kaesten = Pflanzkästen (x von, x bis, z, Größe)
HAEUSER = {
    8: dict(
        mitte=4.70, breite=16.4, stoff=STOFF_8,
        innen=[[(-4.6, 0.62, 0.05), (4.6, 0.62, 0.05), (4.6, 0.62, 13), (0, 0.62, 20), (-4.6, 0.62, 13)],
               [(k - 3.4, 0.56, 3.6), (k + 3.4, 0.56, 3.6), (k + 3.4, 0.56, 10), (k + 0.8, 0.56, 13), (k - 0.8, 0.56, 13), (k - 3.4, 0.56, 10)]],
        laden=[[(k - 3.0, 2.2, 0.02), (k + 3.0, 2.2, 0.02), (k + 3.0, 2.2, 3.5), (k - 3.0, 2.2, 3.5)]],
        fenster=[(x, 6.27, 1.6, 1.7, 0.33) for x in (-3.1, 0, 3.1)] + [(-3.7 + 1.48 * i, 9.35, 0.65, 1.25, 0.33) for i in range(6)]
        + [(x, 3.65, 0.98, 1.45, 0.33) for x in (-3.3, -0.6)] + [(-3.3, 1.3, 0.98, 1.15, 0.33)]
        + [(k + x, 5.0, 1.05, 1.85, 0.26) for x in (-2.05, 0, 2.05)] + [(k + x, 7.9, 0.52, 1.0, 0.26) for x in (-1.5, 0, 1.5)],
        kaesten=[(-4.3, 1.5, 11.15, 1.5), (3.5, 4.6, 11.4, 1.5), (-4.5, 4.5, 9.1, 1.5), (-4.4, 4.4, 5.95, 1.35),
                 (k - 3.2, k + 3.2, 7.5, 1.35), (k - 3.1, k + 3.1, 4.85, 1.25)]),
    6: dict(
        mitte=None, breite=9.6, stoff=STOFF_6,
        innen=[[(-4.6, 0.7, 3.4), (4.6, 0.7, 3.4), (4.6, 0.7, 10.6), (2.6, 0.7, 12.9), (-2.6, 0.7, 12.9), (-4.6, 0.7, 10.6)]],
        laden=[[(-4.6, 2.4, 0.02), (4.6, 2.4, 0.02), (4.6, 2.4, 3.4), (-4.6, 2.4, 3.4)]],
        fenster=[(x + d, 3.78, 0.62, 1.6, 0.25) for x in (-3.1, 3.1) for d in (-0.96, -0.32, 0.32, 0.96)],
        kaesten=[(-4.5, -1.7, 3.55, 1.1), (1.7, 4.5, 3.55, 1.1), (-4.5, -0.9, 6.2, 1.2), (0.9, 4.5, 6.2, 1.2),
                 (-3.4, -0.9, 9.05, 1.1), (0.9, 3.4, 9.05, 1.1), (-4.75, -3.55, 11.35, 1.3), (3.55, 4.75, 11.35, 1.3)]),
    9: dict(
        mitte=None, breite=15.2, stoff=STOFF_9,
        innen=[[(-7.4, 0.7, 4.0), (7.4, 0.7, 4.0), (7.4, 0.7, 11.4), (2.0, 0.7, 14.5), (-2.0, 0.7, 14.5), (-7.4, 0.7, 11.4)]],
        laden=[[(-7.4, 2.4, 0.02), (7.4, 2.4, 0.02), (7.4, 2.4, 4.0), (-7.4, 2.4, 4.0)]],
        fenster=[(x, 5.5, 1.1, 1.9, 0.3) for x in (-6, -3, 0, 3, 6)] + [(x, 9.4, 1.0, 1.5, 0.3) for x in (-6, -3, 0, 3, 6)] + [(0, 12.5, 0.9, 1.3, 0.3)],
        kaesten=[(x - 0.75, x + 0.75, 5.35, 1.15) for x in (-6, -3, 0, 3, 6)] + [(x - 0.7, x + 0.7, 9.3, 1.1) for x in (-6, -3, 0, 3, 6)]
        + [(-7.5, -4.7, 12.65, 1.4), (4.7, 7.5, 12.65, 1.4)]),
    54: dict(
        mitte=None, breite=7.6, stoff=STOFF_54, dach_bleibt=True,
        innen=[[(-3.6, 0.62, 4.4), (3.6, 0.62, 4.4), (3.6, 0.62, 10.7), (-3.6, 0.62, 10.7)],
               [(-3.6, 0.5, 10.7), (3.6, 0.5, 10.7), (0.4, 0.5, 18.2), (-0.4, 0.5, 18.2)]],
        laden=[[(-3.6, 2.2, 0.02), (3.6, 2.2, 0.02), (3.6, 2.2, 4.3), (-3.6, 2.2, 4.3)]],
        fenster=[(x, 4.7, 0.8, 1.9, 0.33) for x in (-2.68, -1.34, 0, 1.34, 2.68)] + [(x, 8.4, 0.8, 1.9, 0.33) for x in (-2.68, -1.34, 0, 1.34, 2.68)],
        kaesten=[(-3.3, 3.3, 4.6, 1.15), (-3.3, 3.3, 8.3, 1.15), (-2.4, 2.4, 11.7, 1.0), (-1.4, 1.4, 14.15, 0.95),
                 (-3.2, -2.5, 14.05, 1.0), (2.5, 3.2, 14.05, 1.0)]),
}
LAGE, DAECHER, TURM, TRAUFE = {}, [], {}, {}


def ordner():
    return os.environ.get("HAEUSER_2035") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "stadtmodell", "2035", "haeuser")


def vorbereiten(data, achse):
    """Vor fassaden.build aufrufen: merkt sich die Lage der Fassaden und nimmt die LoD2-Kästen heraus."""
    for pfad in glob.glob(os.path.join(ordner(), "am-sande-*.json")):
        nr = int(os.path.basename(pfad)[9:-5])
        with open(pfad, encoding="utf-8") as d:
            HAEUSER[nr] = dict(mitte=None, **json.load(d))
    with open(os.path.join(ordner(), "st-johannis-turm.json"), encoding="utf-8") as d:
        TURM.update(json.load(d))
    strasse = {h["adresse"]: nr for nr, h in HAEUSER.items() if "adresse" in h}        # Häuser mit anderer Adresse als Am Sande
    wahl = {}                                             # je Nummer die Fassade am Platz, deren Breite zum Modell passt
    for b, f, _ in FK.FA.street_facades(data["buildings"], path=[(p[0], p[1]) for p in achse]):
        nr = FK.address_number(b) or strasse.get((b.get("addr") or [""])[0])
        for n in [nr] + [n for n, h in HAEUSER.items() if h.get("teil_von") == nr]:      # zwei Häuser in einem LoD2-Gebäude
            if n not in HAEUSER or f["dist"] > HAEUSER[n].get("abstand", 25):
                continue
            passt = abs(f["umax"] - f["umin"] - HAEUSER[n]["breite"])
            if n not in wahl or passt < wahl[n][0]:
                wahl[n] = (passt, b, f)
    fehlt = set(HAEUSER) - set(wahl)
    if fehlt:
        raise RuntimeError("Am Sande %s nicht in den Gebäudedaten gefunden" % sorted(fehlt))
    for nr, (_, b, f) in wahl.items():
        h, fr = HAEUSER[nr], FK.Fr(f)
        o = fr.P((f["umin"] + f["umax"]) / 2 if h["mitte"] is None else f["umax"] - h["mitte"], f["zb"])
        m = LAGE[nr] = Matrix(((fr.U.x, -fr.N.x, 0, o.x), (fr.U.y, -fr.N.y, 0, o.y), (0, 0, 1, o.z), (0, 0, 0, 1)))
        TRAUFE[nr] = min(f["top"][0][1], f["top"][-1][1]) - f["zb"]
        if h.get("dach_bleibt"):
            b["s"] = [(art, p) for art, p in b["s"] if art in ("roof", "ground") or (art == "wall" and rueckwand(p, fr.N))]
            zurueck = m.inverted()                         # Dachkante hinter den neuen Giebel schieben, sonst schaut sie vorn heraus
            for _, p in b["s"]:
                for i, q in enumerate(p):
                    y = (zurueck @ Vector(q)).y
                    if y < 0.3:
                        p[i] = [q[0] - fr.N.x * (0.3 - y), q[1] - fr.N.y * (0.3 - y), q[2]]
        else:
            data["buildings"] = [q for q in data["buildings"] if q["id"] != b["id"]]
        if h.get("daecher"):                              # für die Solarmodule
            DAECHER.append(dict(addr=["Am Sande %d" % nr], s=[("roof", [tuple(m @ Vector(p)) for p in d]) for d in h["daecher"]]))


def rueckwand(p, N):
    n = Vector(FK._lnormal(p))
    return n.length > 0 and n.normalized().dot(N) < -0.7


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


def getoent(mat, name, saettigung, hell):
    """Kopie eines Szenenmaterials mit anderer Sättigung und Helligkeit; ohne Namen wird das Material selbst geändert."""
    m = mat.copy() if name else mat
    m.name = name or m.name
    nt = m.node_tree
    ziel = nt.nodes["Principled BSDF"].inputs["Base Color"]
    n = nt.nodes.new("ShaderNodeHueSaturation")
    n.inputs["Hue"].default_value = 0.515                 # eine Spur wärmer, wie die Ziegel der Vorlage
    n.inputs["Saturation"].default_value, n.inputs["Value"].default_value = saettigung, hell
    if ziel.is_linked:
        nt.links.new(ziel.links[0].from_socket, n.inputs["Color"])
    else:
        n.inputs["Color"].default_value = ziel.default_value
    nt.links.new(n.outputs["Color"], ziel)
    return m


def stoffe(U):
    kit = U.S["KIT_MATS"]
    return {**U.M, **kit, "dach": dachziegel(U.S), "dunkelziegel": getoent(kit["brick"], "Z_Dunkelziegel", 0.70, 0.52),
            "braunziegel": getoent(kit["brick"], "Z_Braunziegel", 0.95, 0.85), "ziegelrot": getoent(kit["brick"], "Z_Ziegelrot", 0.95, 1.2), "rotziegel": getoent(kit["brick"], "Z_Rotziegel", 1.1, 1.5),
            "rosaziegel": getoent(kit["brick"], "Z_Rosaziegel", 0.55, 2.6), "bemalt": getoent(kit["brick"], "Z_Bemalter_Ziegel", 1.25, 1.3), "grauziegel": getoent(kit["brick"], "Z_Grauziegel", 0.55, 1.35),
            "kupfer": U.mat("Z_Kupfer", (0.50, 0.74, 0.66), 0.55), "dunkel_metall": U.M["dunkel"], "gold": U.mat("Z_Gold", (0.83, 0.62, 0.22), 0.35, 0.8)}


def aufstellen(U):
    """U: zukunft_2035.Umbau. Lädt die GLB, gibt Materialien, Innenräume und Pflanzen dazu."""
    pfad = ordner()
    mats = stoffe(U)
    mats["brick"] = U.S["KIT_MATS"]["brick"].copy()
    getoent(U.S["KIT_MATS"]["brick"], None, 1.0, 1.25)    # Kirchenschiff und übrige Fassaden so warm wie der Turm
    for nr, h in HAEUSER.items():
        m = LAGE[nr]
        for o in laden(U, os.path.join(pfad, "am-sande-%d.glb" % nr), h["stoff"], mats, "Z_Haus%d_" % nr):
            o.matrix_world = m
        innen(U, nr, h, m)
        r = random.Random(nr)
        for x0, x1, z, gr in h["kaesten"]:
            reihe(U, m, r, x0, x1, -0.10 - h.get("vorn", {}).get("%g" % z, 0.0), z, gr * 1.25, (0, 2, 2))
        for feld in h.get("gruenwand", ()):
            gruenwand(U, m, r, h, *feld)
    fugen(U, mats["dunkelziegel"])
    glashaus(U, LAGE[8])
    turm(U, mats)


def fugen(U, mat):
    """Schmale Schlitze zwischen Nachbarn schließen: Die LoD2-Fassaden stoßen nicht überall genau aneinander."""
    enden = {}
    for nr, h in HAEUSER.items():
        rechts = h["breite"] / 2 if h["mitte"] is None else h["mitte"]
        enden[nr] = [LAGE[nr] @ Vector((x, 0, 0)) for x in (rechts - h["breite"], rechts)]
    for a, (links, _) in enden.items():                   # b steht links von a
        for b, (_, rechts) in enden.items():
            d = (links - rechts).to_2d()
            if a == b or not 0.04 < d.length < 0.9:
                continue
            tief = LAGE[a].to_3x3() @ Vector((0, 1, 0))
            hoch = min(TRAUFE[a], TRAUFE[b]) - 0.1
            quer = LAGE[a].to_3x3() @ Vector((0.12, 0, 0))    # greift beidseitig ein Stück in die Häuser
            unten = [rechts - quer + tief * 0.2, links + quer + tief * 0.2, links + quer + tief * 1.6, rechts - quer + tief * 1.6]
            z = min(links.z, rechts.z) - 0.2
            V = [Vector((p.x, p.y, z + dz)) for dz in (0, hoch + 0.2) for p in unten]
            o = U.mesh("Z_Fuge_%d_%d" % (a, b), V, [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)], mat)
            kacheln(o.data); merkmale(o.data, 0.3, None)


def laden(U, glb, stoff, mats, name):
    """GLB laden, Objekte mit Material und UV versehen."""
    alt = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb)
    neu = list(set(bpy.data.objects) - alt)
    for o in neu:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        U.coll.objects.link(o)
        art, var, farbe = stoff[o.name.split(".")[0]]
        o.data.transform(o.matrix_basis)                  # der Importer kann die Achsen im Objekt drehen
        kacheln(o.data); merkmale(o.data, var, farbe)
        o.data.materials.clear()
        o.data.materials.append(mats[art])
        o.name = name + o.name
    return neu


def turmseiten():
    """Lage der vier Turmseiten: (Matrix, Länge), x von außen gesehen nach rechts, y in den Turm hinein."""
    C = [Vector(c) for c in FK.TOWER_CORNERS]
    mitte = sum(C, Vector((0, 0))) / 4
    for a, b in zip(C, C[1:] + C[:1]):
        d = (b - a).normalized()
        n = Vector((d.y, -d.x))
        n = n if n.dot((a + b) / 2 - mitte) > 0 else -n
        u = Vector((-n.y, n.x))
        o = (a + b) / 2 + n * 0.42
        yield Matrix(((u.x, -n.x, 0, o.x), (u.y, -n.y, 0, o.y), (0, 0, 1, 0), (0, 0, 0, 1))), (b - a).length


def turm(U, mats):
    """St. Johannis: eine modellierte Turmseite an allen vier Seiten, Helm aus Kupferbahnen, Kugel und Wetterfahne."""
    geb = next(b for b in U.S["data"]["buildings"] if b["id"] == FK.TOWER_ID)
    boden = min(q[2] for _, p in geb["s"] for q in p)
    seite = laden(U, os.path.join(ordner(), "st-johannis-turm.glb"), TURM["stoff"], mats, "Z_Turm_")
    for k, (m, lang) in enumerate(turmseiten()):
        m = Matrix.Translation((0, 0, boden)) @ m @ Matrix.Diagonal(((lang + 0.8) / 16.0, 1, 1, 1))
        for o in seite:
            q = o if k == 0 else o.copy()
            if k:
                U.coll.objects.link(q)
            q.matrix_world = m
    # Helm: senkrechte Bahnen mit Falz, je Tafel ein anderer Grünton, dunkle Läufer nach unten
    mat, nt, bsdf = U.S["node_mat"]("Z_Turmkupfer")
    mth = U.S["mth"]
    uv = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(nt.nodes.new("ShaderNodeUVMap").outputs["UV"], uv.inputs[0])
    x, y = mth(nt, "DIVIDE", uv.outputs["X"], 0.62), mth(nt, "DIVIDE", uv.outputs["Y"], 3.4)
    bahn = mth(nt, "FLOOR", x)
    y = mth(nt, "ADD", y, mth(nt, "MULTIPLY", bahn, 0.37))
    k = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(bahn, k.inputs[0]); nt.links.new(mth(nt, "FLOOR", y), k.inputs[1])
    w = nt.nodes.new("ShaderNodeTexWhiteNoise"); w.noise_dimensions = "2D"; nt.links.new(k.outputs[0], w.inputs["Vector"])
    streif = nt.nodes.new("ShaderNodeTexNoise"); streif.inputs["Detail"].default_value = 6
    k2 = nt.nodes.new("ShaderNodeCombineXYZ"); nt.links.new(mth(nt, "MULTIPLY", uv.outputs["X"], 1.6), k2.inputs[0]); nt.links.new(mth(nt, "MULTIPLY", uv.outputs["Y"], 0.07), k2.inputs[1])
    nt.links.new(k2.outputs[0], streif.inputs["Vector"]); streif.inputs["Scale"].default_value = 1.0
    hell, dunkel = (*U.lin((0.52, 0.74, 0.65)), 1), (*U.lin((0.30, 0.50, 0.43)), 1)
    f = mth(nt, "MULTIPLY", mth(nt, "ADD", mth(nt, "MULTIPLY", w.outputs["Value"], 0.45), streif.outputs["Fac"]), 0.72)
    col = U.S["mix_rgb"](nt, f, hell, dunkel)
    falz = mth(nt, "MAXIMUM", mth(nt, "LESS_THAN", mth(nt, "FRACT", x), 0.11), mth(nt, "MULTIPLY", mth(nt, "LESS_THAN", mth(nt, "FRACT", y), 0.02), 0.7))
    nt.links.new(U.S["mix_rgb"](nt, mth(nt, "MULTIPLY", falz, 0.6), col, (*U.lin((0.16, 0.27, 0.24)), 1)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.5; bsdf.inputs["Metallic"].default_value = 0.15
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8; bump.inputs["Distance"].default_value = 0.06
    nt.links.new(falz, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    for o in bpy.data.objects:
        if o.type == "MESH":
            for sl in o.material_slots:
                if sl.material == U.S["M_COPPER"]:
                    sl.material = mat
    spitze = Vector(max((q for _, p in geb["s"] for q in p), key=lambda q: q[2]))
    L = ([], [])
    U.rohr(L, [spitze - Vector((0, 0, 1.5)), spitze + Vector((0, 0, 5.2))], [0.16, 0.05])
    U.rohr(L, [spitze + Vector((0, 0, 0.9 + 0.62 * math.cos(a) * -1)) for a in [math.pi * i / 10 for i in range(11)]], [max(0.01, 0.62 * math.sin(math.pi * i / 10)) for i in range(11)], 16)
    U.mesh("Z_Turmkugel", *L, mats["gold"], smooth=True)
    p = spitze + Vector((0, 0, 4.2)); q = Vector((0.35, 0.94, 0))       # Hahn als flache Fahne, quer zum Blick vom Platz
    umriss = [(-0.95, 0.75), (-0.75, 0.15), (-0.25, -0.05), (0.35, 0.0), (0.65, 0.35), (0.95, 0.55), (0.68, 0.72), (0.5, 0.95), (0.3, 0.5), (-0.3, 0.42), (-0.6, 0.95)]
    U.mesh("Z_Turmhahn", [p + q * u + Vector((0, 0, v)) for u, v in umriss], [tuple(range(len(umriss)))], mats["gold"])


def innen(U, nr, h, m):
    """Dunkle Räume und Gardinen hinter den Scheiben."""
    kit = U.S["KIT_MATS"]

    def flaechen(name, polygone, mat, var):
        V, F = [], []
        for p in polygone:
            F.append(tuple(range(len(V), len(V) + len(p))))
            V += p
        o = U.mesh("Z_Haus%d_%s" % (nr, name), V, F, mat)
        kacheln(o.data); merkmale(o.data, var, None)
        o.matrix_world = m
    flaechen("innen", h["innen"], kit["interior"], 0.4)
    flaechen("laden", h["laden"], kit["interior"], 0.95)
    flaechen("gardinen", [[(x0, y, z), (x1, y, z), (x1, y, z + hh), (x0, y, z + hh)] for x, z, b, hh, y in h["fenster"]
                          for x0, x1 in ((x - b / 2, x - b * 0.22), (x + b * 0.22, x + b / 2))], kit["curtain"], 0.4)


def winkel(m):
    return math.atan2(m[1][0], m[0][0])                   # Straße liegt bei -y, die Vorlagen zeigen mit +y nach außen


def reihe(U, m, r, x0, x1, y, z, gr, sorten=(0, 1, 2)):
    n = max(1, round((x1 - x0) / (0.85 * gr)))
    for i in range(n):
        ort = m @ Vector((x0 + (i + 0.5) * (x1 - x0) / n, y, z + r.uniform(-.06, .06)))
        e = U.setze(U.haengend[r.choice(sorten)], ort, winkel(m) + math.pi, 1.0, "Z_Blumenkasten")
        e.scale = ((x1 - x0) / n * 1.08, gr, gr * r.uniform(0.95, 1.25))


def gruenwand(U, m, r, h, x0, x1, z0, z1, d=0.42):
    """Dicht berankte Fassade, Fenster und Läden bleiben frei, oben folgt das Laub dem Giebel."""
    for j in range(int((z1 - z0) / d)):
        z = z0 + j * d
        schmal = min([1.0] + [max(0.0, 1 - (z - 8.4) / (z1 - 8.4)) ** 0.8 for _ in (0,) if z > 8.4 and z1 > 10])
        for i in range(int((x1 - x0) / d) + 1):
            x = (x0 + i * d) * schmal + r.uniform(-.1, .1)
            if (z < 3.4 and abs(abs(x) - x1) > 0.45) or any(abs(x - fx) < b / 2 + 0.2 and fz - 0.25 < z < fz + hh + 0.2 for fx, fz, b, hh, _ in h["fenster"]):
                continue
            U.setze(r.choice(U.wand["laub"]), m @ Vector((x, -0.04, z + r.uniform(-.1, .1))), winkel(m) + math.pi, r.uniform(0.85, 1.2), "Z_Wandgruen")


def glashaus(U, m):
    """Trog, Gründach und Pflanzen am und im Glashaus auf Nr. 8."""
    r = random.Random(88)
    P = lambda x, y, z: m @ Vector((x, y, z))
    reihe(U, m, r, k - 3.3, k + 3.3, GLAS_Y - 0.45, GLAS_Z + 0.65, 1.6)                 # Trog vor dem Glashaus
    dach = GLAS_Z + 7.8
    reihe(U, m, r, k - 3.4, k + 3.4, GLAS_Y + 2.5, dach + 0.05, 1.9)                     # Gründach hängt über das Glas
    for _ in range(150):                                                        # Gründach
        U.setze(U.stauden[r.randrange(3)], P(k + r.uniform(-3.3, 3.3), GLAS_Y + r.uniform(2.6, 8.2), dach), r.uniform(0, 6.28), r.uniform(0.8, 1.7), "Z_Staude")
    for _ in range(9):
        U.setze(r.choice(U.baeume), P(k + r.uniform(-3, 3), GLAS_Y + r.uniform(3.4, 8), dach - 0.6), r.uniform(0, 6.28), r.uniform(0.3, 0.45), "Z_Baum")
    # Im Glashaus: Bäume hinter der Scheibe, darüber eine Galerie mit einer zweiten Reihe, Stauden auf Stellagen, Hängepflanzen
    for x in (-1.9, -0.65, 0.65, 1.9):
        for y, z, gr in ((1.35, -0.5, 0.75), (3.2, -0.5, 1.0), (1.6, 3.0, 0.62), (3.4, 3.0, 0.75)):
            U.setze(r.choice(U.baeume), P(k + x + r.uniform(-.2, .2), GLAS_Y + y, GLAS_Z + z), r.uniform(0, 6.28), gr * r.uniform(0.9, 1.1), "Z_Baum")
    for z in (0.1, 1.7, 3.2, 4.6):
        for _ in range(40):
            U.setze(U.stauden[r.randrange(3)], P(k + r.uniform(-2.9, 2.9), GLAS_Y + 0.55 + r.uniform(0, 0.35), GLAS_Z + z), r.uniform(0, 6.28), r.uniform(1.0, 1.7), "Z_Staude")
        reihe(U, m, r, k - 2.9, k + 2.9, GLAS_Y + 0.6, GLAS_Z + z + 0.1, 1.1)
    for _ in range(90):
        U.setze(U.stauden[r.randrange(3)], P(k + r.uniform(-3, 3), GLAS_Y + r.uniform(0.9, 6), GLAS_Z + 0.1), r.uniform(0, 6.28), r.uniform(1.0, 2.0), "Z_Staude")
    # Pflanzenlicht unter dem Gründach, sonst ist das Haus von außen nur ein dunkler Spiegel
    li = bpy.data.lights.new("Z_Pflanzenlicht", "AREA"); li.shape = "RECTANGLE"; li.size, li.size_y = 6.0, 3.0
    li.energy, li.color = 1100.0, (1.0, 0.95, 0.86)
    o = bpy.data.objects.new("Z_Pflanzenlicht", li); U.coll.objects.link(o)
    ziel = P(k, GLAS_Y + 2.8, GLAS_Z + 2.5); o.location = P(k, GLAS_Y + 0.25, GLAS_Z + 5.6)
    o.rotation_euler = (ziel - o.location).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = o.visible_transmission = o.visible_glossy = False
