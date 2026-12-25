"""Mitfahrt 2035: Der autonome Bus mit Innenraum um die Kamera (build_scene.py -- --jahr 2035 --mitfahrt).

Die Hülle ist stadtmodell/2035/bus/bus_2035.glb, derselbe Bus, der entgegenkommt. Hier kommen klare Scheiben, Sitze,
Haltestangen, Holz, Filz, Pflanzen, Anzeige und Fahrgäste dazu (research/2035/04-bus-design.md). Kein Lenkrad, kein Fahrer.

Achsen des Busses in Metern: x nach vorn, y nach links, z nach oben, Ursprung Mitte am Pflaster. Tür rechts, x = -0,3 bis 1,1.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

BODEN = 0.38
AUGE = (0.02, 0.46, 1.60)                                 # Augen des Fahrgasts, zweiter Platz links, freie Sicht nach vorn
EINZEL = [(-0.12, 0.50), (-0.98, 0.50), (-1.84, 0.50), (-0.98, -0.50), (-1.84, -0.50)]      # Sitze in Fahrtrichtung
GAESTE = [("gast_2", -0.98, -0.50, 0), ("gast_4", -1.84, 0.50, 0)]      # Figur, x, y, Blick in Grad; die Bank vorn bleibt für Jule frei


def weich(U, coll, name, mass, mitte, mat, dreh=(0, 0, 0), rund=0.04):
    """Quader mit runden Kanten."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((*mass, 1)))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(rund, min(mass) * 0.49), segments=4, profile=0.5, affect="EDGES")
    bm.transform(Matrix.Translation(mitte) @ Euler(dreh).to_matrix().to_4x4())
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat); me.shade_smooth()
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def scheibe(U):
    """Klares Fensterglas ohne Brechung: durchsichtig, zum Rand hin spiegelnd. Rauscht nicht und lässt die Sonne herein."""
    m, nt, bsdf = U.S["node_mat"]("Z_Busscheibe")
    nt.nodes.remove(bsdf)
    klar = nt.nodes.new("ShaderNodeBsdfTransparent"); klar.inputs["Color"].default_value = (0.95, 0.975, 0.98, 1)
    glanz = nt.nodes.new("ShaderNodeBsdfGlossy"); glanz.inputs["Roughness"].default_value = 0.0
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.12
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(U.S["mth"](nt, "MULTIPLY", lw.outputs["Fresnel"], 0.45), mx.inputs[0])
    nt.links.new(klar.outputs[0], mx.inputs[1]); nt.links.new(glanz.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL").inputs["Surface"])
    return m


def filz(U, name, a, b, skala=260.0):
    m, nt, bsdf = U.S["node_mat"](name)
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = skala; n.inputs["Detail"].default_value = 3
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], n.inputs["Vector"])
    nt.links.new(U.S["mix_rgb"](nt, n.outputs["Fac"], (*U.lin(a), 1), (*U.lin(b), 1)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.95
    bsdf.inputs["Sheen Weight"].default_value = 0.3
    return m


def holz(U):
    """Helle Eiche mit Maserung längs zum Bus."""
    m, nt, bsdf = U.S["node_mat"]("Z_Busholz")
    k = nt.nodes.new("ShaderNodeMapping"); k.inputs["Scale"].default_value = (2.0, 26.0, 26.0)
    nt.links.new(nt.nodes.new("ShaderNodeTexCoord").outputs["Object"], k.inputs["Vector"])
    n = nt.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1.0; n.inputs["Detail"].default_value = 8; n.inputs["Distortion"].default_value = 0.6
    nt.links.new(k.outputs[0], n.inputs["Vector"])
    nt.links.new(U.S["mix_rgb"](nt, n.outputs["Fac"], (*U.lin((0.56, 0.40, 0.25)), 1), (*U.lin((0.83, 0.68, 0.49)), 1)), bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    return m


def ausschneiden(o, x, y, z):
    """Öffnung in Form eines Quaders aus einem Teil der Hülle schneiden."""
    bm = bmesh.new(); bm.from_mesh(o.data); bm.transform(o.matrix_world)
    grenzen = (x, y, z)
    for k in range(3):
        for w in grenzen[k]:
            n = Vector((0, 0, 0)); n[k] = 1.0
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=n * w, plane_no=n)
    weg = [f for f in bm.faces if all(grenzen[k][0] < f.calc_center_median()[k] < grenzen[k][1] for k in range(3))]
    bmesh.ops.delete(bm, geom=weg, context="FACES")
    bm.transform(o.matrix_world.inverted()); bm.to_mesh(o.data); bm.free()


def leuchtend(U, name, rgb, kraft):
    m = U.mat(name, rgb, 0.4)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (*U.lin(rgb), 1); b.inputs["Emission Strength"].default_value = kraft
    return m


def sitz(U, c, x, y, M):
    """Einzelsitz in Fahrtrichtung: hellgraue Schale, blaue Polster, Kopfstütze, Fuß aus Metall."""
    z = BODEN
    weich(U, c, "Z_Sitzfuss", (0.10, 0.10, 0.36), (x, y, z + 0.18), M["metall"], rund=0.03)
    weich(U, c, "Z_Sitzschale", (0.50, 0.50, 0.07), (x, y, z + 0.37), M["schale"], rund=0.03)
    weich(U, c, "Z_Sitzpolster", (0.46, 0.45, 0.10), (x + 0.02, y, z + 0.43), M["polster"], rund=0.045)
    n = (0, math.radians(-9), 0)
    weich(U, c, "Z_Lehnenschale", (0.05, 0.50, 0.68), (x - 0.285, y, z + 0.72), M["schale"], n, 0.024)
    weich(U, c, "Z_Lehnenpolster", (0.08, 0.44, 0.56), (x - 0.235, y, z + 0.73), M["polster"], n, 0.038)
    weich(U, c, "Z_Kopfstuetze", (0.075, 0.28, 0.16), (x - 0.315, y, z + 1.13), M["polster"], n, 0.036)


def pflanze(U, c, ort, r, M, hoch=0.16):
    """Kleine Topfpflanze."""
    x, y, z = ort
    L = ([], []); U.rohr(L, [(x, y, z), (x, y, z + 0.012), (x, y, z + 0.09)], [0.036, 0.042, 0.052], 20)
    U.mesh("Z_Topf", *L, M["topf"], smooth=True, coll=c)
    E = ([], []); U.rohr(E, [(x, y, z + 0.06), (x, y, z + 0.083)], [0.05, 0.0], 16)
    U.mesh("Z_Topferde", *E, U.M["erde"], coll=c)
    V, F = [], []
    for k in range(26):                                   # schmale, überhängende Blätter
        a, w, l = r.uniform(0, 6.28), r.uniform(0.007, 0.013), r.uniform(0.7, 1.15) * hoch
        d, q = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        neig, i = r.uniform(0.25, 0.95), len(V)
        for t in (0.0, 0.35, 0.7, 1.0):
            p = Vector((x, y, z + 0.08)) + d * (l * neig * t) + Vector((0, 0, l * (1.25 * t - neig * t * t)))
            V += [p - q * w * (1 - t ** 2 * 0.95), p + q * w * (1 - t ** 2 * 0.95)]
        F += [(i + 2 * j, i + 2 * j + 1, i + 2 * j + 3, i + 2 * j + 2) for j in range(3)]
    U.mesh("Z_Topfpflanze", V, F, U.M["laub"], smooth=True, coll=c)


def anzeige(U, c, M):
    """Flacher Bildschirm auf der Ablage: Linie, Ort und der Weg über den Platz."""
    m = Matrix.Translation((2.02, -0.36, 1.02)) @ Euler((0, math.radians(-14), 0)).to_matrix().to_4x4()
    for o in (weich(U, c, "Z_Anzeige", (0.022, 0.46, 0.25), (0, 0, 0), M["dunkel"], rund=0.010),
              weich(U, c, "Z_Anzeigefuss", (0.03, 0.05, 0.14), (0.02, 0, -0.17), M["metall"], rund=0.01)):
        o.data.transform(m)
    U.mesh("Z_Anzeigebild", [m @ Vector((-0.0125, y, z)) for y, z in ((0.215, -0.11), (-0.215, -0.11), (-0.215, 0.11), (0.215, 0.11))], [(0, 1, 2, 3)], M["schirm"], coll=c)
    lage = m @ Matrix(((0, 0, -1, -0.0145), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))        # Schrift liest sich von hinten im Bus
    for text, gr, x, y in (("Am Sande", 0.062, -0.19, 0.035), ("Linie 25    Halt auf Zuruf", 0.026, -0.19, -0.015)):
        cu = bpy.data.curves.new("Z_Anzeigetext", "FONT"); cu.body = text; cu.size = gr; cu.materials.append(M["schrift"])
        o = bpy.data.objects.new("Z_Anzeigetext", cu); c.objects.link(o)
        o.matrix_world = lage @ Matrix.Translation((x, y, 0))
    L = ([], [])
    for k in range(5):
        p = lage @ Vector((-0.17 + 0.085 * k, -0.07, 0.0))
        U.quader(L, p, 0, 0.0008, 0.008, -0.008, 0.008)
    U.quader(L, lage @ Vector((0, -0.07, -0.0005)), 0, 0.0005, 0.17, -0.0018, 0.0018)
    U.mesh("Z_Anzeigelinie", *L, M["schrift"], coll=c)


def bauen(U, vorlage):
    """vorlage: Collection des Busses aus zukunft_2035. Baut die Mitfahrt und hängt sie an das Kamera-Rig."""
    S, r = U.S, random.Random(25)
    c = bpy.data.collections.new("Z_Mitfahrt")
    M = dict(metall=U.mat("Z_Busstahl", (0.72, 0.73, 0.74), 0.22, 1.0), schale=U.mat("Z_Sitzschale", (0.80, 0.81, 0.82), 0.45),
             polster=filz(U, "Z_Polster", (0.10, 0.22, 0.44), (0.20, 0.36, 0.60)), filz=filz(U, "Z_Filz", (0.60, 0.61, 0.61), (0.74, 0.75, 0.74)),
             boden=filz(U, "Z_Busboden", (0.33, 0.34, 0.35), (0.46, 0.47, 0.48), 90.0), holz=holz(U), dunkel=U.M["dunkel"],
             himmel=U.mat("Z_Bushimmel", (0.90, 0.90, 0.88), 0.8), topf=U.mat("Z_Topf", (0.86, 0.83, 0.77), 0.55),
             schirm=leuchtend(U, "Z_Anzeigebild", (0.05, 0.12, 0.24), 0.6), schrift=leuchtend(U, "Z_Anzeigetext", (0.92, 0.96, 1.0), 1.6),
             licht=leuchtend(U, "Z_Buslicht", (1.0, 0.96, 0.88), 2.0))
    glas = scheibe(U)
    for o in vorlage.objects:
        art = o.name.split(".")[0]
        if o.type != "MESH" or art in ("sitze", "boden"):
            continue
        k = o.copy(); k.data = o.data.copy(); c.objects.link(k)
        k.animation_data_clear()
        if art == "glas":
            k.data.materials.clear(); k.data.materials.append(glas)
        if art in ("karosserie", "rahmen", "lichtband"):   # Frontscheibe ohne Querbalken bis ins Dach (Vorlage)
            ausschneiden(k, (2.05, 2.6), (-0.79, 0.79), (2.06, 2.70))
        if art == "karosserie":                           # Fenster gegenüber der Tür, innen heller Himmel statt Lack
            ausschneiden(k, (-0.44, 1.00), (0.8, 1.2), (1.00, 2.30))
            k.data.materials.append(M["himmel"])
            innen = len(k.data.materials) - 1
            for f in k.data.polygons:
                p = k.matrix_world @ f.center
                n = (k.matrix_world.to_3x3() @ f.normal).normalized()
                if n.dot(Vector((0, 0, 1.4)) - Vector((p.x * 0.4, p.y, p.z))) > 0.15 and 0.27 < p.z < 2.57 and abs(p.y) < 1.03 and abs(p.x) < 2.48:
                    f.material_index = innen
    U.mesh("Z_Seitenfenster", [(-0.44, 1.035, 1.0), (1.0, 1.035, 1.0), (1.0, 1.035, 2.3), (-0.44, 1.035, 2.3)], [(0, 1, 2, 3)], glas, coll=c)
    for mass, ort in (((1.52, 0.09, 0.05), (0.28, 1.01, 1.0)), ((1.52, 0.09, 0.05), (0.28, 1.01, 2.3)), ((0.05, 0.09, 1.34), (-0.44, 1.01, 1.65)), ((0.05, 0.09, 1.34), (1.0, 1.01, 1.65))):
        weich(U, c, "Z_Fensterrahmen", mass, ort, M["dunkel"], rund=0.012)
    # Boden bis an die Wand, Filz an den Brüstungen, Fensterbänke aus Holz
    weich(U, c, "Z_Busboden", (4.8, 1.96, 0.04), (0, 0, BODEN - 0.02), M["boden"], rund=0.01)
    for x0, x1, seiten in ((-2.35, -0.50, (1, -1)), (-0.50, 2.2, (1,)), (1.17, 2.2, (-1,))):
        for sg in seiten:
            m, l = (x0 + x1) / 2, x1 - x0
            weich(U, c, "Z_Bruestung", (l, 0.03, 0.56), (m, sg * 0.985, BODEN + 0.28), M["filz"], rund=0.012)
            weich(U, c, "Z_Fensterbank", (l, 0.11, 0.028), (m, sg * 0.945, 0.955), M["holz"], rund=0.012)
    for x, seiten in ((1.60, (1,)), (-1.60, (1, -1))):     # Radkästen
        for sg in seiten:
            weich(U, c, "Z_Radkasten", (0.78, 0.25, 0.34), (x, sg * 0.865, BODEN + 0.17), M["filz"], rund=0.05)
    # Ablage unter der Frontscheibe mit Anzeige und Pflanzen, darunter Stauraum
    weich(U, c, "Z_Ablage", (0.42, 1.72, 0.035), (2.20, 0, 0.80), M["holz"], rund=0.016)
    weich(U, c, "Z_Stauraum", (0.34, 1.68, 0.40), (2.24, 0, 0.58), M["filz"], rund=0.03)
    anzeige(U, c, M)
    for ort, h in (((2.16, 0.62, 0.817), 0.20), ((2.24, 0.47, 0.817), 0.13), ((2.17, -0.72, 0.817), 0.17), ((0.62, 0.945, 0.969), 0.13), ((1.62, 0.945, 0.969), 0.16),
                   ((-1.36, 0.945, 0.969), 0.13), ((-1.36, -0.945, 0.969), 0.15)):
        pflanze(U, c, ort, r, M, h)
    for x, y in EINZEL:
        sitz(U, c, x, y, M)
    # Längsbank vorn rechts neben der Tür
    weich(U, c, "Z_Bankkasten", (0.92, 0.42, 0.36), (1.62, -0.72, BODEN + 0.18), M["filz"], rund=0.03)
    weich(U, c, "Z_Bankpolster", (0.92, 0.46, 0.09), (1.62, -0.71, BODEN + 0.40), M["polster"], rund=0.04)
    weich(U, c, "Z_Banklehne", (0.92, 0.07, 0.24), (1.62, -0.93, BODEN + 0.55), M["polster"], rund=0.034)
    # Haltestangen: an der Tür, längs unter dem Dach, Schlaufen
    G = ([], [])
    for x, y in ((1.13, -0.52), (-0.52, -0.52)):
        U.rohr(G, [(x, y, BODEN), (x, y, 2.50)], 0.017, 14)
    for sg in (-0.60, 0.60):
        U.rohr(G, [(-2.0, sg, 2.46), (-2.0, sg, 2.27), (-1.94, sg, 2.21), (1.24, sg, 2.21), (1.30, sg, 2.27), (1.30, sg, 2.50)], 0.014, 14)
    U.mesh("Z_Haltestangen", *G, M["metall"], smooth=True, coll=c)
    H, B = ([], []), ([], [])
    for x, sg in ((0.62, -0.60), (0.12, -0.60), (-1.42, -0.60), (0.80, 0.60), (-0.55, 0.60)):
        U.quader(B, Vector((x, sg, 0)), 0, 0.003, 0.012, 2.06, 2.225)
        U.rohr(H, [(x, sg + 0.05 * math.sin(a), 2.01 + 0.05 * math.cos(a)) for a in [2 * math.pi * k / 20 for k in range(20)]], 0.007, 8, zu=True)
    U.mesh("Z_Schlaufen", *H, M["holz"], smooth=True, coll=c); U.mesh("Z_Schlaufenband", *B, M["dunkel"], coll=c)
    for sg in (-0.76, 0.76):                              # Lichtlinien an der Decke
        weich(U, c, "Z_Buslicht", (3.0, 0.022, 0.012), (-0.45, sg, 2.525), M["licht"], rund=0.005)
    # an das Rig: Rig-Ursprung liegt EYE über dem Pflaster, vorn ist dort +y; die Spur ist 0,12 m erhöht
    halter = bpy.data.objects.new("Z_Mitfahrt", None); U.coll.objects.link(halter)
    halter.instance_type = "COLLECTION"; halter.instance_collection = c
    halter.parent = S["rig"]; halter.location = (0, 0, 0.12 - S["EYE"]); halter.rotation_euler = (0, 0, math.pi / 2)
    for name, x, y, blick in GAESTE:
        e = U.setze(U.figur(name)[0], (-y, x, 0.12 - S["EYE"] + BODEN), math.pi / 2 + math.radians(blick), 1.0, "Z_Fahrgast")
        e.parent = S["rig"]
    print("2035: Mitfahrt,", len(c.objects), "Teile im Bus")


def kamera(S, cam):
    """Kamera auf den Platz des Fahrgasts setzen."""
    cam.location = (-AUGE[1], AUGE[0], 0.12 + AUGE[2] - S["EYE"])
